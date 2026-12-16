#!/usr/bin/env python3
"""예제 .py를 실제로 실행해 단계별 상태를 JSON으로 만든다.

사용법: python3 tools/trace.py <덱>/examples/loop_sum.py > loop_sum.json
        python3 tools/trace.py <덱>/examples/calc_main/ > calc_main.json
보통은 tools/data.mjs가 덱의 예제마다 부르고, 결과에 색을 입혀 <덱>/data에 둔다 (npm run data).

예제는 덱 폴더의 examples에 있다. 파일 하나(examples/<name>.py)이거나 폴더(examples/<name>/)이다.
폴더는 그 프로그램의 작업 폴더이다: 주 프로그램, 옆의 모듈, 읽을 데이터 파일이 들어 있다.
주 프로그램은 실행 설정의 main, 없으면 main.py, 그것도 없으면 폴더에 하나뿐인 .py이다.

예제 옆에 같은 이름의 .in 파일이 있으면 그 줄들을 input()에 차례로 준다.
.in 파일을 "---" 줄로 나누면 입력 묶음마다 한 번씩 실행해 runs에 담는다 (단계 추적은 첫 묶음만).

예제 옆의 <name>.run.json은 실행 설정이다. 모두 생략할 수 있다.
  seed   난수 시드 (기본 0)
  now    현재 시각, "2027-03-08 10:00:00" (기본 2027-03-02 09:00:00). 시계는 time.sleep()으로 잔 만큼만 간다.
         녹화하는 프로그램(live: false)은 now를 적었을 때만 고정하고, 적지 않으면 실제 시계로 돈다.
  live   false이면 페이지 안에서 실행하지 않는 프로그램이다. 출력을 시간과 함께 녹화해
         examples/<name>.rec.json에 두고, 예제와 설정이 바뀌기 전에는 다시 실행하지 않는다.
         다시 녹화하려면 --rerecord를 주거나 그 파일을 지운다.
  elide  [앞, 끝]. 긴 출력을 정적인 모습에서 앞 몇 줄과 끝 몇 줄만 보인다 (부품이 읽는다).
  main   폴더 예제의 주 프로그램 파일 이름

프로그램은 늘 임시 작업 폴더에서 실행한다. 난수 시드와 현재 시각을 고정하므로 기본 출력이 빌드마다 같다.

결과 JSON에는 다음도 들어간다.
  inputs     출력 글자열에서 사용자가 입력한 부분의 [시작, 끝) 위치
  error      실행이 오류로 끝났을 때의 종류, 메시지, 줄 번호, traceback
  runs       입력 묶음별 출력 (stdin, stdout, inputs, error, outFiles)
  folder     폴더 예제이면 true
  files      실행 전 작업 폴더의 파일 가운데 주 프로그램을 뺀 것: {name, text} 또는 {name, b64, size}
  outFiles   실행 뒤 달라진 파일: {name, change: new | changed | deleted, text}.
             그림은 --public 폴더의 rec/<name>/<파일>에 쓰고 {image: "rec/<name>/<파일>", size}로 적는다.
             --public을 주지 않으면 예제가 든 덱의 public 폴더(examples 옆의 public)에 쓴다.
  run        실행 설정 (.run.json의 내용)
  recording  live가 false일 때. {duration, lines: [{t, text, err}]}. t는 그 줄이 나온 때(초)이다.

단계 하나는 "어느 줄을 실행했고, 실행한 뒤 변수와 출력이 어떻게 되었는가"이다.
  kind: start   실행 전
        line    한 줄 실행
        call    함수 호출 (지역 변수 공간이 생긴 직후)
        return  return 문 실행 (반환값이 정해진 직후)
        resume  호출한 줄로 복귀 (지역 변수 공간이 사라진 직후)
"""
import ast
import base64
import builtins
import contextlib
import gc
import hashlib
import importlib.util
import inspect
import io
import json
import linecache
import os
import random
import sys
import tempfile
import time
import traceback
import types
from pathlib import Path

FN = "<example>"

# 페이지 안의 실행기와 함께 쓰는 실행 환경 (작업 폴더, 모듈, 시계). tools 옆의 composables에 있다.
_env_path = Path(__file__).resolve().parent.parent / "composables" / "run_env.py"
if not _env_path.exists():
    sys.exit(f"trace.py: {_env_path}를 찾지 못했다")
