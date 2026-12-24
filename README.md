# redact-sc

A zero-JavaScript Chinese PII-masking font. Put it on a textarea and patterns
compile into the font's own `GSUB` table: the shaper swaps detected digits or
CJK characters for solid bars, on your machine, with no script and no server.

**It is visual cover only.** Copy, search, screen readers and PDF export still
get the original text. Do not call it redaction.

## Status

- [x] W1 spike: CN mobile number (`1[3-9]\d{9}`) detected and painted by
      HarfBuzz shaping alone — see `src/spike/`, `tests/spike_shape.py`
- [ ] marker/automaton compiler
- [ ] fixed-format formats (ID card, bank card, email, IP, URL, dates)
- [ ] cue-word fields (name, address)
- [ ] web demo, releases

## Quick start (spike)

```bash
python3 -m venv .venv && .venv/bin/pip install fonttools uharfbuzz
mkdir -p assets   # fetch NotoSansSC-Regular.ttf there (see assets/README.md)
.venv/bin/python src/spike/build_phone_font.py
.venv/bin/python tests/spike_shape.py
```

Design notes: `docs/PLAN.md`, limits: `docs/LIMITS.md`.
