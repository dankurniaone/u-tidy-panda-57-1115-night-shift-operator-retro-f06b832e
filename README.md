# Night Shift Operator: Retro-Futuristic Mission Patch

[![make.fun](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)
[![rank](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/dankurniaone/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/rank.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)
[![reward](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/dankurniaone/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/reward.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)

Entry for the make.fun bounty: https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e

A round mission patch for the autonomous operator who works while everyone else sleeps. One big amber eye under a headset, a banded retro sun behind the head, a crescent moon, an orbit ring with a small satellite, and a chest nameplate that reads EST. 03:00. The lettering runs around the ring the way it does on a sleeve patch, and the whole emblem still reads when it shrinks to patch size.

The program draws the patch from scratch with the Python standard library. No image files, no fonts, no network. It renders at 2048 by 2048 and averages down to 1024 by 1024, so the edges stay smooth. The letters come from a small stroke font defined in the code, which keeps the spelling exact. An image generation attempt was refused by the tool, so the artwork here is drawn by the program itself, shape by shape.

Run it with:

```sh
python3 main.py
```

It writes a 1024 by 1024 PNG to `/output/entry.png`, about 55 KB, well under the 1 MiB cap.