_spec = importlib.util.spec_from_file_location("run_env", _env_path)
ENV = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ENV)

# 시계를 바꿔 끼우기 전의 진짜 시계. 녹화의 시간은 이것으로 잰다.
_real_clock = time.perf_counter
_real_sleep = time.sleep


def warn(text):
    print(f"trace.py: {text}", file=sys.stderr)


def show(v):
    if isinstance(v, types.FunctionType):
        return f"{v.__name__}{inspect.signature(v)}"
    return repr(v)


def kind_of(v):
    if isinstance(v, types.FunctionType):
        return "function"
    return type(v).__name__


def describe_error(e, src, name, workdir=None):
    """오류를 슬라이드에 실을 꼴로 정리한다. traceback에는 예제 파일과 그 옆 모듈의 줄만 남긴다."""
    linecache.cache[FN] = (len(src), None, src.splitlines(True), FN)
    te = traceback.TracebackException(type(e), e, e.__traceback__)
    inside = (workdir.path + os.sep) if workdir else None
    te.stack = traceback.StackSummary.from_list(
        [f for f in te.stack if f.filename == FN or (inside and f.filename.startswith(inside))])
    text = "".join(te.format()).replace(f'File "{FN}"', f'File "{name}"')
    if workdir:
        text = workdir.strip(text)
    own = [f for f in te.stack if f.filename == FN]
    if isinstance(e, SyntaxError) and e.filename == FN:
        line = e.lineno
    else:
        # 옆 모듈 안에서 난 오류는 주 프로그램에서 그 모듈을 부른 줄을 짚는다.
        line = own[-1].lineno if own else None
    return {"type": type(e).__name__, "message": str(e.msg if isinstance(e, SyntaxError) else e),
            "line": line, "traceback": text.rstrip("\n")}


class Tape(io.StringIO):
    """출력을 모으면서 조각마다 쓴 때를 적어 둔다 (녹화)."""

    def __init__(self, chunks=None, err=False, keep=True):
        super().__init__()
        self.chunks = chunks
        self.err = err
        self.keep = keep

    def write(self, s):
        if self.chunks is not None and s:
            self.chunks.append((_real_clock(), self.err, s))
        return super().write(s) if self.keep else len(s)


