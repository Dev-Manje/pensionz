# Pension+ logo

Decided 2026-11-27. The **seedling P**: an indigo P whose stem grows two see-through leaves (growth), starting the
word "Pension" (Outfit Bold, converted to outlines), closed by a small **raised gold plus** (value). The P on its own is
the symbol, app icon and favicon. Pension+ is a product of **Start** (Start's own logo: `docs/start_logo/`).

## Files

| Use | File |
|---|---|
| Logo on light backgrounds | `svg/pensionplus-logo.svg`, `png/pensionplus-logo.png` |
| Logo on dark backgrounds | `svg/pensionplus-logo-on-dark.svg`, `png/pensionplus-logo-on-dark.png` |
| One colour (print, stamps, embroidery) | `pensionplus-logo-indigo`, `-white`, `-black` (`.svg` / `.png`) |
| Symbol (the P alone) | `pensionplus-symbol.svg` / `-on-dark` / `-indigo` / `-white` / `-black` |
| App icon | `svg/pensionplus-app-icon.svg`, `png/pensionplus-app-icon-512/192/180.png` |
| Favicon | `svg/favicon.svg`, `png/favicon.ico`, `png/favicon-32.png`, `png/favicon-16.png` |

Prefer the SVGs; the PNGs are for places that can't take SVG (email signatures, Word, slides).

## Colours

| Name | Hex | Used for |
|---|---|---|
| Indigo | `#262a6e` | The P and the word |
| Leaf green → teal | `#3aa57a` → `#2bb3c0` | The leaves (on dark: `#8fdcaa` → `#5cd0dc`) |
| Gold | `#d39a0c` | The plus (on dark: `#f2c94c`) |

## Rules

- Keep clear space around the logo of at least the height of the plus.
- Below about 120 px wide use the symbol, not the full logo; the favicon drops the second leaf on purpose.
- Don't recolour the plus green (it starts to look like a pharmacy cross), stretch the logo, or set the word in
  another font.
- Present as "Pension+ by Start".

## Rebuilding

`build_logo.py` makes every SVG from the Outfit font (free, Open Font Licence:
<https://github.com/google/fonts/tree/main/ofl/outfit>):

```bash
pip install fonttools
python build_logo.py path/to/Outfit[wght].ttf svg
```

PNGs were rendered from the SVGs with headless Chrome (`--screenshot --default-background-color=00000000`) and resized
with Pillow. The design canvas: https://claude.ai/artifact/K5f96CsCN1KnC2Pu9wBrTo (private to its owner).
