#!/usr/bin/env python3
"""대화창(파이썬 쉘)에 입력할 줄을 실제로 실행해, 입력과 결과의 짝을 JSON으로 만든다.

사용법: python3 tools/session.py examples/prec_shell.repl > prec_shell.json

.repl 파일은 대화창에 칠 줄을 그대로 적는다. 들여쓴 줄은 앞 줄에 이어지는 줄이고, 빈 줄은 블록을 끝낸다.
"""
import code
import contextlib
import io
import json
import sys
from pathlib import Path


class Console(code.InteractiveConsole):
    def __init__(self):
        super().__init__(filename="<stdin>")
        self.buf = io.StringIO()
        self.failed = False

    def write(self, data):  # 오류 메시지는 여기로 온다
        self.failed = True
        self.buf.write(data)


def chunks(text):
    block = []
    for line in text.splitlines():
        if not line.strip():
            if block:
                yield block
            block = []
        elif line[0] in " \t" and block:
            block.append(line)
        else:
            if block:
                yield block
            block = [line]
    if block:
        yield block


def main():
    path = Path(sys.argv[1])
    console = Console()
    entries = []
    for block in chunks(path.read_text(encoding="utf-8")):
        console.buf = io.StringIO()
        console.failed = False
        with contextlib.redirect_stdout(console.buf):
            more = False
            for line in block:
                more = console.push(line)
            if more:
                console.push("")
        entries.append({"src": block, "out": console.buf.getvalue().rstrip("\n"), "err": console.failed})
    json.dump({"name": path.stem, "kind": "repl", "entries": entries}, sys.stdout, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