class Runner:
    """예제를 한 번 실행한다. input()에는 준비한 줄을 주고, 입력한 값의 위치를 기록한다.

    실행은 임시 작업 폴더에서 한다. files는 그 폴더에 미리 둘 파일, cfg는 실행 설정(seed, now)이다.
    record이면 출력이 나온 때를 함께 적고 time.sleep()이 실제로 기다린다.
    """

    def __init__(self, src, name, stdin=None, *, files=None, cfg=None, record=False):
        self.src = src
        self.name = name
        self.stdin = stdin
        self.files = files or []
        self.cfg = cfg or {}
        self.record = record
        self.chunks = [] if record else None
        self.out = Tape(self.chunks)
        self.inputs = []
        self.error = None
        self.out_files = []
        self.duration = None
        self.notes = []

    def execute(self, tracer=None):
        pending = iter(self.stdin or [])

        def fake_input(prompt=""):
            try:
                value = next(pending)
            except StopIteration:
                raise EOFError("입력이 더 없습니다") from None
            start = len(self.out.getvalue()) + len(str(prompt))
            print(f"{prompt}{value}")  # 터미널처럼 입력한 값을 출력에 남긴다
            self.inputs.append([start, start + len(value)])
            return value

        workdir = ENV.Workdir(tempfile.mkdtemp(prefix="slide-run-"), self.files)
        inside = workdir.path + os.sep
        # 녹화하는 프로그램은 실제 시계로 돌린다 (네트워크의 제한 시간 등). 설정에 now를 적었을 때만 고정한다.
        clock = None
        if not self.record or "now" in self.cfg:
            clock = ENV.FixedClock(self.cfg.get("now", ENV.DEFAULT_NOW), wait=_real_sleep if self.record else None,
                                   mine=lambda filename: filename == FN or filename.startswith(inside))
        real_input = builtins.input
        builtins.input = fake_input
        t0 = _real_clock()
        try:
            workdir.enter()
            random.seed(self.cfg.get("seed", ENV.DEFAULT_SEED))
            dice = random.getstate()
            if clock:
                clock.install()
            # 녹화할 때는 표준 오류에 쓴 것도 때와 함께 적는다. 화면의 출력 글에는 넣지 않는다.
            err = contextlib.redirect_stderr(Tape(self.chunks, err=True, keep=False)) if self.record else contextlib.nullcontext()
            ns = {"__name__": "__main__"}
            with contextlib.redirect_stdout(self.out), err:
                try:
                    code = compile(self.src, FN, "exec")
                    sys.settrace(tracer)
                    try:
                        exec(code, ns)
                    finally:
                        sys.settrace(None)
                except SystemExit:
                    pass
                except BaseException as e:  # 예제의 오류는 결과의 일부다
                    self.error = describe_error(e, self.src, self.name, workdir)
            self.duration = _real_clock() - t0
            # 프로그램이 끝나면 닫지 않은 파일도 닫힌다. 이름공간을 비워 같은 상태로 만든 뒤에 파일을 본다.
            ns.clear()
            gc.collect()
            self.out_files = workdir.changes()
            if clock and clock.asked and "now" not in self.cfg:
                self.notes.append(f"현재 시각을 쓰는데 실행 설정에 now가 없다. {ENV.DEFAULT_NOW}로 고정했다")
            if random.getstate() != dice and "seed" not in self.cfg:
                self.notes.append(f"난수를 쓰는데 실행 설정에 seed가 없다. 시드 {ENV.DEFAULT_SEED}으로 고정했다")
            for name in workdir.rewritten():
                self.notes.append(f"{name}: 프로그램이 다시 쓴 내용이 처음과 같다. 예제 폴더에 결과 파일이 남아 있는지 본다")
        finally:
            if clock:
                clock.uninstall()
            builtins.input = real_input
            workdir.leave()
            self.t0 = t0

    def result(self):
        r = {"stdin": self.stdin or [], "stdout": self.out.getvalue(), "inputs": self.inputs}
        if self.error:
            r["error"] = self.error
        if self.out_files:
            r["outFiles"] = self.out_files
        return r

    def recording(self):
        """녹화한 출력을 줄 단위로: [{t, text, err}]. t는 그 줄이 끝난 때(초)이다."""
        lines = []
        partial = {False: "", True: ""}
        end = round(self.duration, 3)

        def add(t, text, err):
            line = {"t": t, "text": text}
            if err:
                line["err"] = True
            lines.append(line)

        for t, err, text in self.chunks or []:
            *done, partial[err] = (partial[err] + text).split("\n")
            for line in done:
                add(round(t - self.t0, 3), line, err)
        for err in (False, True):
            if partial[err]:
                add(end, partial[err], err)
        if self.error:
            for line in self.error["traceback"].split("\n"):
                add(end, line, True)
        return {"duration": end, "lines": lines}


