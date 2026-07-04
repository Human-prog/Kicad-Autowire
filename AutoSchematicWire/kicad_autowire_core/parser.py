from __future__ import annotations

import math
import re
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Optional, Union


@dataclass
class Atom:
    value: str
    quoted: bool = False


SExpr = Union[Atom, List["SExpr"]]


def atom(value, quoted: bool = False) -> Atom:
    return Atom(str(value), quoted=quoted)


def atom_text(node: SExpr) -> str:
    if not isinstance(node, Atom):
        raise TypeError(f"Expected Atom, got {type(node).__name__}")
    return node.value


def is_list_named(node: SExpr, name: str) -> bool:
    return isinstance(node, list) and bool(node) and isinstance(node[0], Atom) and node[0].value == name


_TOKEN_RE = re.compile(
    r'''
    \s*(?:(?P<lpar>\()|(?P<rpar>\))|(?P<string>"(?:\\.|[^"\\])*")|(?P<atom>[^\s()]+))
    ''',
    re.VERBOSE,
)


def _unescape_string(s: str) -> str:
    body = s[1:-1]
    return bytes(body, "utf-8").decode("unicode_escape")


def _escape_string(s: str) -> str:
    return s.replace("\\", "\\\\").replace('"', '\\"')


def parse_sexpr(source: str) -> SExpr:
    tokens: List[Union[str, Atom]] = []
    pos = 0

    while pos < len(source):
        m = _TOKEN_RE.match(source, pos)
        if not m:
            if source[pos:].strip() == "":
                break
            raise ValueError(f"Could not parse at byte {pos}: {source[pos:pos + 80]!r}")

        pos = m.end()

        if m.group("lpar"):
            tokens.append("(")
        elif m.group("rpar"):
            tokens.append(")")
        elif m.group("string"):
            tokens.append(Atom(_unescape_string(m.group("string")), quoted=True))
        elif m.group("atom"):
            tokens.append(Atom(m.group("atom"), quoted=False))

    stack: List[List[SExpr]] = []
    root: Optional[SExpr] = None

    for tok in tokens:
        if tok == "(":
            new_list: List[SExpr] = []
            if stack:
                stack[-1].append(new_list)
            stack.append(new_list)

        elif tok == ")":
            if not stack:
                raise ValueError("Unbalanced closing parenthesis")

            finished = stack.pop()

            if not stack:
                if root is not None:
                    raise ValueError("Multiple top-level S-expressions found")
                root = finished

        else:
            if not stack:
                raise ValueError(f"Atom outside list: {tok}")
            stack[-1].append(tok)  # type: ignore[arg-type]

    if stack:
        raise ValueError("Unbalanced opening parenthesis")

    if root is None:
        raise ValueError("Empty S-expression")

    return root


def _format_atom(x: Atom) -> str:
    if x.quoted:
        return '"' + _escape_string(x.value) + '"'
    return x.value


def format_sexpr(node: SExpr, indent: int = 0) -> str:
    if isinstance(node, Atom):
        return _format_atom(node)

    if not node:
        return "()"

    if all(isinstance(x, Atom) for x in node) and len(node) <= 6:
        return "(" + " ".join(format_sexpr(x, indent) for x in node) + ")"

    head = format_sexpr(node[0], indent)
    out = ["(" + head]
    child_indent = indent + 2

    for child in node[1:]:
        if isinstance(child, Atom):
            out[-1] += " " + format_sexpr(child, child_indent)
        else:
            out.append("\n" + " " * child_indent + format_sexpr(child, child_indent))

    out.append(")")
    return "".join(out)


def children_named(node: List[SExpr], name: str) -> List[List[SExpr]]:
    return [child for child in node if is_list_named(child, name)]  # type: ignore[list-item]


def first_child_named(node: List[SExpr], name: str) -> Optional[List[SExpr]]:
    for child in node:
        if is_list_named(child, name):
            return child  # type: ignore[return-value]
    return None


