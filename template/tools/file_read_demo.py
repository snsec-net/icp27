#!/usr/bin/env python3
"""파일을 실제로 열어 읽으면서, 읽기 연산마다 돌려준 값과 읽는 위치를 JSON으로 적는다.

사용법: python3 tools/file_read_demo.py examples/file_read.read > data/file_read.json

.read 파일은 읽을 파일의 내용, "---" 줄, 실행할 코드로 이루어진다.
코드의 첫 줄은 파일을 여는 줄이고 (fp = open('hello.txt')), 다음 줄부터 읽기 연산을 한 줄에 하나씩 적는다.
파일 이름은 open()에 적은 이름이다. 내용은 "---" 앞 줄까지이며 마지막 줄의 줄바꿈도 내용에 든다.

결과: { file, text, open, steps: [{ op, result, pos }] }
  op는 실행한 코드, result는 돌려준 값의 repr, pos는 실행한 뒤의 fp.tell()이다.
"""
import ast
import json
import sys
import os
import tempfile
from pathlib import Path


def read_spec(path):
    """.read 파일에서 (파일 이름, 내용, 여는 줄, 읽기 연산들)을 꺼낸다."""
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    if "---" not in lines:
        sys.exit(f"file_read_demo.py: {path}에 --- 줄이 없다")
    cut = lines.index("---")
    text = "".join(line + "\n" for line in lines[:cut])
    code = [line for line in lines[cut + 1:] if line.strip()]
    if len(code) < 2:
        sys.exit(f"file_read_demo.py: {path}에 파일을 여는 줄과 읽기 연산이 있어야 한다")
    opened = [n for n in ast.walk(ast.parse(code[0])) if isinstance(n, ast.Call) and getattr(n.func, "id", None) == "open"]
    if not opened or not opened[0].args or not isinstance(opened[0].args[0], ast.Constant):
        sys.exit(f"file_read_demo.py: 첫 줄이 open('파일 이름') 꼴이 아니다: {code[0]}")
    return opened[0].args[0].value, text, code[0], code[1:]


def main():
    name, text, opening, ops = read_spec(sys.argv[1])
    steps = []
    here = os.getcwd()
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        try:
            # newline=""로 써서 줄바꿈 문자를 운영체제에 맞춰 바꾸지 않는다.
            with open(name, "w", encoding="utf-8", newline="") as out:
                out.write(text)
            scope = {}
            exec(opening, scope)  # 슬라이드에 적는 코드를 그대로 실행한다
            fp = scope["fp"]
            try:
                read = 0
                for op in ops:
                    result = eval(op, scope)
                    read += len(result)
                    pos = fp.tell()
                    # 글자 수와 tell()이 같은 내용(ASCII, \n 줄바꿈)이어야 위치를 글자 칸으로 그릴 수 있다.
                    assert pos == read, (op, pos, read)
                    steps.append({"op": op, "result": repr(result), "pos": pos})
            finally:
                fp.close()
        finally:
            os.chdir(here)

    data = {"file": name, "text": text, "open": opening, "steps": steps}
    sys.stdout.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