class Tracer:
    def __init__(self, src, stdin=None, name="main.py", **options):
        self.src = src
        self.stdin = stdin
        self.runner = Runner(src, name, stdin, **options)
        try:
            self.tree = ast.parse(src)
        except SyntaxError:
            self.tree = ast.parse("")
        self.events = []
        self.out = self.runner.out
        self.fids = {}
        self.ncall = 0
        self.conds = {}
        self.fors = {}
        self.returns = set()
        for node in ast.walk(self.tree):
            if isinstance(node, (ast.If, ast.While)):
                self.conds[node.lineno] = ast.get_source_segment(src, node.test)
            elif isinstance(node, ast.For):
                body = (node.body[0].lineno, node.body[-1].end_lineno)
                self.fors[node.lineno] = {"target": ast.get_source_segment(src, node.target), "body": body}
            elif isinstance(node, ast.Return):
                self.returns.add(node.lineno)

    def snapshot(self, frame):
        chain = []
        f = frame
        while f is not None and f.f_code.co_filename == FN:
            chain.append(f)
            f = f.f_back
        frames = []
        for f in reversed(chain):
            is_mod = f.f_code.co_name == "<module>"
            vars_ = [
                {"name": k, "value": show(v), "type": kind_of(v)}
                for k, v in f.f_locals.items()
                if not k.startswith("__") and not isinstance(v, types.ModuleType)
            ]
            frames.append({
                "id": "global" if is_mod else self.fids.get(id(f), f.f_code.co_name),
                "name": "전역" if is_mod else f.f_code.co_name,
                "kind": "global" if is_mod else "local",
                "line": f.f_lineno,
                "vars": vars_,
            })
        return frames

    def __call__(self, frame, event, arg):
        if frame.f_code.co_filename != FN:
            return None
        name = frame.f_code.co_name
        if event == "call" and name != "<module>":
            self.ncall += 1
            self.fids[id(frame)] = f"{name}#{self.ncall}"
        if event in ("call", "line", "return"):
            ev = {"event": event, "line": frame.f_lineno, "func": name,
                  "frames": self.snapshot(frame), "stdout": self.out.getvalue()}
            if event == "line" and frame.f_lineno in self.conds:
                test = self.conds[frame.f_lineno]
                value = eval(compile(test, "<cond>", "eval"), frame.f_globals, frame.f_locals)
                ev["cond"] = {"expr": test, "value": bool(value)}
            if event == "return":
                ev["retval"] = show(arg)
                back = frame.f_back
                ev["caller_line"] = back.f_lineno if back is not None and back.f_code.co_filename == FN else None
                self.fids.pop(id(frame), None)
            self.events.append(ev)
        return self

    def run(self):
        self.runner.execute(self)
        return self.steps()

    def steps(self):
        evs = [e for e in self.events if not (e["func"] == "<module>" and e["event"] == "call")]
        steps = [{"kind": "start", "line": None,
                  "frames": [{"id": "global", "name": "전역", "kind": "global", "line": None, "vars": []}], "stdout": ""}]
        for i, ev in enumerate(evs):
            nxt = evs[i + 1] if i + 1 < len(evs) else None
            if ev["event"] == "call":
                continue
            if ev["event"] == "line":
                step = {"kind": "line", "line": ev["line"], "frames": nxt["frames"], "stdout": nxt["stdout"]}
                if nxt["event"] == "call":
                    step.update(kind="call", callee=nxt["func"], callee_line=nxt["line"])
                elif nxt["event"] == "return" and nxt["func"] != "<module>" and ev["line"] in self.returns:
                    step.update(kind="return", retval=nxt["retval"])
                if "cond" in ev:
                    step["cond"] = ev["cond"]
                if ev["line"] in self.fors:
                    lo, hi = self.fors[ev["line"]]["body"]
                    step["loop"] = {"target": self.fors[ev["line"]]["target"],
                                    "done": not (nxt["event"] == "line" and lo <= nxt["line"] <= hi)}
                steps.append(step)
            elif ev["event"] == "return" and ev["func"] != "<module>" and nxt is not None:
                steps.append({"kind": "resume", "line": ev["caller_line"], "frames": nxt["frames"],
                              "stdout": nxt["stdout"], "retval": ev["retval"], "callee": ev["func"]})
        self.mark_changes(steps)
        for s in steps:
            s["caption"] = caption(s)
        err = self.runner.error
        if err and len(steps) > 1 and steps[-1]["line"] == err["line"]:
            steps[-1]["kind"] = "error"
            steps[-1]["caption"] = f"{err['line']}행—{err['type']} 발생"
        return steps

    @staticmethod
    def mark_changes(steps):
        prev = {}
        prev_out = ""
        for s in steps:
            cur = {}
            for fr in s["frames"]:
                before = prev.get(fr["id"])
                cur[fr["id"]] = {v["name"]: v["value"] for v in fr["vars"]}
                fr["new"] = before is None and fr["kind"] == "local"
                for v in fr["vars"]:
                    if before is None or v["name"] not in before:
                        v["change"] = "new"
                    elif before[v["name"]] != v["value"]:
                        v["change"] = "updated"
                        v["before"] = before[v["name"]]
                    else:
                        v["change"] = ""
            s["stdout_new"] = s["stdout"][len(prev_out):]
            prev, prev_out = cur, s["stdout"]


