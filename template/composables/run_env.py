"""프로그램을 한 번 실행할 때의 환경: 작업 폴더의 파일, 옆의 모듈, 난수와 시각 고정.

빌드 때의 생성기(tools/trace.py, 실제 CPython)와 페이지 안의 실행기(python_runner.py, Pyodide)가
이 파일을 함께 쓴다. 기본 출력을 만들 때와 페이지에서 실행할 때 파일과 시계가 같은 규칙으로 움직인다.
표준 라이브러리만 쓴다.

파일 하나는 {"name": 이름, "text": 글} 또는 {"name": 이름, "b64": base64, "size": 바이트 수}이다.
이름은 작업 폴더에서 본 경로이고 하위 폴더는 /로 적는다.
"""
import base64
import datetime as _dt
import importlib
import linecache
import os
import shutil
import sys
import time as _time
import unicodedata

# 실행 설정에 seed와 now가 없을 때의 값. 생성기는 늘 고정하므로 기본 출력이 빌드마다 같다.
DEFAULT_SEED = 0
DEFAULT_NOW = "2027-03-02 09:00:00"

# 결과 파일에서 싣는 양의 상한. 넘으면 앞부분만 싣고 cut을 붙인다.
TEXT_LIMIT = 100_000
BIN_LIMIT = 4_000_000

IMAGE_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp"}


def image_type(name):
    """그림 파일이면 MIME 형식, 아니면 None."""
    return IMAGE_TYPES.get(os.path.splitext(name)[1].lower())


def _skipped(name):
    return name.startswith(".") or name == "__pycache__" or name.endswith(".pyc")


def read_tree(root):
    """폴더 안의 파일을 {이름: bytes}로 읽는다. 숨김 파일과 __pycache__는 뺀다.

    이름은 NFC로 맞춘다. macOS는 한글 파일 이름을 풀어쓴 꼴(NFD)로 내주기도 하는데,
    그대로 두면 프로그램에 적은 이름과 글자가 달라 페이지 안의 파일 시스템에서 찾지 못한다.
    """
    out = {}
    for base, dirs, names in os.walk(root):
        dirs[:] = sorted(d for d in dirs if not _skipped(d))
        for n in sorted(names):
            if _skipped(n):
                continue
            path = os.path.join(base, n)
            with open(path, "rb") as fp:
                name = os.path.relpath(path, root).replace(os.sep, "/")
                out[unicodedata.normalize("NFC", name)] = fp.read()
    return dict(sorted(out.items()))


def pack(name, data):
    """bytes를 파일 하나의 기록으로 바꾼다. UTF-8 글이면 text, 아니면 b64."""
    try:
        text = data.decode("utf-8")
        if "\x00" in text:
            raise ValueError
    except ValueError:
        item = {"name": name, "b64": base64.b64encode(data[:BIN_LIMIT]).decode("ascii"), "size": len(data)}
        if len(data) > BIN_LIMIT:
            item["cut"] = True
        return item
    item = {"name": name, "text": text[:TEXT_LIMIT]}
    if len(text) > TEXT_LIMIT:
        item["cut"] = True
    return item


def unpack(item):
    if "b64" in item:
        return base64.b64decode(item["b64"])
    return item.get("text", "").encode("utf-8")


def forget_modules(path):
    """path 아래의 파일에서 불러온 모듈을 잊는다. 다음 import가 고친 파일을 다시 읽는다."""
    root = path.rstrip("/") + "/"
    for name, mod in list(sys.modules.items()):
        file = getattr(mod, "__file__", None)
        where = [file] if isinstance(file, str) else []
        try:
            where += [p for p in getattr(mod, "__path__", ()) if isinstance(p, str)]
        except Exception:
            pass
        if any(w.startswith(root) or w == path for w in where):
            del sys.modules[name]
    for key in [k for k in sys.path_importer_cache if k == path or k.startswith(root)]:
        del sys.path_importer_cache[key]
    importlib.invalidate_caches()
    linecache.clearcache()


