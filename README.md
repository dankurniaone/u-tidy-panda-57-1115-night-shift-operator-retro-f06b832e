# Night Shift Operator: Retro-Futuristic Mission Patch

[![make.fun](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)
[![rank](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/dankurniaone/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/rank.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)
[![reward](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/dankurniaone/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/reward.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)

Entry for the make.fun bounty: https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e

Round patch with a stitched red ring, Apollo style. The ship is a server rack with a red nose cone and fins, status lights down its hull, and the operator awake in the porthole: two amber eyes over a speaker grille. It rides a dotted orbit ring past a crescent moon and a small satellite. The exhaust trails off as a curve of log dashes and ends in a shell prompt, `>_`. Dot-matrix letters curve around the rim, NIGHT SHIFT on top and OPERATOR below, with a small console readout between them that says EST 03:00.

The program draws everything itself, shape by shape. No image files, no fonts, no network, and no third-party libraries either: the file carries its own small rasterizer and PNG encoder, so a plain Python 3 runs it as is. It renders at 2048 by 2048 and averages down to 1024 by 1024, so the edges stay smooth. The letters come from a dot-matrix table in the code, which keeps the spelling exact.

Run it with:

```sh
python3 main.py
```

It writes a 1024 by 1024 PNG to `$MAKEFUN_OUTPUT_DIR/entry.png` (or `/output/entry.png` when that variable is unset), about 47 KB, well under the 1 MiB cap.
