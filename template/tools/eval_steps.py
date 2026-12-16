#!/usr/bin/env python3
"""식 하나를 Python의 평가 순서대로 한 번에 평가 하나씩 줄여 JSON으로 만든다.

사용법: python3 tools/eval_steps.py examples/NAME.eval > data/NAME.eval.json

NAME.eval은 준비 코드, "---" 줄, 식 하나로 이루어진다. 준비 코드가 없으면 식만 적는다.
같은 이름의 .in 파일이 있으면 그 줄들을 input()에 차례로 준다.

expr_steps.py의 일반형이다. 이름은 값으로 바뀌고, 호출, 연산, 비교, not, and, or, 첨자,
메서드 호출을 준비 코드의 이름 공간에서 실제로 평가한다.

단계마다 다음을 적는다.
  text     그때의 식
  span     그 식에서 다음에 평가할 부분의 [시작, 끝)
  sub      그 부분의 글자
  value    평가한 값의 repr
  type     값의 자료형 이름
  from     다음 줄에서 그 값이 놓인 [시작, 끝)
  skipped  이 평가 때문에 끝내 평가하지 않는 부분들의 [시작, 끝) (and, or, 조건식)
  out      평가하는 동안 출력된 글자
  error    평가가 오류로 끝났을 때의 종류와 메시지. 이 단계가 마지막이 된다.
마지막 단계는 span이 null이다.

이어 쓴 비교(a < b < c)는 첫 비교를 평가한 뒤 `값 and b < c` 꼴로 바꿔 적는다.
"""
import ast
import builtins
import contextlib
import io
import json
import sys
import types
from pathlib import Path

OPS = {ast.Pow: "**", ast.USub: "-", ast.UAdd: "+", ast.Invert: "~", ast.Not: "not",
       ast.And: "and", ast.Or: "or"}
# 값으로 바꿔 적지 않는 것: 함수, 클래스, 모듈
OPAQUE = (types.FunctionType, types.BuiltinFunctionType, types.MethodType, types.ModuleType, type)


class Node:
    """식의 조각 하나. parts에는 글자열과 자식 조각이 원문 순서대로 놓인다."""

    def __init__(self, kind, tree, parts=(), op=None):
        self.kind = kind  # name const atom unary binop boolop compare call method attr subscript ifexp display pass value
        self.tree = tree  # 평가에 쓰는 ast 식
        self.op = op
        self.parts = list(parts)
        self.pre = self.post = ""  # 사용자가 쓴 묶음 괄호
        self.parent = None
        self.done = False
        self.value = None
        self.text = None  # 값이 된 뒤에 적을 글자
        self.asis = False  # 글자를 그대로 둠 (괄호를 덧붙이지 않음)
        self.chained = False  # 이어 쓴 비교를 나눠 만든 and
        for p in self.parts:
            if isinstance(p, Node):
                p.parent = self

    @property
    def kids(self):
        return [p for p in self.parts if isinstance(p, Node)]


