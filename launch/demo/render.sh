#!/bin/sh
# Renders launch/demo/demo.html with headless Chrome (one instance at a time, two screenshots of stacked frames),
# crops the frames with ffmpeg and assembles assets/demo.gif; also renders launch/social-preview.png.
# Usage: sh launch/demo/render.sh [workdir]
set -e
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$HERE/../.." && pwd)
WORK=${1:-$(mktemp -d)}; mkdir -p "$WORK/frames" "$WORK/profile"
CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
shot() { # url out w h
  "$CHROME" --headless=new --use-mock-keychain --no-first-run --disable-gpu --hide-scrollbars \
    --user-data-dir="$WORK/profile" --force-device-scale-factor=1 --window-size="$3,$4" \
    --virtual-time-budget=1000 --screenshot="$2" "$1" >/dev/null 2>&1
}
N=29                                   # steps in demo.html
shot "file://$HERE/demo.html?all=0-14" "$WORK/sheet0.png" 960 $((15*720))
shot "file://$HERE/demo.html?all=15-28" "$WORK/sheet1.png" 960 $((14*720))
shot "file://$ROOT/launch/social/social.html" "$ROOT/launch/social-preview.png" 1280 640
# durations in seconds, one per step
DUR="0.12 0.12 0.12 0.12 0.12 0.12 0.12 0.5 0.4 0.7 0.7 0.7 0.9 3.2 1.8 1.4 1.2 2.8 0.12 0.12 0.12 0.12 0.12 0.12 0.6 0.7 0.7 0.7 4.5"
i=0; : > "$WORK/list.txt"
for d in $DUR; do
  if [ $i -lt 15 ]; then sheet=sheet0; y=$((i*720)); else sheet=sheet1; y=$(((i-15)*720)); fi
  f=$(printf "%s/frames/f%02d.png" "$WORK" "$i")
  ffmpeg -y -loglevel error -i "$WORK/$sheet.png" -vf "crop=960:720:0:$y" "$f"
  printf "file '%s'\nduration %s\n" "$f" "$d" >> "$WORK/list.txt"
  i=$((i+1))
done
printf "file '%s'\n" "$f" >> "$WORK/list.txt"   # the concat demuxer needs the last file twice
mkdir -p "$ROOT/assets"
ffmpeg -y -loglevel error -f concat -safe 0 -i "$WORK/list.txt" \
  -vf "fps=25,split[a][b];[a]palettegen=max_colors=64:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle" \
  "$ROOT/assets/demo.gif"
echo "frames: $WORK/frames"; ls -la "$ROOT/assets/demo.gif" "$ROOT/launch/social-preview.png"
