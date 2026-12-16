"""슬라이드의 Python 실행기가 쓰는 도우미. 워커 안의 Pyodide에서 한 번 실행해 둔다.

작업 폴더, 옆 모듈, 시계 고정은 run_env.py에 있다. 빌드 때의 생성기(tools/trace.py)도 같은 파일을 쓴다.
"""
import gc
import json
import linecache
import random
import sys
import time
import traceback

import run_env

NAME = "main.py"
WORK = "/work"  # 실행할 때마다 비우고 다시 채우는 작업 폴더
STOP = "\x00STOP"  # 입력을 기다리다가 중지 버튼이 눌림
NOINPUT = "\x00NOINPUT"  # 실행 중 입력을 받을 수 없는 환경


def run_code(src, read, options="{}", nap=None):
    """src를 새 이름공간과 새 작업 폴더에서 실행하고 결과를 JSON 글로 돌려준다.

    결과는 {"result": "ok" | "error" | "stopped", "files": [실행 뒤 달라진 파일]}이다.
    read(prompt)는 입력 한 줄을, 더 없으면 None을 돌려준다.
    options는 JSON 글이다.
      name   주 프로그램의 파일 이름. 오류 메시지에 이 이름으로 나온다.
      files  작업 폴더에 미리 둘 파일 [{name, text} | {name, b64}]. 옆 모듈과 데이터 파일
      fixed  {seed, now}. 주면 난수 시드와 현재 시각을 고정한다. 없으면 실행할 때마다 다르다.
    nap(초)은 중지 버튼에 깨는 잠이다. 중지되어 깼으면 True를 돌려준다.
    """
    options = json.loads(options)
    name = options.get("name") or NAME
    fixed = options.get("fixed")
    workdir = run_env.Workdir(WORK, options.get("files") or [])
    inside = workdir.path + "/"
    ns = {"__name__": "__main__"}

    def input(prompt=""):
        prompt = str(prompt)
        sys.stdout.flush()
        value = read(prompt)
        if value == STOP:
            raise KeyboardInterrupt
        if value == NOINPUT:
            raise EOFError("실행 중에는 입력을 받을 수 없는 환경입니다")
        if value is None:
            raise EOFError("입력이 더 없습니다")
        print(f"{prompt}{value}")  # 터미널처럼 입력한 값을 출력에 남긴다
        return value

    ns["input"] = input

    # 자는 동안에도 중지 버튼이 바로 듣게 한다.
    real_sleep = time.sleep

    def sleep(secs):
        if secs < 0:
            raise ValueError("sleep length must be non-negative")
        sys.stdout.flush()
        if nap(secs):
            raise KeyboardInterrupt

    wait = sleep if nap is not None else real_sleep
    clock = None
    result = "error"
    files = []
    entered = False
    try:
        workdir.enter()
        entered = True
        linecache.cache[name] = (len(src), None, src.splitlines(True), name)
        if fixed:
            random.seed(fixed.get("seed", run_env.DEFAULT_SEED))
            clock = run_env.FixedClock(fixed.get("now", run_env.DEFAULT_NOW), wait=wait,
                                       mine=lambda filename: filename == name or filename.startswith(inside))
            clock.install()
        else:
            random.seed()  # 앞서 고정해 실행한 흔적을 지운다
            time.sleep = wait
        try:
            exec(compile(src, name, "exec"), ns)
            result = "ok"
        except KeyboardInterrupt:
            result = "stopped"
        except SystemExit:
            result = "ok"
        except BaseException as e:  # 작성한 코드의 오류를 그대로 보여 준다
            te = traceback.TracebackException(type(e), e, e.__traceback__)
            te.stack = traceback.StackSummary.from_list(
                [f for f in te.stack if f.filename == name or f.filename.startswith(inside)])
            sys.stdout.flush()
            print(workdir.strip("".join(te.format())), file=sys.stderr, end="")
            result = "error"
    except KeyboardInterrupt:
        result = "stopped"
    finally:
        # 중지 신호가 정리하는 도중에 올 수도 있다. 정리는 여러 번 해도 같으므로 다시 한다.
        for _ in range(3):
            try:
                if clock is not None:
                    clock.uninstall()
                time.sleep = real_sleep
                sys.stdout.flush()
                sys.stderr.flush()
                # 프로그램이 끝나면 닫지 않은 파일도 닫힌다. 이름공간을 비워 같은 상태로 만든 뒤에 파일을 본다.
                ns.clear()
                gc.collect()
                if entered:
                    files = workdir.changes()
                workdir.leave()
                break
            except KeyboardInterrupt:
                result = "stopped"
                files = []
    return json.dumps({"result": result, "files": files}, ensure_ascii=False)