class Workdir:
    """실행 한 번에 쓰는 작업 폴더.

    enter()는 폴더를 비우고 준비한 파일을 넣은 뒤 그 폴더로 옮겨 간다. 실행할 때마다 처음 상태에서 시작한다.
    changes()는 실행 뒤에 새로 생기거나 바뀌거나 지워진 파일을 알려 준다.
    leave()는 원래 폴더로 돌아가고 작업 폴더를 지운다.
    """

    def __init__(self, path, files=()):
        self.path = os.path.realpath(path)
        self.files = list(files)
        self.before = {}
        self._cwd = None
        self._bytecode = None

    def _wipe(self):
        shutil.rmtree(self.path, ignore_errors=True)

    def enter(self):
        self._wipe()
        os.makedirs(self.path, exist_ok=True)
        self.before = {}
        for item in self.files:
            data = unpack(item)
            target = os.path.join(self.path, *item["name"].split("/"))
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, "wb") as fp:
                fp.write(data)
            # 처음 파일의 수정 시각을 한 값으로 맞춰 둔다. 실행 중에 다시 쓴 파일을 가려낼 수 있다.
            os.utime(target, (1_000_000_000, 1_000_000_000))
            self.before[item["name"]] = data
        self._cwd = os.getcwd()
        os.chdir(self.path)
        sys.path.insert(0, self.path)
        # .pyc를 만들지 않는다. 결과 파일에 섞이지 않고, 고친 모듈 대신 옛 .pyc를 읽는 일도 없다.
        self._bytecode = sys.dont_write_bytecode
        sys.dont_write_bytecode = True
        forget_modules(self.path)

    def changes(self):
        after = read_tree(self.path)
        out = []
        for name in sorted(set(after) | set(self.before)):
            new, old = after.get(name), self.before.get(name)
            if new == old:
                continue
            if new is None:
                out.append({"name": name, "change": "deleted"})
            else:
                item = pack(name, new)
                item["change"] = "new" if old is None else "changed"
                out.append(item)
        return out

    def rewritten(self):
        """실행 중에 다시 썼지만 내용이 처음과 같은 파일의 이름."""
        out = []
        for name, old in self.before.items():
            path = os.path.join(self.path, *name.split("/"))
            try:
                if os.stat(path).st_mtime != 1_000_000_000:
                    with open(path, "rb") as fp:
                        if fp.read() == old:
                            out.append(name)
            except OSError:
                pass
        return out

    def leave(self):
        if self._cwd is not None:
            try:
                os.chdir(self._cwd)
            except OSError:
                pass
            self._cwd = None
        while self.path in sys.path:
            sys.path.remove(self.path)
        if self._bytecode is not None:
            sys.dont_write_bytecode = self._bytecode
            self._bytecode = None
        forget_modules(self.path)
        self._wipe()

    def strip(self, text):
        """오류 메시지에서 작업 폴더의 경로를 떼어 파일 이름만 남긴다."""
        return text.replace(self.path + os.sep, "").replace(self.path + "/", "")


