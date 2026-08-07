#!/usr/bin/env bash
# Render the frames that actually reveal morph bugs.
#
#   ./probe-midpoint.sh HuaBloom 136 340
#     (composition id, first frame of the morph, last frame of the morph)
#
# Give the END frame of the WHOLE group, not one piece's span. With staggering
# and the shape/travel lead, the group finishes well after any single piece
# does: end ≈ start + (count-1)*stagger + span + lead. Passing one piece's span
# samples too early and you will conclude it works when you have not yet
# looked at the moment that breaks.
#
# Why the midpoint: the endpoints of a morph are just the two source shapes, so
# they always look correct no matter how broken the correspondence is. Every
# real defect — pinching, folding, inside-out flips — is maximally visible
# around t = 0.5. Rendering only the ends is how a broken morph ships.
#
# Then LOOK at the images. You are checking one thing: does any outline have a
# concave dent or a self-crossing edge?
set -euo pipefail

COMP="${1:-}"
START="${2:-}"
END="${3:-}"
ENTRY="${ENTRY:-src/index.ts}"
OUTDIR="${OUTDIR:-out/probe}"

if [ -z "$COMP" ] || [ -z "$START" ] || [ -z "$END" ]; then
  echo "usage: $0 <CompositionId> <morphStartFrame> <morphEndFrame>" >&2
  exit 1
fi
SPAN=$(( END - START ))
if [ "$SPAN" -le 0 ]; then echo "end frame must be after start frame" >&2; exit 1; fi

mkdir -p "$OUTDIR"
# 0.35 / 0.5 / 0.65 — the band where correspondence errors are widest
for FRAC in 35 50 65; do
  F=$(( START + SPAN * FRAC / 100 ))
  OUT="$OUTDIR/t${FRAC}-f${F}.png"
  npx remotion still "$ENTRY" "$COMP" "$OUT" --frame="$F" --public-dir=public >/dev/null 2>&1 \
    && printf "t=0.%-3s frame %-6s %8s bytes  %s\n" "$FRAC" "$F" "$(stat -f%z "$OUT")" "$OUT" \
    || echo "t=0.$FRAC frame $F  RENDER FAILED"
done

cat <<'NOTE'

Now open them. Looking for:
  · a concave dent that is not in either end shape   -> correspondence is wrong
  · an edge crossing another edge                    -> winding or start index
  · the shape briefly inside-out                     -> winding
  · correct but lifeless                             -> tShape/tMove not offset

references/troubleshooting.md maps each symptom to its fix.
NOTE
