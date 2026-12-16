#!/usr/bin/env python3
"""수식 하나를 Python의 평가 순서대로 한 번에 연산 하나씩 줄여 JSON으로 만든다.

사용법: python3 tools/expr_steps.py examples/precedence.expr > precedence.json

.expr 파일의 첫 줄이 식이다.

단계마다 줄 하나(text)와, 그 줄에서 다음에 계산할 부분의 위치(span, 0부터 세는 [시작, 끝))와
계산 결과(value)를 적는다. 마지막 단계는 span이 없다.
"""
import ast
import json
import sys
from pathlib import Path


def next_target(text):
    """가장 먼저 계산되는 이항 연산의 (시작, 끝, 값)."""
    tree = ast.parse(text, mode="eval")
    found = None

    def visit(node):
        nonlocal found
        if found is not None or not isinstance(node, ast.BinOp):
            return
        visit(node.left)
        visit(node.right)
        if found is None and isinstance(node.left, ast.Constant) and isinstance(node.right, ast.Constant):
            found = node

    visit(tree.body)
    if found is None:
        return None
    a, b = found.col_offset, found.end_col_offset
    value = eval(compile(ast.Expression(found), "<expr>", "eval"))
    if a > 0 and b < len(text) and text[a - 1] == "(" and text[b] == ")":
        a, b = a - 1, b + 1
    return a, b, value


def main():
    lines = Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()
    if not lines or not lines[0].strip():
        sys.exit(f"expr_steps.py: {sys.argv[1]}의 첫 줄에 식이 없다")
    text = lines[0]
    steps = []
    while True:
        target = next_target(text)
        if target is None:
            steps.append({"text": text, "span": None})
            break
        a, b, value = target
        steps.append({"text": text, "span": [a, b], "sub": text[a:b], "value": repr(value)})
        text = text[:a] + repr(value) + text[b:]
    for prev, cur in zip(steps, steps[1:]):
        a = prev["span"][0]
        cur["from"] = [a, a + len(prev["value"])]
    json.dump({"expr": steps[0]["text"], "result": steps[-1]["text"], "steps": steps},
              sys.stdout, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