class Reducer:
    def __init__(self, src, env):
        self.src = src
        self.env = env
        self.nvals = 0
        self.keep = []  # 바꿔 낀 ast 조각. id가 다시 쓰이지 않게 붙잡아 둔다.
        self.where = {}
        self.starts = [0]
        for line in src.splitlines(True):
            self.starts.append(self.starts[-1] + len(line))
        self.lines = src.splitlines(True)
        tree = ast.parse(src, mode="eval")
        self.top = tree
        self.index(tree)
        self.root = self.build(tree.body, 0, len(src))

    # ---- 원문 위치

    def pos(self, lineno, col):
        """ast의 (줄, UTF-8 바이트 칸)을 글자 위치로 바꾼다."""
        line = self.lines[lineno - 1].encode("utf-8")
        return self.starts[lineno - 1] + len(line[:col].decode("utf-8"))

    def span(self, node):
        return self.pos(node.lineno, node.col_offset), self.pos(node.end_lineno, node.end_col_offset)

    # ---- ast 조각 바꿔 끼우기

    def index(self, tree):
        for parent in ast.walk(tree):
            for field, value in ast.iter_fields(parent):
                if isinstance(value, ast.AST):
                    self.where[id(value)] = (parent, field, None)
                elif isinstance(value, list):
                    for i, v in enumerate(value):
                        if isinstance(v, ast.AST):
                            self.where[id(v)] = (parent, field, i)

    def swap(self, old, new):
        parent, field, i = self.where[id(old)]
        if i is None:
            setattr(parent, field, new)
        else:
            getattr(parent, field)[i] = new
        self.keep.append(old)
        self.index(parent)

    def hold(self, value):
        """값을 이름 공간에 맡기고, 그 값을 가리키는 ast 이름을 돌려준다."""
        self.nvals += 1
        name = f"__v{self.nvals}"
        self.env[name] = value
        return ast.Name(id=name, ctx=ast.Load())

    # ---- 원문에서 조각 나무 만들기

    def build(self, node, lo, hi):
        """node와 그것을 감싼 묶음 괄호를 조각으로 만든다. 괄호는 [lo, hi) 안에서만 찾는다."""
        src = self.src
        a, b = self.span(node)
        ea, eb = a, b
        while True:
            i = ea - 1
            while i >= lo and src[i].isspace():
                i -= 1
            j = eb
            while j < hi and src[j].isspace():
                j += 1
            if i >= lo and j < hi and src[i] == "(" and src[j] == ")":
                ea, eb = i, j + 1
            else:
                break
        n = self.make(node, a, b)
        n.a, n.b = ea, eb
        if n.done:
            n.text = src[ea:eb]
        else:
            n.pre, n.post = src[ea:a], src[b:eb]
        return n

    def compose(self, kind, node, a, b, children, lo=None, hi=None, op=None):
        """자식 ast들을 조각으로 만들고, 사이의 글자와 함께 원문 순서대로 엮는다."""
        lo = a if lo is None else lo
        hi = b if hi is None else hi
        kids = sorted((self.build(c, lo, hi) if isinstance(c, ast.AST) else c for c in children),
                      key=lambda k: k.a)
        parts = []
        at = a
        for k in kids:
            parts.append(self.src[at:k.a])
            parts.append(k)
            at = k.b
        parts.append(self.src[at:b])
        return Node(kind, node, parts, op)

    def make(self, node, a, b):
        src = self.src
        if isinstance(node, ast.Constant):
            n = Node("const", node)
            n.done, n.value, n.asis = True, node.value, True
            return n
        if isinstance(node, ast.Name):
            return Node("name", node, [src[a:b]])
        if isinstance(node, ast.UnaryOp):
            return self.compose("unary", node, a, b, [node.operand], op=OPS.get(type(node.op)))
        if isinstance(node, ast.BinOp):
            return self.compose("binop", node, a, b, [node.left, node.right], op=OPS.get(type(node.op)))
        if isinstance(node, ast.BoolOp):
            return self.make_boolop(node, a, b)
        if isinstance(node, ast.Compare):
            return self.compose("compare", node, a, b, [node.left, *node.comparators])
        if isinstance(node, ast.Call):
            return self.make_call(node, a, b)
        if isinstance(node, ast.Attribute):
            return self.compose("attr", node, a, b, [node.value])
        if isinstance(node, ast.Subscript):
            return self.compose("subscript", node, a, b, [node.value, node.slice])
        if isinstance(node, ast.IfExp):
            n = self.compose("ifexp", node, a, b, [node.body, node.test, node.orelse])
            n.body, n.test, n.orelse = n.kids
            return n
        if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
            return self.compose("display", node, a, b, node.elts)
        if isinstance(node, ast.Dict):
            return self.compose("display", node, a, b, [k for k in node.keys if k is not None] + node.values)
        if isinstance(node, ast.Slice):
            return self.compose("pass", node, a, b, [x for x in (node.lower, node.upper, node.step) if x])
        if isinstance(node, ast.Starred):
            return self.compose("pass", node, a, b, [node.value])
        # 람다, 컴프리헨션, f-문자열 등은 통째로 한 번에 평가한다.
        return Node("atom", node, [src[a:b]])

    def make_boolop(self, node, a, b):
        """a and b and c를 (a and b) and c로 나눠 둘씩 평가한다."""
        op = OPS[type(node.op)]
        kids = [self.build(v, a, b) for v in node.values]
        left = kids[0]
        for right in kids[1:-1]:
            tree = ast.BoolOp(op=node.op, values=[left.tree, right.tree])
            inner = Node("boolop", tree, [left, self.src[left.b:right.a], right], op)
            inner.a, inner.b = left.a, right.b
            left = inner
        right = kids[-1]
        node.values = [left.tree, right.tree]
        self.index(node)
        parts = [self.src[a:left.a], left, self.src[left.b:right.a], right, self.src[right.b:b]]
        return Node("boolop", node, parts, op)

    def make_call(self, node, a, b):
        src = self.src
        func = node.func
        fb = self.span(func)[1]
        head = None
        if isinstance(func, ast.Attribute):
            # 메서드 호출: 대상만 먼저 평가하고, 메서드를 꺼내는 일은 호출과 한 단계로 본다.
            head = self.build_method(func, a, b)
            fb = head.b
        elif not isinstance(func, ast.Name):
            head = self.build(func, a, b)
            fb = head.b
        open_ = fb
        while src[open_] != "(":
            open_ += 1
        # 인자의 묶음 괄호는 호출 괄호 안쪽에서만 찾는다.
        args = [*node.args, *(kw.value for kw in node.keywords)]
        return self.compose("call", node, a, b, ([head] if head else []) + args, open_ + 1, b - 1)

    def build_method(self, func, lo, hi):
        a, b = self.span(func)
        n = self.compose("method", func, a, b, [func.value])
        n.a, n.b = a, b
        return n

    # ---- 글자로 적기

    def render(self):
        """지금의 식과, 조각마다의 자리. spans는 값 글자의 자리, outer는 괄호까지의 자리."""
        spans, outer = {}, {}

        def walk(n, at):
            if n.done:
                s = n.text
                if needs_paren(n):
                    spans[id(n)] = (at + 1, at + 1 + len(s))
                    s = f"({s})"
                else:
                    spans[id(n)] = (at, at + len(s))
                outer[id(n)] = (at, at + len(s))
                return s
            s = n.pre
            for p in n.parts:
                s += p if isinstance(p, str) else walk(p, at + len(s))
            s += n.post
            spans[id(n)] = (at + len(n.pre), at + len(s) - len(n.post))
            outer[id(n)] = (at, at + len(s))
            return s

        return walk(self.root, 0), spans, outer

    # ---- 평가 순서

    def pending(self, n):
        """n 안에서 Python이 다음에 평가할 조각. 없으면 None."""
        if n.done:
            return None
        if n.kind in ("name", "atom"):
            return n
        if n.kind == "boolop":
            left, right = n.kids
            if not left.done:
                return self.pending(left)
            if decides(n.op, left.value):
                return n  # 오른쪽은 평가하지 않는다
            return self.pending(right) or n
        if n.kind == "ifexp":
            if not n.test.done:
                return self.pending(n.test)
            chosen = n.body if n.test.value else n.orelse
            return self.pending(chosen) or n
        kids = n.kids
        if n.kind == "compare" and len(n.tree.ops) > 1:
            kids = kids[:2]  # 이어 쓴 비교는 앞의 둘만 있으면 첫 비교를 한다
        for c in kids:
            p = self.pending(c)
            if p is not None:
                return p
        return None if n.kind in ("pass", "method") else n

    def run(self, tree):
        code = compile(ast.fix_missing_locations(ast.Expression(body=tree)), "<expr>", "eval")
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                value = eval(code, self.env)
        except Exception as e:
            e.out = buf.getvalue()
            raise
        return value, buf.getvalue()

    def finish(self, n, value, text, asis=False):
        name = self.hold(value)
        self.swap(n.tree, name)
        n.tree = name
        n.done, n.value, n.text, n.asis = True, value, text, asis

    def split_chain(self, n, value):
        """a < b < c에서 a < b의 값이 나왔다. `값 and b < c`로 바꿔 놓고 값 조각을 돌려준다."""
        mid = n.kids[1]
        first = Node("value", self.hold(value))
        first.done, first.value, first.text = True, value, repr(value)
        at = next(i for i, p in enumerate(n.parts) if p is mid)
        rest_tree = ast.Compare(left=mid.tree, ops=n.tree.ops[1:], comparators=n.tree.comparators[1:])
        rest = Node("compare", rest_tree, n.parts[at:])
        parent = n.parent
        if parent is not None and parent.chained and parent.kids[1] is n:
            # 앞에서 이미 나눈 비교의 나머지다. (앞 and 값) and 나머지로 묶어 왼쪽부터 읽게 한다.
            left = parent.kids[0]
            head = Node("boolop", ast.BoolOp(op=ast.And(), values=[left.tree, first.tree]), [left, " and ", first], "and")
            head.chained = True
            parent.parts = [head, " and ", rest]
            head.parent = rest.parent = parent
            parent.tree.values = [head.tree, rest_tree]
            self.keep.append(n.tree)
            self.index(parent.tree)
            return first
        new = Node("boolop", ast.BoolOp(op=ast.And(), values=[first.tree, rest_tree]), [first, " and ", rest], "and")
        new.chained = True
        new.pre, new.post = n.pre, n.post
        if not new.pre and parent is not None and parent.kind == "unary":
            new.pre, new.post = "(", ")"  # not은 and보다 먼저 묶인다
        if parent is None:
            self.root = new
        else:
            parent.parts[next(i for i, p in enumerate(parent.parts) if p is n)] = new
            new.parent = parent
        self.swap(n.tree, new.tree)
        return first

    def steps(self):
        steps = []
        carried = ""  # 줄이 바뀌지 않는 평가에서 나온 출력
        fresh = None  # 바로 앞 단계에서 나온 값이 지금 줄에서 놓인 자리
        while True:
            text, spans, outer = self.render()
            step = {"text": text, "span": None}
            if fresh is not None:
                step["from"] = fresh
            n = self.pending(self.root)
            if n is None:
                steps.append(step)
                break
            a, b = outer[id(n)]
            chain = n.kind == "compare" and len(n.tree.ops) > 1
            skipped = []
            if chain:
                left, mid = n.kids[:2]
                a, b = outer[id(left)][0], outer[id(mid)][1]
                tree = ast.Compare(left=left.tree, ops=[n.tree.ops[0]], comparators=[mid.tree])
            else:
                tree = n.tree
                if n.kind == "boolop" and decides(n.op, n.kids[0].value):
                    skipped = [list(outer[id(n.kids[1])])]
                elif n.kind == "ifexp":
                    skipped = [list(outer[id(n.orelse if n.test.value else n.body)])]
            step.update(span=[a, b], sub=text[a:b])
            try:
                value, out = self.run(tree)
            except Exception as e:
                step["error"] = {"type": type(e).__name__, "message": str(e)}
                if carried + e.out:
                    step["out"] = carried + e.out
                steps.append(step)
                break
            carried += out
            if chain:
                target = self.split_chain(n, value)
            else:
                # 적힌 글자가 바뀌지 않으면 단계로 세지 않는다: 함수 이름, [1, 2], -3, (-2) ** 2의 (-2)
                inner = text[spans[id(n)][0]:spans[id(n)][1]]
                keep = isinstance(value, OPAQUE) or n.kind == "display" or repr(value) == inner
                self.finish(n, value, text[a:b] if keep else repr(value), asis=keep)
                if keep or self.render()[0] == text:
                    n.text, n.asis = text[a:b], True
                    continue
                target = n
            step.update(value=repr(value), type=type(value).__name__)
            if skipped:
                step["skipped"] = skipped
            if carried:
                step["out"] = carried
                carried = ""
            steps.append(step)
            # 줄이 바뀌지 않는 평가가 이어져도 값의 자리는 그대로이므로 지금 적어 둔다.
            fresh = list(self.render()[1][id(target)])
        return steps


