# What? — Deny Everything

An editorial cartoon for the make.fun contest *Deny Everything: The Golden
Retriever Sofa Cushion Contest*: a golden retriever sits very upright and
proud in the middle of an exploded sofa cushion, fluff on its head and nose,
drifts of stuffing across the rug, a crooked picture frame — and, with a
half-lidded side-eye, denies everything: "WHAT?"

`main.py` is a pure-stdlib deterministic rasteriser (scanline polygon/ellipse
fills at 2x supersampling, box downsample, PNG written via `zlib`/`struct`).
No network, no randomness: two runs produce byte-identical output.

Run: `python3 main.py` — writes `entry.png` (1024x1024) to
`$MAKEFUN_OUTPUT_DIR` or `/output`.
