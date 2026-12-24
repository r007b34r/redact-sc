# redact-sc

A zero-JavaScript Chinese PII-masking font. Put it on a textarea and patterns
compile into the font's own `GSUB` table: the shaper swaps detected digits or
CJK characters for solid bars, on your machine, with no script and no server.

**It is visual cover only.** Copy, search, screen readers and PDF export still
get the original text. Do not call it redaction.

## Status

- [x] W1 spike: CN mobile number (`1[3-9]\d{9}`) detected and painted by
      HarfBuzz shaping alone — `src/spike/`, `tests/spike_shape.py`
- [x] probes: input context max 64, backtrack/lookahead >512; single-lookup
      cascading works both ways; CoreText supports the full pipeline
      (docs/W1-PROBES.md); DirectWrite untested
- [ ] `glyphc` compiler (regex/trie/state-machine -> GSUB) + simulator +
      differential fuzzing
- [ ] P0 formats, then trie lexicons (cues, surnames, places)
- [ ] web demo, browser extension, local true-redaction worker

Design (v2): `docs/PLAN.md`. Limits: `docs/LIMITS.md`. Spike notes: `docs/W1-SPIKE.md`.

## Quick start (spike)

```bash
python3 -m venv .venv && .venv/bin/pip install fonttools uharfbuzz
# fetch NotoSansSC-Regular.ttf into assets/ (see assets/README.md)
.venv/bin/python src/spike/build_phone_font.py
.venv/bin/python tests/spike_shape.py
```
