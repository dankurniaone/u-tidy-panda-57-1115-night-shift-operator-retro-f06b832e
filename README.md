# Night Shift Operator: Retro-Futuristic Mission Patch

[![make.fun](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)
[![rank](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/dankurniaone/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/rank.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)
[![reward](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/dankurniaone/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/reward.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)

Entry for the make.fun bounty: https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e

The patch is a shield with a stitched edge. Inside it, a tall arched door glows amber over a row of dark server blocks, and one oversized key stands in front of the door. The bow of the key holds a crescent moon, and the operator's face sits in the moon's shadow: two amber eyes and a speaker grille. Red and cream ribbons carry the words NIGHT SHIFT and OPERATOR in dot-matrix letters, the kind a night console would print. A small pill between them reads EST 03:00.

The program draws everything itself, shape by shape. No image files, no fonts, no network. It renders at 2048 by 2048 and averages down to 1024 by 1024, so the edges stay smooth. The letters come from a small dot-matrix table in the code, which keeps the spelling exact.

Run it with:

```sh
python3 main.py
```

It writes a 1024 by 1024 PNG to `/output/entry.png`, about 130 KB, well under the 1 MiB cap.
