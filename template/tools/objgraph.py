#!/usr/bin/env python3
"""예제 .py를 실제로 실행해 단계마다 이름과 객체의 참조 관계를 JSON으로 만든다.

사용법: python3 tools/objgraph.py examples/alias_list.py > data/alias_list.refs.json

단계는 trace.py의 단계와 하나씩 대응한다. trace.py의 Tracer를 물려받아, 스냅숏을 찍을 때마다
그 순간의 객체 그래프를 함께 적어 둔다. 단계를 만드는 방법은 Tracer.steps()를 그대로 쓴다.

결과 JSON
  steps[i].frames  trace와 같은 순서, 같은 id. 변수는 {name, value}(값을 바로 적음) 또는 {name, ref}(객체 번호)
  steps[i].heap    그 순간 프레임에서 닿는 객체. 번호 -> {kind, type, items | pairs | attrs, cls}
  steps[i].caption 클래스와 객체에 관한 단계에서 trace의 설명을 대신할 문장 (있을 때만)
  order            객체 번호를 처음 나타난 순서로. first, last는 나타난 첫 단계와 마지막 단계, size는 가장 클 때의 칸 수

int, float, bool, None, str은 객체로 그리지 않고 값(repr)을 바로 적는다. 함수와 모듈은 프레임에서 뺀다.
객체 번호는 처음 나타난 순서대로 1부터 매기고, 객체가 살아 있는 동안 바뀌지 않는다.
"""
import importlib.util
import inspect
import json
import re
import sys
import types
from pathlib import Path

# 표준 라이브러리에도 trace 모듈이 있으므로 옆의 trace.py를 경로로 불러온다.
_spec = importlib.util.spec_from_file_location("pytrace", Path(__file__).with_name("trace.py"))
T = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T)

INLINE = (int, float, bool, str, complex, type(None))
HIDDEN = (types.FunctionType, types.BuiltinFunctionType, types.MethodType, types.ModuleType)
NOT_ATTR = (types.FunctionType, classmethod, staticmethod, property)
ADDRESS = re.compile(r" at 0x[0-9a-fA-F]+")


def is_user_class(c):
    return isinstance(c, type) and c.__module__ == "__main__"


def is_class_body(f):
    """class 문의 본문을 실행하는 프레임인가. 함수와 달리 지역 변수 공간을 새로 만들지 않는다."""
    return f.f_code.co_name != "<module>" and not f.f_code.co_flags & inspect.CO_NEWLOCALS


class RefTracer(T.Tracer):
    def __init__(self, src, stdin=None, name="main.py"):
        super().__init__(src, stdin, name)
        self.keep = {}    # id(객체) -> 객체. 붙잡아 두어 실행 중에 id가 재사용되지 않게 한다.
        self.graphs = {}  # id(스냅숏의 frames 목록) -> 그 순간의 그래프

    def snapshot(self, frame):
        frames = super().snapshot(frame)
        chain = []
        f = frame
        while f is not None and f.f_code.co_filename == T.FN:
            chain.append(f)
            f = f.f_back
        self.graphs[id(frames)] = self.capture(list(reversed(chain)), frames)
        return frames

    def capture(self, chain, frames):
        """프레임에서 닿는 객체를 모두 찾아 지금 내용을 적는다. 객체는 아직 id(주소)로 가리킨다."""
        heap = {}

        def cell(v):
            if type(v) in INLINE:
                return {"value": repr(v)}
            return {"ref": visit(v)}

        def visit(o):
            key = id(o)
            if key in heap:
                return key
            self.keep[key] = o
            t = type(o)
            if is_user_class(o):
                e = heap[key] = {"kind": "class", "type": o.__name__}
                bases = [visit(b) for b in o.__bases__ if is_user_class(b)]
                if bases:
                    e["bases"] = bases
                e["attrs"] = [[k, cell(v)] for k, v in vars(o).items()
                              if not k.startswith("__") and not isinstance(v, NOT_ATTR)]
            elif t in (list, tuple):
                e = heap[key] = {"kind": t.__name__, "type": t.__name__}
                e["items"] = [cell(v) for v in o]
            elif t in (set, frozenset):
                e = heap[key] = {"kind": "set", "type": t.__name__}
                e["items"] = [cell(v) for v in o]
            elif t is dict:
                e = heap[key] = {"kind": "dict", "type": "dict"}
                e["pairs"] = [[repr(k), cell(v)] for k, v in o.items()]
            elif is_user_class(t) and hasattr(o, "__dict__"):
                cls = visit(t)  # 클래스가 객체보다 먼저 번호를 받는다
                e = heap[key] = {"kind": "instance", "type": t.__name__, "cls": cls}
                e["attrs"] = [[k, cell(v)] for k, v in vars(o).items()]
            else:
                heap[key] = {"kind": "other", "type": t.__name__, "repr": ADDRESS.sub("", T.show(o))}
            return key

        out = []
        for f, meta in zip(chain, frames):
            body = is_class_body(f)
            fr = {"id": meta["id"], "name": meta["name"], "kind": "class" if body else meta["kind"], "vars": []}
            for k, v in f.f_locals.items():
                if k.startswith("__") or isinstance(v, HIDDEN):
                    continue
                fr["vars"].append({"name": k, **cell(v)})
            if body:  # 설명 문장에만 쓴다
                fr["defs"] = [k for k, v in f.f_locals.items() if isinstance(v, types.FunctionType)]
            out.append(fr)
        return {"frames": out, "heap": heap}

    def ref_steps(self):
        """Tracer.steps()가 만든 단계마다 그래프를 붙이고 객체 번호를 매긴다."""
        steps = self.steps()
        num = {}
        graphs = []
        for s in steps:
            g = self.graphs.get(id(s["frames"]))
            if g is None:  # 실행 전
                g = {"frames": [{"id": "global", "name": "전역", "kind": "global", "vars": []}], "heap": {}}
            for key in g["heap"]:
                num.setdefault(key, len(num) + 1)
            graphs.append(g)

        def renum(c):
            return {"ref": num[c["ref"]]} if "ref" in c else c

        out = []
        seen = {}
        for i, (s, g) in enumerate(zip(steps, graphs)):
            heap = {}
            for key, e in g["heap"].items():
                n = num[key]
                e = dict(e)
                size = 0
                if "items" in e:
                    e["items"] = [renum(c) for c in e["items"]]
                    size = len(e["items"])
                if "pairs" in e:
                    e["pairs"] = [[k, renum(c)] for k, c in e["pairs"]]
                    size = len(e["pairs"])
                if "attrs" in e:
                    e["attrs"] = [[k, renum(c)] for k, c in e["attrs"]]
                    size = len(e["attrs"])
                if "cls" in e:
                    e["cls"] = num[e["cls"]]
                if "bases" in e:
                    e["bases"] = [num[b] for b in e["bases"]]
                heap[str(n)] = e
                o = seen.setdefault(n, {"id": n, "kind": e["kind"], "type": e["type"], "first": i, "last": i, "size": 0})
                o["last"] = i
                o["size"] = max(o["size"], size)
            frames = []
            for fr in g["frames"]:
                vars_ = [{"name": v["name"], **renum(v)} for v in fr["vars"]]
                frames.append({"id": fr["id"], "name": fr["name"], "kind": fr["kind"], "vars": vars_})
            step = {"frames": frames, "heap": heap}
            text = recaption(s, steps[i - 1] if i else None, g, graphs[i - 1] if i else None, num)
            if text and text != s["caption"]:
                step["caption"] = text
            out.append(step)
        order = sorted(seen.values(), key=lambda o: o["id"])
        return out, order


