"""Tiny regex front-end: parse class-based patterns and expand them into
concrete class sequences that OpenType contextual rules can express.

Supported: literal chars (incl. \\uXXXX), [ranges], \\d \\s, groups (?:...),
alternation |, quantifiers {n} {n,m} ?  -- all bounded.
Unbounded + * and lookarounds are rejected with CompileError.
"""

from __future__ import annotations

from dataclasses import dataclass

MAX_VARIANTS = 400


class CompileError(Exception):
    pass


DIGITS = frozenset("0123456789")
SPACES = frozenset(" \t\u3000")
LETTERS_U = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
LETTERS_L = frozenset("abcdefghijklmnopqrstuvwxyz")

MACROS = {
    "d": DIGITS,
    "s": SPACES,
    "w": LETTERS_U | LETTERS_L | DIGITS | frozenset("_"),
}


def _char_item(src: str, i: int) -> tuple[set[str] | None, str | None, int]:
    """One class member: either a single char (range-eligible) or a macro set."""
    if src[i] == "\\":
        c, i = _escape(src, i + 1)
        return (set(c), None, i) if len(c) != 1 else ({c}, c, i)
    return {src[i]}, src[i], i + 1


def _cls(src: str, i: int) -> tuple[frozenset[str], int]:
    assert src[i] == "["
    i += 1
    if i < len(src) and src[i] == "^":
        raise CompileError("negated classes are not supported; use boundary")
    chars: set[str] = set()
    while i < len(src) and src[i] != "]":
        members, single, i = _char_item(src, i)
        assert members is not None
        if single is not None and i + 1 < len(src) and src[i] == "-" and src[i + 1] != "]":
            hi_members, hi_single, j = _char_item(src, i + 1)
            assert hi_members is not None
            if hi_single is None:
                raise CompileError("bad range endpoint")
            if ord(hi_single) < ord(single):
                raise CompileError(f"bad range {single}-{hi_single}")
            chars |= {chr(c) for c in range(ord(single), ord(hi_single) + 1)}
            i = j
        else:
            chars |= members
    if i >= len(src):
        raise CompileError("unterminated class")
    return frozenset(chars), i + 1


def _escape(src: str, i: int) -> tuple[str, int]:
    c = src[i]
    if c in MACROS:
        return "".join(sorted(MACROS[c])), i + 1
    if c == "u":
        return chr(int(src[i + 1 : i + 5], 16)), i + 5
    if c in "\\-.[]()+*{}?|":
        return c, i + 1
    raise CompileError(f"unsupported escape \\{c}")


def _parse_atom(src: str, i: int) -> tuple[list[tuple[frozenset[str], ...]], int]:
    if src[i] == "(":
        if src[i : i + 3] != "(?:":
            raise CompileError("only (?:...) groups are supported")
        seqs, i = _parse_alt(src, i + 3)
        if i >= len(src) or src[i] != ")":
            raise CompileError("expected )")
        return seqs, i + 1
    if src[i] == "[":
        c, i = _cls(src, i)
        return [(c,)], i
    if src[i] == "\\":
        c, i = _escape(src, i + 1)
        return [(frozenset(c),)], i
    return [(frozenset(src[i]),)], i + 1


def _parse_quant(
    seqs: list[tuple[frozenset[str], ...]], src: str, i: int
) -> tuple[list[tuple[frozenset[str], ...]], int]:
    if i >= len(src):
        return seqs, i
    if src[i] == "?":
        return seqs + [()], i + 1
    if src[i] in "+*":
        raise CompileError("unbounded quantifier not compilable to direct context")
    if src[i] == "{":
        j = src.index("}", i)
        body = src[i + 1 : j]
        if "," in body:
            lo, hi = body.split(",")
            lo, hi = int(lo), int(hi)
        else:
            lo = hi = int(body)
        out: list[tuple[frozenset[str], ...]] = []
        for n in range(lo, hi + 1):
            for s in seqs:
                out.append(s * n)
        return out, j + 1
    return seqs, i


def _parse_concat(src: str, i: int) -> tuple[list[tuple[frozenset[str], ...]], int]:
    seqs: list[tuple[frozenset[str], ...]] = [()]
    while i < len(src) and src[i] not in "|)":
        atom, i = _parse_atom(src, i)
        atom, i = _parse_quant(atom, src, i)
        seqs = [a + b for a in seqs for b in atom]
        if len(seqs) > MAX_VARIANTS:
            raise CompileError(f"expansion over {MAX_VARIANTS} variants")
    return seqs, i


def _parse_alt(src: str, i: int) -> tuple[list[tuple[frozenset[str], ...]], int]:
    out, i = _parse_concat(src, i)
    while i < len(src) and src[i] == "|":
        more, i = _parse_concat(src, i + 1)
        out += more
    return out, i


def expand(regex: str) -> list[tuple[frozenset[str], ...]]:
    seqs, i = _parse_alt(regex, 0)
    if i != len(regex):
        raise CompileError(f"trailing input at {i}: {regex[i:]}")
    return seqs


@dataclass(frozen=True)
class Pattern:
    name: str
    regex: str
    boundary: bool = True
    group: str = "p0"

    def sequences(self) -> list[tuple[frozenset[str], ...]]:
        return expand(self.regex)
