"""Emit per-length contextual lookups for one pattern family."""

from __future__ import annotations

from .rules_p0 import VALUE_ONLY

CAT_OF = {
    "field_address": "02", "field_name": "03", "phone": "04", "landline": "04",
    "credit_code": "05", "passport": "05", "passport_hm": "05", "license_plate": "05",
    "date_dash": "06", "date_slash": "06", "date_cn": "06",
    "card_bin_62": "07", "card_bin_4": "07", "card_bin_5": "07", "card_bin_3": "07",
    "ipv4": "08",
}


def emit_pattern(
    body: list[str],
    lookup_names: list[str],
    name: str,
    variants: list[list[str]],
    alnum_cls: str,
) -> None:
    by_len: dict[int, list[list[str]]] = {}
    for tokens in variants:
        by_len.setdefault(len(tokens), []).append(tokens)
    cat = CAT_OF.get(name, "05")
    for k, length in enumerate(sorted(by_len, reverse=True)):
        lname = f"pat_{name}_{k}"
        lookup_names.append(lname)
        body.append(f"lookup {lname} {{")
        for tokens in by_len[length]:
            if name in VALUE_ONLY:
                parts = [f"{t}' lookup tag{cat}" if t.startswith("@") else f"{t}'" for t in tokens]
            else:
                parts = [f"{t}' lookup tag{cat}" for t in tokens]
            marked = " ".join(parts)
            bare = " ".join(f"{t}'" for t in tokens)
            body.append(f"  ignore sub {alnum_cls} {bare};")
            body.append(f"  ignore sub {bare} {alnum_cls};")
            body.append(f"  sub {marked};")
        body.append(f"}} {lname};")
        body.append("")