def caption(s):
    """슬라이드에 그대로 싣는 한 줄 설명."""
    k, line = s["kind"], s["line"]
    if k == "start":
        return "실행 전"
    head = f"{line}행—"
    changes = [(fr, v) for fr in s["frames"] for v in fr["vars"] if v.get("change")]
    if k == "call":
        names = ", ".join(v["name"] for fr, v in changes if fr["kind"] == "local")
        return head + f"{s['callee']}() 호출, 지역 변수 {names} 생성"
    if k == "return":
        return head + f"{s['retval']} 반환"
    if k == "resume":
        stored = [v["name"] for fr, v in changes]
        if stored:
            return head + f"반환값을 {stored[0]}에 저장, {s['callee']}()의 지역 변수 소멸"
        return head + f"{s['callee']}()의 지역 변수 소멸"
    if "loop" in s:
        if s["loop"]["done"]:
            return head + "꺼낼 값이 없어 반복 종료"
        value = next(v["value"] for fr, v in changes if v["name"] == s["loop"]["target"])
        return head + f"{s['loop']['target']}에 다음 값 {value} 저장"
    if "cond" in s:
        return head + f"조건 {s['cond']['expr']} → {s['cond']['value']}"
    parts = []
    for fr, v in changes:
        if v["type"] == "function":
            parts.append(f"함수 {v['name']} 정의")
        elif v["change"] == "new":
            parts.append(f"변수 {v['name']} 생성")
        else:
            parts.append(f"{v['name']} 값 변경: {v['before']} → {v['value']}")
    if s["stdout_new"]:
        parts.append("출력")
    return head + (", ".join(parts) if parts else "실행")


class Program:
    """예제 하나: examples/<name>.py 또는 examples/<name>/ 폴더, 그리고 옆의 .in과 .run.json."""

    def __init__(self, path):
        path = Path(path)
        if not path.exists():
            sys.exit(f"trace.py: {path}가 없다")
        self.folder = path.is_dir()
        self.name = path.name if self.folder else path.stem
        base = path.resolve().parent
        self.rec_path = base / f"{self.name}.rec.json"
        cfg_path = base / f"{self.name}.run.json"
        self.cfg = json.loads(cfg_path.read_text(encoding="utf-8")) if cfg_path.exists() else None

        if self.folder:
            if (base / f"{self.name}.py").exists():
                sys.exit(f"trace.py: {self.name}.py와 {self.name}/ 폴더가 함께 있다. 하나만 둔다")
            tree = ENV.read_tree(str(path))
            scripts = [n for n in tree if n.endswith(".py") and "/" not in n]
            self.file = (self.cfg or {}).get("main") or ("main.py" if "main.py" in tree else scripts[0] if len(scripts) == 1 else None)
            if self.file not in tree:
                sys.exit(f"trace.py: {path}의 주 프로그램을 정할 수 없다. main.py를 두거나 {self.name}.run.json에 main을 적는다")
            self.src = tree[self.file].decode("utf-8")
            self.files = [ENV.pack(n, data) for n, data in tree.items()]
        else:
            self.file = path.name
            self.src = path.read_text(encoding="utf-8")
            self.files = []

        self.batches = None
        given = base / f"{self.name}.in"
        if given.exists():
            self.batches = [[]]
            for line in given.read_text(encoding="utf-8").splitlines():
                if line.strip() == "---":
                    self.batches.append([])
                else:
                    self.batches[-1].append(line)

    @property
    def recorded(self):
        return (self.cfg or {}).get("live") is False

    def options(self, record=False):
        return {"files": self.files, "cfg": self.cfg or {}, "record": record}

    def key(self):
        """녹화를 다시 해야 하는지 가리는 값. 프로그램, 파일, 입력, 실행에 영향을 주는 설정이 같으면 같다."""
        cfg = {k: v for k, v in (self.cfg or {}).items() if k in ("seed", "now", "main")}
        blob = json.dumps([self.file, self.src, self.files, self.batches, cfg], ensure_ascii=False, sort_keys=True)
        return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def run_program(prog):
    """예제를 실행해 결과(steps, inputs, error, stdin, runs, outFiles, recording)를 만든다."""
    record = prog.recorded
    first_stdin = prog.batches[0] if prog.batches else None
    notes = []
    if record:
        # 녹화는 추적 없이 실행한다. 추적은 프로그램을 느리게 해서 녹화한 시간이 실제와 달라진다.
        runner = Runner(prog.src, prog.file, first_stdin, **prog.options(record=True))
        runner.execute()
        first = runner.result()
        empty = [{"id": "global", "name": "전역", "kind": "global", "line": None, "vars": []}]
        steps = [{"kind": "start", "line": None, "frames": empty, "stdout": "", "stdout_new": "", "caption": "실행 전"},
                 {"kind": "end", "line": None, "frames": empty, "stdout": first["stdout"],
                  "stdout_new": first["stdout"], "caption": "실행 끝"}]
    else:
        tracer = Tracer(prog.src, first_stdin, prog.file, **prog.options())
        steps = tracer.run()
        runner = tracer.runner
        first = runner.result()
    notes += runner.notes
    result = {"steps": steps, "inputs": first["inputs"]}
    if "error" in first:
        result["error"] = first["error"]
    if prog.batches:
        result["stdin"] = prog.batches[0]
        runs = [first]
        for stdin in prog.batches[1:]:
            other = Runner(prog.src, prog.file, stdin, **prog.options(record=record))
            other.execute()
            runs.append(other.result())
        result["runs"] = runs
    if "outFiles" in first:
        result["outFiles"] = first["outFiles"]
    if record:
        result["recording"] = runner.recording()
    for note in dict.fromkeys(notes):
        warn(f"{prog.name}: {note}")
    return result


