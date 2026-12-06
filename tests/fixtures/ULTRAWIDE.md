# Ultrawide evidence fixtures

`ultrawide_session.jsonl` is a field-trimmed copy of a real Reeve v0.3.3
recording at 5120x1440, calibrated scale 1.99. All 5803 reading records retain
`t`, `wall`, and `values` exactly. Diagnostic state/confidence/timings and build
and alert events were removed; no personal paths, accounts or credentials are
included. The full log is replayed separately during verification.

`ultrawide_top_01342.jpg` is the unmodified saved top-center audit capture
(299x263 pixels), obtained read-only. It shows Age IV and unit health bars,
**not a visible clock**. Do not label it as a positive 22:22 OCR example: the
logged `2222` is not supported by these pixels. The fixture exercises rejecting
an unreadable crop and the elapsed-time fallback, not a successful clock read.
The existing reader tests cover positive game-clock glyph recognition.

The replay checks six independent reports against the player's approximate
5/10/15/20-minute counts. One larger discrepancy remains: at G1 10 minutes,
per-field confirmation retains idle=0 when the raw reading is idle=14; the
confirmed checkpoint is 12 instead of the player's approximate 22. That
existing debounce policy was not changed or hidden with invented counts.
