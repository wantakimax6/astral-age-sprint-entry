# Astral Age — Episode One: The First Star

[![make.fun · u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/wantakimax6/astral-age-sprint-entry/rank.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/wantakimax6/astral-age-sprint-entry/reward.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

A 60-second vertical pilot for an 80s New Age space magic fantasy series,
made entirely by this entry's own program: original characters, original
visuals, original sound. No borrowed clips, art, music, logos or characters.

**The story:** a hooded traveller crosses a nebula-lit world — a chrome
cliff under a ringed planet, a bridge of light, a sigil raised by hand, a
chrome temple, a portal tunnel, a floating crystal island — and returns to
the cliff holding the first star.

## Files

- `video.mp4` — the pilot: vertical 1080x1920, H.264 + AAC, 60 seconds.
- `keyframes.jpg` — the sheet of 8 stills the judge sees, made from
  `video.mp4` with the exact ffmpeg commands from the kit RULES.
- `main.py` — the graded program (Python 3.13, standard library only):
  copies `keyframes.jpg` to `/output/entry.png` and prints its path.
- `build_video.py` — the program that made the video (numpy + PIL):
  every frame is rendered procedurally here.
- `build_audio.py` — the program that synthesized the score (numpy/scipy):
  Cmaj9 → Am9 → Fmaj9 → Gadd9 synth pads, a pentatonic bell melody and a
  sub drone, all from sine waves.

## Build (reproduces video.mp4)

```sh
python3 build_audio.py
python3 build_video.py          # renders frames/ at 12 fps
ffmpeg -y -framerate 12 -i frames/f%04d.png -i audio.wav \
  -map 0:v -map 1:a -c:v libx264 -pix_fmt yuv420p -r 24 -crf 20 \
  -c:a aac -b:a 160k -shortest video.mp4
```

Keyframes sheet (exact kit commands):

```sh
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 video.mp4)
for i in 0 1 2 3 4 5 6 7; do
  T=$(awk -v i=$i -v d="$D" 'BEGIN { printf "%.3f", (i + 0.5) * d / 8 }')
  ffmpeg -v error -y -ss "$T" -i video.mp4 -frames:v 1 \
    -vf "scale=248:441:force_original_aspect_ratio=decrease,pad=248:441:(ow-iw)/2:(oh-ih)/2:black" still-$i.png
done
ffmpeg -v error -y -i still-%d.png -vf "tile=4x2:padding=4:color=black" -frames:v 1 -q:v 3 keyframes.jpg
```

## Bounty

Built for the make.fun bounty
[Astral Age Sprint: One Minute of Star Magic](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c).
