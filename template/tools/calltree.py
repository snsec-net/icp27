#!/usr/bin/env python3
"""예제 .py를 실제로 실행해, 파일 안에서 정의한 함수의 호출을 트리로 적는다.

사용법: python3 tools/calltree.py examples/fib.py > data/fib.calls.json

결과 JSON
  nodes   호출 하나가 노드 하나. id는 호출된 순서(0부터), parent는 이 호출을 부른 호출의 id (맨 위는 null)
          func 함수 이름, args 인수를 호출식처럼 적은 글 ("4", "3, 'A', 'C'"), ret 반환값(repr)
          callOrder, returnOrder는 호출된 순서와 반환한 순서 (1부터)
          예외로 끝난 호출은 ret이 null이고 raised에 예외 이름이 들어간다.
  events  호출과 반환을 일어난 순서대로. {type: 'call' | 'return', id}
  stdout  프로그램의 출력

실행은 trace.py의 Runner에 맡긴다. 옆에 같은 이름의 .in 파일이 있으면 첫 입력 묶음을 input()에 준다.
"""
import importlib.util
import inspect
import json
import re
import sys
from pathlib import Path

# 표준 라이브러리에도 trace 모듈이 있으므로 옆의 trace.py를 경로로 불러온다.
_spec = importlib.util.spec_from_file_location("pytrace", Path(__file__).with_name("trace.py"))
T = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T)

ADDRESS = re.compile(r"<__main__\.(\w+) object at 0x[0-9a-fA-F]+>")


def text(v):
    """값을 슬라이드에 실을 글로. 주소가 든 기본 표기는 'Order 객체'로 바꾼다."""
    return ADDRESS.sub(r"\1 객체", T.show(v))


class CallTracer:
    def __init__(self):
        self.nodes = []
        self.events = []
        self.stack = []    # 실행 중인 호출의 id
        self.failed = {}   # id(프레임) -> 방금 난 예외 이름
        self.nreturn = 0

    def __call__(self, frame, event, arg):
        code = frame.f_code
        if code.co_filename != T.FN:
            return None
        # 모듈, 클래스 본문, 람다와 컴프리헨션은 함수 호출로 세지 않는다.
        if code.co_name.startswith("<") or not code.co_flags & inspect.CO_NEWLOCALS:
            return self
        if event == "call":
            info = inspect.getargvalues(frame)
            parts = [text(info.locals[a]) for a in info.args]
            if info.varargs:
                parts += [text(v) for v in info.locals[info.varargs]]
            if info.keywords:
                parts += [f"{k}={text(v)}" for k, v in info.locals[info.keywords].items()]
            node = {"id": len(self.nodes), "parent": self.stack[-1] if self.stack else None,
                    "func": code.co_name, "args": ", ".join(parts), "ret": None,
                    "callOrder": len(self.nodes) + 1, "returnOrder": None}
            self.nodes.append(node)
            self.stack.append(node["id"])
            self.events.append({"type": "call", "id": node["id"]})
        elif event == "exception":
            self.failed[id(frame)] = arg[0].__name__
        elif event == "line":
            self.failed.pop(id(frame), None)
        elif event == "return":
            node = self.nodes[self.stack.pop()]
            self.nreturn += 1
            node["returnOrder"] = self.nreturn
            raised = self.failed.pop(id(frame), None)
            if raised and arg is None:
                node["raised"] = raised
            else:
                node["ret"] = text(arg)
            self.events.append({"type": "return", "id": node["id"]})
        return self


def main():
    path = Path(sys.argv[1])
    src = path.read_text(encoding="utf-8")
    given = path.with_suffix(".in")
    stdin = None
    if given.exists():
        stdin = []
        for line in given.read_text(encoding="utf-8").splitlines():
            if line.strip() == "---":
                break
            stdin.append(line)
    runner = T.Runner(src, path.name, stdin)
    tracer = CallTracer()
    runner.execute(tracer)
    result = runner.result()
    data = {"name": path.stem, "file": path.name, "nodes": tracer.nodes, "events": tracer.events,
            "stdout": result["stdout"]}
    if "error" in result:
        data["error"] = result["error"]
    json.dump(data, sys.stdout, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
