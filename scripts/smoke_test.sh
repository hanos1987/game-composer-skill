#!/usr/bin/env bash
# Smoke test: writes the example cue's MIDI, renders it, measures it, cuts its loop and checks the files.
#
# What it does: runs examples/dawn-road/score.py, then tools/render.py into a temporary folder, tools/analyze.py,
# and tools/loopxfade.py --mid ... --strict (the seam check must pass). Then it checks with ffprobe that the WAV,
# MP3 and loop WAV are valid audio longer than 30 s, and with ffmpeg's volumedetect that they are not silent.
# Prints "SMOKE OK" at the end; stops at the first failure.
# The temporary folder is made inside $MUSIC_TOOLKIT_WORK (default: $TMPDIR, else /tmp) and deleted at the end,
# unless KEEP=1. Uses $PYTHON when set, else the toolkit's .venv when it exists, else python3.
#
# How to run (from any folder): bash scripts/smoke_test.sh        KEEP=1 bash scripts/smoke_test.sh

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CUE=dawn-road
EXAMPLE="$ROOT/examples/$CUE"
MIN_SECONDS=30
SILENT_DB=-60     # a file whose loudest sample is below this counts as silent

if [ -n "${PYTHON:-}" ]; then
    PY="$PYTHON"
elif [ -x "$ROOT/.venv/bin/python" ]; then
    PY="$ROOT/.venv/bin/python"
else
    PY=python3
fi

for tool in "$PY" fluidsynth ffmpeg ffprobe; do
    command -v "$tool" >/dev/null 2>&1 || { echo "smoke test: $tool not found (run install.sh)" >&2; exit 1; }
done

BASE="${MUSIC_TOOLKIT_WORK:-${TMPDIR:-/tmp}}"
mkdir -p "$BASE"
WORK="$(mktemp -d "$BASE/music-toolkit-smoke.XXXXXX")"
cleanup() {
    if [ "${KEEP:-0}" = "1" ]; then
        echo "kept $WORK (KEEP=1)"
    else
        rm -rf "${WORK:?}"
    fi
}
trap cleanup EXIT

step() { printf '\n== %s\n' "$*"; }

echo "toolkit: $ROOT"
echo "python:  $(command -v "$PY")"
echo "work:    $WORK"

step "score: $EXAMPLE/score.py"
"$PY" "$EXAMPLE/score.py"
MID="$EXAMPLE/$CUE.mid"
[ -s "$MID" ] || { echo "smoke test: $MID was not written" >&2; exit 1; }

step "render: tools/render.py"
"$PY" "$ROOT/tools/render.py" "$MID" --out "$WORK/$CUE"

step "analyze: tools/analyze.py"
"$PY" "$ROOT/tools/analyze.py" "$WORK/$CUE.wav" "$MID" --json "$WORK/${CUE}_analysis.json"

step "loop: tools/loopxfade.py --strict"
"$PY" "$ROOT/tools/loopxfade.py" "$WORK/$CUE.wav" --mid "$MID" --out "$WORK/$CUE-loop.wav" \
    --seam-check "$WORK/$CUE-seam.wav" --strict

step "check the files with ffprobe and ffmpeg"
check_audio() {
    local file="$1" min="$2" dur codec peak
    [ -s "$file" ] || { echo "smoke test: $file is missing or empty" >&2; exit 1; }
    codec="$(ffprobe -v error -select_streams a:0 -show_entries stream=codec_name -of default=nw=1:nk=1 "$file")"
    dur="$(ffprobe -v error -show_entries format=duration -of default=nw=1:nk=1 "$file")"
    [ -n "$codec" ] && [ -n "$dur" ] || { echo "smoke test: ffprobe cannot read $file" >&2; exit 1; }
    awk -v d="$dur" -v m="$min" 'BEGIN { exit !(d + 0 > m + 0) }' \
        || { echo "smoke test: $file lasts $dur s, expected more than $min s" >&2; exit 1; }
    peak="$(ffmpeg -hide_banner -nostdin -i "$file" -af volumedetect -f null - 2>&1 \
            | sed -n 's/.*max_volume: \(-\{0,1\}[0-9.]*\) dB.*/\1/p' | tail -n 1)"
    [ -n "$peak" ] || { echo "smoke test: no level measured for $file" >&2; exit 1; }
    awk -v p="$peak" -v s="$SILENT_DB" 'BEGIN { exit !(p + 0 > s + 0) }' \
        || { echo "smoke test: $file is silent (peak $peak dB)" >&2; exit 1; }
    printf '  ok  %-28s %-10s %7.2f s  peak %6s dB\n' "$(basename "$file")" "$codec" "$dur" "$peak"
}
check_audio "$WORK/$CUE.wav" "$MIN_SECONDS"
check_audio "$WORK/$CUE.mp3" "$MIN_SECONDS"
check_audio "$WORK/$CUE-loop.wav" "$MIN_SECONDS"
check_audio "$WORK/$CUE-seam.wav" 19

echo
echo "SMOKE OK"
