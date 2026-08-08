#!/usr/bin/env bash
# Fetch per-stroke closed outlines for a Chinese character.
#
#   ./fetch-glyph.sh 花 src/glyph.json
#
# Output is hanzi-writer-data's format: {strokes: [SVG path d, ...], medians: [...]}
# on a 1024×1024 grid with **y pointing up**. Convert to screen space with
# y' = 1024 - y (or pass transformSource to buildMorphPlan).
#
# Stroke count matters: 6–9 strokes is the sweet spot for one-stroke-per-target.
# The script prints the count so you can sanity-check the design before building.
set -euo pipefail

CHAR="${1:-}"
OUT="${2:-glyph.json}"
VER="${HANZI_DATA_VERSION:-2.0.1}"

if [ -z "$CHAR" ]; then
  echo "usage: $0 <汉字> [output.json]" >&2
  exit 1
fi

ENC=$(python3 -c "import urllib.parse,sys; print(urllib.parse.quote(sys.argv[1]))" "$CHAR")
URL="https://cdn.jsdelivr.net/npm/hanzi-writer-data@${VER}/${ENC}.json"

mkdir -p "$(dirname "$OUT")"
if ! curl -fsSL "$URL" -o "$OUT"; then
  echo "failed to fetch '$CHAR' from $URL" >&2
  echo "(check the character exists in the dataset, or bump HANZI_DATA_VERSION)" >&2
  exit 1
fi

python3 - "$OUT" "$CHAR" <<'PY'
import json, sys
path, ch = sys.argv[1], sys.argv[2]
d = json.load(open(path))
n = len(d.get("strokes", []))
print(f"{ch}: {n} strokes -> {path}")
if n < 4:
    print("  ! very few strokes — one-per-target will look sparse", file=sys.stderr)
elif n > 12:
    print("  ! many strokes — consider grouping, or a simpler character", file=sys.stderr)
else:
    print("  stroke count is in the workable range")
PY
