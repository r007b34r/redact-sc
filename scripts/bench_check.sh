#!/bin/sh
# Run the shaping benchmark and fail when it exceeds the regression threshold.
set -eu
LIMIT_MS=1200
out=$(.venv/bin/python tests/bench_shape.py)
echo "$out"
ms=$(printf '%s' "$out" | awk '{print $(NF-3)}')
if [ -z "$ms" ]; then
  echo "bench: cannot parse timing" >&2
  exit 1
fi
awk -v ms="$ms" -v limit="$LIMIT_MS" 'BEGIN { exit (ms <= limit) ? 0 : 1 }' || {
  echo "bench: ${ms} ms exceeds ${LIMIT_MS} ms threshold" >&2
  exit 1
}
