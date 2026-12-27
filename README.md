# dnd-paper-dice

Printable A4 templates for a full set of D&D dice: d4, d6, d8, d10, d12, d20 and d100. Print, cut, fold and glue.

> **Did you pay for this?** These templates are free. Whoever sold them to you did so without permission and against the [license](LICENSE). Ask for your money back and report the listing.

## Templates

| File | Pages | What it is |
|---|---|---|
| [One page, numbered](pdf/dnd-paper-dice-one-page.pdf) | 1 | Whole set, about 20 mm per die (close to real dice) |
| [One page, blank](pdf/dnd-paper-dice-one-page-blank.pdf) | 1 | Same, no numbers; the d10 appears twice, once for the d100 |
| [Large, numbered](pdf/dnd-paper-dice-A4.pdf) | 7 | One die per page, about 45 mm per die, easier to fold |
| [Large, blank](pdf/dnd-paper-dice-A4-blank.pdf) | 6 | Same, no numbers; print the d10 page twice for a d100 |

## Preview

Click a picture to open its PDF.

<a href="pdf/dnd-paper-dice-one-page.pdf"><img src="previews/one-page.png" alt="One-page set with numbers" width="48%"></a>
<a href="pdf/dnd-paper-dice-one-page-blank.pdf"><img src="previews/one-page-blank.png" alt="One-page set without numbers" width="48%"></a>

<details>
<summary>Show the large templates (one die per page)</summary>

<a href="pdf/dnd-paper-dice-A4.pdf">
<img src="previews/large-d4.png" alt="Large d4 template" width="32%">
<img src="previews/large-d6.png" alt="Large d6 template" width="32%">
<img src="previews/large-d8.png" alt="Large d8 template" width="32%">
<img src="previews/large-d10.png" alt="Large d10 template" width="32%">
<img src="previews/large-d12.png" alt="Large d12 template" width="32%">
<img src="previews/large-d20.png" alt="Large d20 template" width="32%">
<img src="previews/large-d100.png" alt="Large d100 template" width="32%">
</a>

</details>

## How to build

1. Print at **100% / "Actual size"**. The ruler near the bottom of the page must measure 50 mm.
2. Use 120–160 g/m² paper for the one-page set, 160–200 g/m² for the large dice.
3. Score the dashed lines, then cut along the solid lines, keeping the grey tabs.
4. Fold every dashed line away from you, so the print stays outside.
5. Glue each tab behind the edge with the same letter. Close the last face at the end.

The d100 is a percentile die: roll it with the d10. 00 and 0 together mean 100.

## Generate the PDFs

Needs Python 3.10 or newer. The PDFs are written to `pdf/`.

```bash
pip install -r requirements.txt
python make_dice.py            # large templates
python make_dice.py --blank
python make_sheet.py           # one-page set
python make_sheet.py --blank
```

- To change the size of the one-page dice, edit `SCALE` in `make_sheet.py` (0.45 = 45% of the large templates).
- Number sizes and the size of the large dice are at the top of `paper_dice/dice.py`.
- Colours and fonts are at the top of `paper_dice/drawing.py`.
- For a different number layout, change `RANDOM_SEED` in `paper_dice/dice.py`.

## How the code is organised

| File | What it does |
|---|---|
| `make_dice.py`, `make_sheet.py` | The two scripts to run: page layout and text |
| `paper_dice/geometry.py` | 3D solids: corners, faces, and which faces touch |
| `paper_dice/dice.py` | Defines each die: shape, net layout and numbers |
| `paper_dice/numbering.py` | Spreads high and low numbers evenly |
| `paper_dice/nets.py` | Unfolds a solid and adds the glue tabs |
| `paper_dice/drawing.py` | Draws nets, numbers and the 3D preview |

Each net is calculated by unfolding the 3D shape, and the scripts stop with an error if faces or tabs overlap.

## License

© 2026 Marco Secci. Everything in this repository is licensed under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/); see [LICENSE](LICENSE) for the full text.

- **You may** download, print, share and change these files for free.
- Credit to creator, with link to the license, is **appreciated**. If you choose to credit me, please say if you changed anything.
- **You may not** use them commercially. That includes selling the files, putting them behind a paywall, or selling printed copies.

## Why

I made these (tbh, Claude did) so I didn't have to buy a similar digital sheet online, and I think it's good that they are publicly available for free to anyone who needs them.