def child_atom_value(node: List[SExpr], child_name: str, idx: int = 1) -> Optional[str]:
    child = first_child_named(node, child_name)

    if child and len(child) > idx and isinstance(child[idx], Atom):
        return child[idx].value

    return None


def walk_lists(node: SExpr) -> Iterable[List[SExpr]]:
    if isinstance(node, list):
        yield node

        for child in node:
            yield from walk_lists(child)


@dataclass(frozen=True)
class LibPin:
    number: str
    name: str
    x: float
    y: float
    angle: float


@dataclass(frozen=True)
class SymbolInstance:
    ref: str
    lib_id: str
    x: float
    y: float
    angle: float
    unit: Optional[str]
    node: List[SExpr]


@dataclass(frozen=True)
class ResolvedPin:
    ref: str
    requested_pin: str
    pin_number: str
    pin_name: str
    x: float
    y: float
    angle: float


def parse_float_node(node: SExpr) -> float:
    return float(atom_text(node))


def fmt_num(x: float) -> str:
    if abs(x - round(x)) < 1e-9:
        return str(int(round(x)))

    return f"{x:.6f}".rstrip("0").rstrip(".")


def new_uuid_atom() -> Atom:
    return atom(str(uuid.uuid4()), quoted=True)


def load_schematic(path: Path) -> List[SExpr]:
    root = parse_sexpr(path.read_text(encoding="utf-8"))

    if not isinstance(root, list) or not is_list_named(root, "kicad_sch"):
        raise ValueError("Input file does not look like a KiCad .kicad_sch root")

    return root


def save_schematic(path: Path, root: List[SExpr]) -> None:
    path.write_text(format_sexpr(root) + "\n", encoding="utf-8")


def get_property(symbol_node: List[SExpr], prop_name: str) -> Optional[str]:
    for child in children_named(symbol_node, "property"):
        if len(child) >= 3 and isinstance(child[1], Atom) and isinstance(child[2], Atom):
            if child[1].value == prop_name:
                return child[2].value

    return None


def parse_at(node: List[SExpr]) -> tuple[float, float, float]:
    at = first_child_named(node, "at")

    if not at or len(at) < 3:
        raise ValueError("Node missing required (at x y [angle])")

    x = parse_float_node(at[1])
    y = parse_float_node(at[2])
    angle = parse_float_node(at[3]) if len(at) >= 4 and isinstance(at[3], Atom) else 0.0

    return x, y, angle


def find_symbol_instances(root: List[SExpr]) -> dict[str, SymbolInstance]:
    instances: dict[str, SymbolInstance] = {}

    for child in children_named(root, "symbol"):
        lib_id = child_atom_value(child, "lib_id")
        ref = get_property(child, "Reference")

        if not lib_id or not ref:
            continue

        x, y, angle = parse_at(child)
        unit = child_atom_value(child, "unit")

        instances[ref] = SymbolInstance(
            ref=ref,
            lib_id=lib_id,
            x=x,
            y=y,
            angle=angle,
            unit=unit,
            node=child,
        )

    return instances


def find_lib_symbol_node(root: List[SExpr], lib_id: str) -> Optional[List[SExpr]]:
    lib_symbols = first_child_named(root, "lib_symbols")

    if not lib_symbols:
        return None

    for child in children_named(lib_symbols, "symbol"):
        if len(child) >= 2 and isinstance(child[1], Atom) and child[1].value == lib_id:
            return child

    return None


def collect_lib_pins(lib_symbol_node: List[SExpr]) -> List[LibPin]:
    pins: List[LibPin] = []

    for node in walk_lists(lib_symbol_node):
        if not is_list_named(node, "pin"):
            continue

        at = first_child_named(node, "at")
        name_node = first_child_named(node, "name")
        number_node = first_child_named(node, "number")

        if not at or not name_node or not number_node:
            continue

        if len(at) < 3 or len(name_node) < 2 or len(number_node) < 2:
            continue

        x = parse_float_node(at[1])
        y = parse_float_node(at[2])
        angle = parse_float_node(at[3]) if len(at) >= 4 and isinstance(at[3], Atom) else 0.0

        pins.append(
            LibPin(
                number=atom_text(number_node[1]),
                name=atom_text(name_node[1]),
                x=x,
                y=y,
                angle=angle,
            )
        )

    return pins


