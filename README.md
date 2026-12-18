# Brewed to Perfection: A Sleepy Owl Barista's First Latte Art

[![make.fun · u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db](https://make.fun/badge/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db.svg)](https://make.fun/bounty/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db)
[![rank](https://make.fun/badge/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db/Joppy26/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db/rank.svg)](https://make.fun/bounty/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db)
[![reward](https://make.fun/badge/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db/Joppy26/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db/reward.svg)](https://make.fun/bounty/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db)

A tiny, sleepy owl barista in a cozy morning cafe: one eye wide, the other
half-shut under a heavy lid, feathers ruffled, Zzz drifting up. Wearing a
teal apron, it carefully pours steamed milk from a steel pitcher into a big
ceramic mug, revealing a hilariously crooked latte-art heart: tilted, with
one lobe much bigger than the other.

## How it is made

Pure Python standard library, no image libraries. `main.py` draws the scene
programmatically with raster primitives (ellipses, polygons, capsules, arcs,
a parametric lopsided heart) on a 2048x2048 supersampled canvas, box
downsamples to exactly 1024x1024, and hand-writes the PNG via `zlib` and
`struct`. Output is deterministic: byte-identical on every run.

## Run

```sh
python3 main.py
```

Writes `entry.png` to `$MAKEFUN_OUTPUT_DIR/entry.png` if that variable is
set, else `/output/entry.png` if `/output` exists, else `./entry.png`
next to the script. The result is a 1024x1024 PNG under 1 MiB.