def decides(op, value):
    """and, or에서 왼쪽 값만으로 결과가 정해지는가."""
    return bool(value) if op == "or" else not value


def needs_paren(n):
    """평가해서 나온 값을 적을 때 괄호가 있어야 하는 자리인가."""
    p = n.parent
    if p is None or n.asis:
        return False
    neg = n.text.startswith("-")
    number = isinstance(n.value, (int, float, complex)) and not isinstance(n.value, bool)
    if p.kind in ("attr", "method"):
        return number  # (3).bit_length()
    if p.kind == "binop":
        return neg and (p.kids[0] is not n or p.op == "**")  # (-2) ** 2, 2 - (-3)
    if p.kind == "unary":
        return neg and p.op != "not"  # -(-3)
    return False


def main():
    path = Path(sys.argv[1])
    spec = path.read_text(encoding="utf-8")
    lines = spec.splitlines()
    if "---" in lines:
        cut = lines.index("---")
        setup = "\n".join(lines[:cut]).strip("\n")
        expr = "\n".join(lines[cut + 1:]).strip()
    else:
        setup, expr = "", spec.strip()

    given = path.with_suffix(".in")
    pending = iter(given.read_text(encoding="utf-8").splitlines() if given.exists() else [])

    def fake_input(prompt=""):
        try:
            value = next(pending)
        except StopIteration:
            raise EOFError("입력이 더 없습니다") from None
        print(f"{prompt}{value}")  # 터미널처럼 입력한 값을 출력에 남긴다
        return value

    env = {"__name__": "__main__"}
    real_input = builtins.input
    builtins.input = fake_input
    try:
        if setup:
            with contextlib.redirect_stdout(io.StringIO()):
                exec(compile(setup, "<setup>", "exec"), env)
        reducer = Reducer(expr, env)
        steps = reducer.steps()
    finally:
        builtins.input = real_input

    data = {"name": path.stem, "expr": expr, "setup": setup, "steps": steps}
    last = steps[-1]
    if "error" in last:
        data["error"] = last["error"]
    else:
        data["result"] = last["text"]
        data["type"] = type(reducer.root.value).__name__
    json.dump(data, sys.stdout, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
