# Limits

- Not redaction. The DOM text is untouched; copy, search, accessibility tree,
  PDF export all keep the original.
- Shaping is per visual line. A token that wraps is split and loses its marker.
- Font fallback: a character missing from the font breaks the marker chain for
  that run, so rare characters inside a matched run can silence detection.
- `font-feature-settings` that resets `calt`/`rlig` disables everything.
- Line-start/line-end edge cases must be covered by the automaton (end of buffer
  handled in the spike; start-of-line run detection handled by marker context).
- Checksum validation (Luhn, ID card) is out of scope for v1.