def build_pin_index(root: List[SExpr]) -> dict[str, List[LibPin]]:
    index: dict[str, List[LibPin]] = {}

    for inst in find_symbol_instances(root).values():
        if inst.lib_id in index:
            continue

        lib_node = find_lib_symbol_node(root, inst.lib_id)

        if lib_node is not None:
            index[inst.lib_id] = collect_lib_pins(lib_node)

    return index


def find_pin_for_instance(inst: SymbolInstance, pins: List[LibPin], requested: str) -> LibPin:
    req = str(requested).strip()

    by_number = [p for p in pins if p.number == req]
    if by_number:
        return by_number[0]

    by_name = [p for p in pins if p.name == req]
    if by_name:
        return by_name[0]

    req_upper = req.upper()
    by_casefold = [p for p in pins if p.number.upper() == req_upper or p.name.upper() == req_upper]
    if by_casefold:
        return by_casefold[0]

    examples = ", ".join(f"{p.number}/{p.name}" for p in pins[:40])

    raise KeyError(
        f"Could not find pin {req!r} on {inst.ref} ({inst.lib_id}). "
        f"Available examples: {examples}"
    )


def rotate_point(x: float, y: float, degrees: float) -> tuple[float, float]:
    rad = math.radians(degrees)
    c = math.cos(rad)
    s = math.sin(rad)

    return x * c - y * s, x * s + y * c


def resolve_pin(root: List[SExpr], ref: str, pin: str) -> ResolvedPin:
    instances = find_symbol_instances(root)

    if ref not in instances:
        known = ", ".join(sorted(instances)[:60])
        raise KeyError(f"Unknown reference {ref!r}. Known refs include: {known}")

    inst = instances[ref]
    pin_index = build_pin_index(root)

    if inst.lib_id not in pin_index:
        raise KeyError(f"No embedded library symbol found for {ref} with lib_id {inst.lib_id!r}")

    lib_pin = find_pin_for_instance(inst, pin_index[inst.lib_id], pin)
    dx, dy = rotate_point(lib_pin.x, lib_pin.y, inst.angle)

    return ResolvedPin(
        ref=ref,
        requested_pin=str(pin),
        pin_number=lib_pin.number,
        pin_name=lib_pin.name,
        x=inst.x + dx,
        y=inst.y + dy,
        angle=(lib_pin.angle + inst.angle) % 360,
    )


def make_xy(x: float, y: float) -> List[SExpr]:
    return [atom("xy"), atom(fmt_num(x)), atom(fmt_num(y))]


def make_wire(x1: float, y1: float, x2: float, y2: float) -> List[SExpr]:
    return [
        atom("wire"),
        [atom("pts"), make_xy(x1, y1), make_xy(x2, y2)],
        [atom("stroke"), [atom("width"), atom("0")], [atom("type"), atom("default")]],
        [atom("uuid"), new_uuid_atom()],
    ]


def make_label(net: str, x: float, y: float, rotation: float = 0.0) -> List[SExpr]:
    return [
        atom("label"),
        atom(net, quoted=True),
        [atom("at"), atom(fmt_num(x)), atom(fmt_num(y)), atom(fmt_num(rotation))],
        [atom("effects"), [atom("font"), [atom("size"), atom("1.27"), atom("1.27")]]],
        [atom("uuid"), new_uuid_atom()],
    ]


def make_text_note(note: str, x: float, y: float) -> List[SExpr]:
    return [
        atom("text"),
        atom(note, quoted=True),
        [atom("at"), atom(fmt_num(x)), atom(fmt_num(y)), atom("0")],
        [atom("effects"), [atom("font"), [atom("size"), atom("1.0"), atom("1.0")]]],
        [atom("uuid"), new_uuid_atom()],
    ]