def recaption(s, prev_s, g, prev_g, num):
    """클래스와 객체에 관한 단계의 설명. trace.py의 문장은 함수 호출을 기준으로 쓰여 있어 이런 단계에 맞지 않는다."""
    if prev_g is None or s["line"] is None:
        return None
    head = f"{s['line']}행—"
    body = s["caption"].split("—", 1)[1] if "—" in s["caption"] else s["caption"]
    inner = g["frames"][-1]
    was = prev_g["frames"][-1]
    k = s["kind"]
    if k == "call" and inner["kind"] == "class":
        return head + f"클래스 {inner['name']} 정의 시작"
    if k == "resume" and was["kind"] == "class":
        return head + f"클래스 {was['name']} 정의"
    if k == "line" and inner["kind"] == "class" and was["id"] == inner["id"]:
        parts = [f"메소드 {n} 정의" for n in inner["defs"] if n not in was["defs"]]
        old = {v["name"] for v in was["vars"]}
        parts += [f"클래스 변수 {v['name']} 생성" for v in inner["vars"] if v["name"] not in old]
        return head + ", ".join(parts) if parts else None
    born = [e for key, e in g["heap"].items() if key not in prev_g["heap"] and e["kind"] == "instance"]
    if k == "call" and born:
        return head + f"{born[0]['type']} 객체 생성, " + body
    if k == "resume" and s.get("callee") == "__init__" and body.startswith("반환값을 "):
        return head + "만든 객체를 " + body[len("반환값을 "):]
    if k == "line" and body == "실행":
        # trace.py는 변수의 표기가 그대로면 바뀐 것을 알지 못한다. 객체 안에서 바뀐 것을 찾아 적는다.
        parts = []
        for key, e in g["heap"].items():
            before = prev_g["heap"].get(key)
            if before is None:
                continue
            if e["kind"] in ("list", "dict", "set"):
                parts += grown(e, before)
                continue
            if e["kind"] != "instance":
                continue
            old = dict((a, json.dumps(c)) for a, c in before["attrs"])
            names = [v["name"] for v in inner["vars"] if v.get("ref") == key]
            owner = names[0] if names else "객체"
            for a, c in e["attrs"]:
                if a not in old:
                    parts.append(f"{owner}의 속성 {a} 생성")
                elif old[a] != json.dumps(c) and "value" in c:
                    parts.append(f"{owner}의 속성 {a} 값 변경")
        return head + ", ".join(parts) if parts else None
    return None


KOREAN = {"list": "리스트", "dict": "딕셔너리", "set": "집합"}


def grown(e, before):
    """리스트, 딕셔너리, 집합의 내용이 바뀌었으면 그 설명. 값 하나가 늘었으면 그 값을 적는다."""
    cells = e.get("items") or e.get("pairs") or []
    old = before.get("items") or before.get("pairs") or []
    if cells == old:
        return []
    name = KOREAN[e["kind"]]
    if len(cells) == len(old) + 1 and cells[:-1] == old:
        added = cells[-1]
        if e["kind"] == "dict":
            return [f"{name}에 키 {added[0]} 추가"]
        if "value" in added:
            return [f"{name}에 {added['value']} 추가"]
    return [f"{name} 내용 변경"]


def main():
    path = Path(sys.argv[1])
    src = path.read_text(encoding="utf-8")
    given = path.with_suffix(".in")
    stdin = None
    if given.exists():  # trace.py처럼 첫 입력 묶음으로 실행한다
        stdin = []
        for line in given.read_text(encoding="utf-8").splitlines():
            if line.strip() == "---":
                break
            stdin.append(line)
    tracer = RefTracer(src, stdin, path.name)
    tracer.runner.execute(tracer)
    steps, order = tracer.ref_steps()
    data = {"name": path.stem, "file": path.name, "steps": steps, "order": order}
    json.dump(data, sys.stdout, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
