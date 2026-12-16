#!/usr/bin/env python3
"""예제 .py를 순서도로 그릴 구조로 바꿔 JSON으로 만든다. 실행하지 않고 ast로 읽기만 한다.

사용법: python3 tools/flow.py examples/grade.py > data/grade.flow.json

결과는 마디의 목록(nodes)이다. 마디마다 line(원문 줄 번호)과 text(원문 글자)가 있다.
  kind: process   대입문과 그 밖의 한 줄짜리 문장
        io        input()이나 print()를 부르는 문장
        decision  if 문. text는 조건식, then과 else는 마디의 목록.
                  elif는 else 안의 decision 하나로 들어가고 elif: true가 붙는다.
        loop      for 문과 while 문. text는 콜론을 뺀 머리줄, body는 마디의 목록.
                  loop는 "for" 또는 "while"이고, while에는 조건식 test가 따로 있다.
cols는 text가 그 줄에서 놓인 [시작, 끝) 글자 칸이다 (한 줄짜리일 때만).

함수 정의, try, with, break, continue, return, 반복문의 else는 아직 그리지 못해 오류로 끝난다.
"""
import ast
import json
import sys
from pathlib import Path

IO_NAMES = {"input", "print"}
SIMPLE = (ast.Assign, ast.AugAssign, ast.AnnAssign, ast.Expr, ast.Pass, ast.Delete,
          ast.Import, ast.ImportFrom, ast.Global, ast.Nonlocal, ast.Assert)
UNSUPPORTED = {ast.Break: "break", ast.Continue: "continue", ast.Return: "return", ast.Try: "try 문",
               ast.With: "with 문", ast.FunctionDef: "함수 정의", ast.ClassDef: "클래스 정의"}


class Flow:
    def __init__(self, src):
        self.src = src
        self.lines = src.splitlines()

    def segment(self, lineno, col, end_lineno, end_col):
        """원문 조각과, 한 줄짜리이면 그 줄에서의 글자 칸."""
        if lineno == end_lineno:
            raw = self.lines[lineno - 1].encode("utf-8")
            a = len(raw[:col].decode("utf-8"))
            b = len(raw[:end_col].decode("utf-8"))
            return self.lines[lineno - 1][a:b], [a, b]
        first = self.lines[lineno - 1].encode("utf-8")[col:].decode("utf-8")
        last = self.lines[end_lineno - 1].encode("utf-8")[:end_col].decode("utf-8")
        middle = self.lines[lineno:end_lineno - 1]
        # 여러 줄에 걸친 문장은 한 줄로 이어 적는다.
        return " ".join(s.strip() for s in [first, *middle, last]), None

    def of(self, node):
        return self.segment(node.lineno, node.col_offset, node.end_lineno, node.end_col_offset)

    def node(self, kind, line, text, cols, **more):
        n = {"kind": kind, "line": line, "text": text}
        if cols:
            n["cols"] = cols
        n.update(more)
        return n

    def block(self, stmts):
        return [self.stmt(s) for s in stmts]

    def stmt(self, s):
        if isinstance(s, ast.If):
            text, cols = self.of(s.test)
            orelse = self.block(s.orelse)
            # elif는 else 안에 if 하나만 있고, 그 if가 else보다 덜 들여쓰이지 않은 꼴이다.
            if len(s.orelse) == 1 and isinstance(s.orelse[0], ast.If) and s.orelse[0].col_offset == s.col_offset:
                orelse[0]["elif"] = True
            return self.node("decision", s.lineno, text, cols, then=self.block(s.body), **{"else": orelse})
        if isinstance(s, (ast.For, ast.While)):
            if s.orelse:
                self.fail(s.orelse[0], "반복문의 else")
            head = s.iter if isinstance(s, ast.For) else s.test
            text, cols = self.segment(s.lineno, s.col_offset, head.end_lineno, head.end_col_offset)
            more = {"loop": "for" if isinstance(s, ast.For) else "while"}
            if isinstance(s, ast.While):
                more["test"] = self.of(s.test)[0]
            else:
                more["target"] = self.of(s.target)[0]
                more["iter"] = self.of(s.iter)[0]
            return self.node("loop", s.lineno, text, cols, body=self.block(s.body), **more)
        if isinstance(s, SIMPLE):
            text, cols = self.of(s)
            calls = (c.func.id for c in ast.walk(s) if isinstance(c, ast.Call) and isinstance(c.func, ast.Name))
            kind = "io" if any(name in IO_NAMES for name in calls) else "process"
            return self.node(kind, s.lineno, text, cols)
        self.fail(s, UNSUPPORTED.get(type(s), type(s).__name__))

    def fail(self, s, what):
        sys.exit(f"flow.py: {s.lineno}행—{what}: 아직 순서도로 그리지 못한다")


def main():
    path = Path(sys.argv[1])
    src = path.read_text(encoding="utf-8")
    flow = Flow(src)
    data = {"name": path.stem, "file": path.name, "nodes": flow.block(ast.parse(src).body)}
    json.dump(data, sys.stdout, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