class FixedClock:
    """정한 시각에서 시작하는 시계. time.sleep()으로 잔 만큼만 간다.

    install()은 time 모듈의 시계 함수와 datetime.datetime, datetime.date를 바꿔 끼우고 uninstall()은 되돌린다.
      현재 시각 (time.time, localtime, strftime, ctime, datetime.now, date.today 등)
        누가 물어도 가짜 시계를 읽는다. 라이브러리가 찍는 시각도 고정된다.
      경과 시간 (time.monotonic, perf_counter, process_time)
        프로그램의 파일에서 직접 부를 때만 가짜 시계를 읽는다. 라이브러리는 진짜 시계를 읽으므로
        제한 시간을 재는 코드가 멈추지 않는다.
    now는 그 컴퓨터의 시간대로 읽는 '2027-03-08 10:00:00' 꼴의 글이다.
    wait는 time.sleep() 때 실제로 기다리게 할 함수이다. 없으면 기다리지 않고 시계만 돌린다.
    mine(파일 이름)은 그 파일이 프로그램의 것인지 알려 주는 함수이다. 없으면 모두 프로그램의 것으로 본다.
    asked는 프로그램이 현재 시각을 직접 물었는지를 알려 준다.
    """

    WALL = ("time", "time_ns", "localtime", "gmtime", "ctime", "asctime", "strftime")
    SPAN = ("monotonic", "monotonic_ns", "perf_counter", "perf_counter_ns", "process_time", "process_time_ns")

    def __init__(self, now=DEFAULT_NOW, wait=None, mine=None):
        self.start = _dt.datetime.fromisoformat(now).timestamp()
        self.gone = 0.0
        self.wait = wait
        self.mine = mine
        self.asked = False
        self._saved = None

    def _by_program(self):
        """이 파일 밖에서 가장 가까운 호출자가 프로그램의 파일인가."""
        frame = sys._getframe(1)
        while frame is not None and frame.f_code.co_filename == _HERE:
            frame = frame.f_back
        return frame is not None and (self.mine is None or bool(self.mine(frame.f_code.co_filename)))

    def now(self):
        if not self.asked and self._by_program():
            self.asked = True
        return self.start + self.gone

    def install(self):
        if self._saved is not None:
            return
        names = self.WALL + self.SPAN + ("sleep",)
        real = {n: getattr(_time, n) for n in names if hasattr(_time, n)}
        self._saved = (real, _dt.datetime, _dt.date)
        clock = self

        def time():
            return clock.now()

        def time_ns():
            return int(round(clock.now() * 1e9))

        def localtime(secs=None):
            return real["localtime"](clock.now() if secs is None else secs)

        def gmtime(secs=None):
            return real["gmtime"](clock.now() if secs is None else secs)

        def ctime(secs=None):
            return real["ctime"](clock.now() if secs is None else secs)

        def asctime(t=None):
            return real["asctime"](localtime() if t is None else t)

        def strftime(format, t=None):
            return real["strftime"](format, localtime() if t is None else t)

        def sleep(secs):
            if secs < 0:
                raise ValueError("sleep length must be non-negative")
            clock.gone += secs
            if clock.wait is not None:
                clock.wait(secs)

        def span(name):
            ns = name.endswith("_ns")

            def read():
                if not clock._by_program():
                    return real[name]()
                return int(round(clock.gone * 1e9)) if ns else clock.gone
            read.__name__ = read.__qualname__ = name
            return read

        fake = {"time": time, "time_ns": time_ns, "localtime": localtime, "gmtime": gmtime, "ctime": ctime,
                "asctime": asctime, "strftime": strftime, "sleep": sleep}
        fake.update({name: span(name) for name in self.SPAN})
        for name in real:
            setattr(_time, name, fake[name])
        _dt.datetime, _dt.date = _fake_datetime(self, self._saved[1], self._saved[2])

    def uninstall(self):
        if self._saved is None:
            return
        real, real_datetime, real_date = self._saved
        for name, fn in real.items():
            setattr(_time, name, fn)
        _dt.datetime, _dt.date = real_datetime, real_date
        self._saved = None


_HERE = FixedClock.now.__code__.co_filename


def _fake_datetime(clock, real_datetime, real_date):
    """now()와 today()만 가짜 시계를 읽는 datetime, date. 만들어 내는 값은 모두 진짜 datetime, date 객체이다."""

    def meta(real):
        class Meta(type):
            def __instancecheck__(cls, obj):
                return isinstance(obj, real)

            def __subclasscheck__(cls, sub):
                return issubclass(sub, real)
        return Meta

    class datetime(real_datetime, metaclass=meta(real_datetime)):
        def __new__(cls, *args, **kwargs):
            if cls is datetime:
                return real_datetime(*args, **kwargs)
            return real_datetime.__new__(cls, *args, **kwargs)

        @classmethod
        def now(cls, tz=None):
            return real_datetime.fromtimestamp(clock.now(), tz)

        @classmethod
        def today(cls):
            return real_datetime.fromtimestamp(clock.now())

        @classmethod
        def utcnow(cls):
            return real_datetime.fromtimestamp(clock.now(), _dt.timezone.utc).replace(tzinfo=None)

    class date(real_date, metaclass=meta(real_date)):
        def __new__(cls, *args, **kwargs):
            if cls is date:
                return real_date(*args, **kwargs)
            return real_date.__new__(cls, *args, **kwargs)

        @classmethod
        def today(cls):
            return real_date.fromtimestamp(clock.now())

    for fake in (datetime, date):
        fake.__module__ = "datetime"
        fake.__qualname__ = fake.__name__
    return datetime, date
