# W1 spike result

Goal: prove a CN mobile number can be found and painted by OpenType shaping
alone, then check whether the trick survives non-HarfBuzz shapers.

## What works (HarfBuzz 15.2 / uharfbuzz 0.57)

Input `电话13800138000请拨打` → 11 block glyphs, surrounding text untouched.
12 digits, leading non-1, 10 digits stay readable.

Pipeline (all under `calt`):

| lookup | primitive | role |
|---|---|---|
| spawn | MultipleSubst | prefix every glyph with a zero-width class marker (`md`/`md1`/`mo`) |
| count1..11 | ChainContextSubst + IgnoreBaseGlyphs | advance state S1..S11 across a run starting with 1 |
| demote | ChainContextSubst | mid-run digit 1 (spawned md1) becomes plain md |
| poison | ChainContextSubst | S11 followed by another digit becomes DEAD |
| accept | SingleSubst | any surviving S11 becomes mask marker M |
| mark1..11 | ReverseChainSingleSubst | propagate M left across the run |
| paint | ChainContextSubst | M + digit → block glyph |

## Open items before W2

- Start-of-line: first char has no preceding marker, verified working because
  `ignore sub` only suppresses on a preceding digit marker.
- Verify `IgnoreBaseGlyphs` + reverse chaining under CoreText (Safari/TextEdit)
  and DirectWrite (Word) — spike 2.
- Perf: 30 passes per line; benchmark 1000 lines in Chromium.
- Subsetter lost glyph names (post format 3) — fine for shaping, but compiler
  must track glyph ids, not names, after save.


## v2 note

This marker pipeline was a feasibility probe; it proved the primitives work.
The v2 plan (docs/PLAN.md) drops markers and state passes for fixed-length
patterns: one ChainContextSubst rule over character classes + lookuprecord
does the same job. Markers stay only for unbounded/field-value propagation.
