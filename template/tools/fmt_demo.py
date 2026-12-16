#!/usr/bin/env python3
"""형식 지정 문자열을 실제로 실행해 결과 글자열을 JSON으로 만든다.

사용법: python3 tools/fmt_demo.py examples/fmt_demo.fmt > data/fmt_demo.json

.fmt 파일에는 슬라이드에 실을 코드를 한 줄에 하나씩 적는다. 줄마다 '형식 문자열'.format(값, ...) 꼴이다.
  '{:10.3f}'.format(3.1415926)
  '{:>10}'.format('Python')
빈 줄은 건너뛴다.

rows의 항목 하나는 다음과 같다.
  code    슬라이드에 싣는 코드. 이 코드를 그대로 실행한다
  text    실행 결과 글자열
  fields  형식 지정마다 결과 글자열에서 시작하는 칸(start), 적힌 폭(width, 없으면 None),
          실제로 차지한 글자 수(len)
"""
import ast
import json
import re
import string
import sys
from pathlib import Path

# 형식 지정 문법: [[채움]정렬][부호][z][#][0][폭][묶음][.정밀도][자료형]
SPEC = re.compile(r"^(?:.?[<>=^])?[-+ ]?z?#?0?(\d+)?[_,]?(?:\.\d+)?[a-zA-Z%]?$")
CONVERT = {None: lambda v: v, "r": repr, "s": str, "a": ascii}


def fields_of(template, args):
    """형식 지정을 하나씩 따로 실행해, 결과 글자열에서 차지하는 자리를 잰다."""
    fields = []
    pos = 0
    auto = 0
    for literal, name, spec, conv in string.Formatter().parse(template):
        pos += len(literal)
        if name is None:
            continue
        if name == "":
            value, auto = args[auto], auto + 1
        else:
            value = args[int(name)]
        piece = format(CONVERT[conv](value), spec)
        m = SPEC.match(spec)
        fields.append({"start": pos, "width": int(m.group(1)) if m and m.group(1) else None, "len": len(piece)})
        pos += len(piece)
    return fields, pos


def row(code):
    """코드 한 줄에서 형식 문자열과 값을 읽고, 그 코드를 그대로 실행한다."""
    call = ast.parse(code, mode="eval").body
    literal = call.func.value if isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute) else None
    if not (isinstance(literal, ast.Constant) and isinstance(literal.value, str) and call.func.attr == "format") or call.keywords:
        sys.exit(f"fmt_demo.py: '형식 문자열'.format(값, ...) 꼴이 아니다: {code}")
    template = literal.value
    args = tuple(eval(compile(ast.Expression(a), "<fmt>", "eval")) for a in call.args)
    text = eval(code)  # 슬라이드에 싣는 코드를 그대로 실행한다
    fields, end = fields_of(template, args)
    assert end == len(text), (code, text, fields)
    return {"code": code, "text": text, "fields": fields}


def main():
    lines = Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()
    data = {"rows": [row(line.strip()) for line in lines if line.strip()]}
    if not data["rows"]:
        sys.exit(f"fmt_demo.py: {sys.argv[1]}에 코드가 없다")
    sys.stdout.write(json.dumps(data, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