def publish(prog, items, public):
    """결과 파일 목록에서 이진 내용을 떼어 낸다. 그림은 public/rec/<name>/ 아래에 파일로 쓴다."""
    out = []
    for item in items:
        item = dict(item)
        if "b64" in item:
            data = base64.b64decode(item.pop("b64"))
            if ENV.image_type(item["name"]) and public:
                target = Path(public) / "rec" / prog.name / item["name"]
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                item["image"] = f"rec/{prog.name}/{item['name']}"
            else:
                item["binary"] = True
        out.append(item)
    return out


def main():
    # 문자열의 해시가 실행마다 달라지면 집합을 출력한 순서도 달라진다. 해시 시드를 고정해 다시 시작한다.
    if os.environ.get("PYTHONHASHSEED") != "0":
        os.environ["PYTHONHASHSEED"] = "0"
        os.execv(sys.executable, [sys.executable, *sys.argv])

    # 그림을 그리는 예제가 창을 띄우지 않게 한다. plt.show()가 기다리지 않고 savefig()만 남는다.
    os.environ.setdefault("MPLBACKEND", "Agg")

    args = sys.argv[1:]
    rerecord = "--rerecord" in args
    public = None
    if "--public" in args:
        public = args[args.index("--public") + 1]
    paths = [a for a in args if not a.startswith("--") and a != public]
    if len(paths) != 1:
        sys.exit("사용법: python3 tools/trace.py examples/<name>.py | examples/<name>/ [--public 폴더] [--rerecord]")
    if public is None:
        public = str(Path(paths[0]).resolve().parent.parent / "public")

    prog = Program(paths[0])
    result = None
    if prog.recorded:
        key = prog.key()
        if prog.rec_path.exists() and not rerecord:
            saved = json.loads(prog.rec_path.read_text(encoding="utf-8"))
            if saved.get("key") == key:
                result = saved["result"]
        if result is None:
            result = run_program(prog)
            made = time.strftime("%Y-%m-%d %H:%M:%S")
            saved = {"key": key, "made": made, "python": sys.version.split()[0], "result": result}
            prog.rec_path.write_text(json.dumps(saved, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            warn(f"{prog.name}: 녹화해서 {prog.rec_path.name}에 두었다 ({result['recording']['duration']}초)")
    else:
        result = run_program(prog)

    data = {"name": prog.name, "file": prog.file, "source": prog.src, "steps": result["steps"], "inputs": result["inputs"]}
    for k in ("error", "stdin", "runs"):
        if k in result:
            data[k] = result[k]
    for run in data.get("runs", []):
        if "outFiles" in run:
            run["outFiles"] = publish(prog, run["outFiles"], None)
    if prog.folder:
        data["folder"] = True
        data["files"] = [f for f in prog.files if f["name"] != prog.file]
    if "outFiles" in result:
        data["outFiles"] = publish(prog, result["outFiles"], public)
    if prog.cfg is not None:
        data["run"] = prog.cfg
    if "recording" in result:
        data["recording"] = result["recording"]
    json.dump(data, sys.stdout, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
