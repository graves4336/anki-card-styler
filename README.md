# Card Styler — Anki Add-on

Pick and apply card styling (CSS) for your note types, see it on your own
cards first, and undo it if you change your mind.

## Features

- **Three views** — switch at the top left; your choice is remembered.
  - *Gallery*: thumbnails in each style's own colors.
  - *List*: a slim list with the largest preview.
  - *Note types*: shows the style each note type uses now, and restyles
    one note type at a time.
- **Preview on your own cards** — a random set from the chosen note types.
  Step through with **‹ ›**, or press **Shuffle** for another set. Switch
  between front and back, light and dark, or the raw CSS. Note types
  without cards show a sample card.
- **Manage styles** — star, rename, duplicate or delete a style with the
  **☆** and **⋯** buttons, or by right-clicking it. Starred styles are
  listed first. Deleted styles go to the recycle bin.
- **See what's in use** — each style shows how many of your note types use
  it; hover over it for their names.
- **Replace or add after** — make a note type's styling exactly the chosen
  style, or add the style after its current styling.
- **Mismatch warning** — a note beside **Apply** says when a style may not
  fit: it would drop rules a note type's cards rely on, or it is written for
  a layout the templates don't have. Click it for details. It's a hint and
  never blocks you.
- **Undo last apply** — reverts the most recent apply on every note type it
  changed, up to 20 applies back. Note types you edited since are left
  alone. Applies also appear in Anki's own **Edit → Undo**.
- **Original styling is kept** — the first time the add-on sees a note type,
  its styling is saved as *"<note type> styling"*, marked **Original**. Note
  types with the same styling share one.
- **Image Occlusion is excluded** — those note types are never restyled.

The add-on ships with no styles of its own: add any `.css` file with
**+ Add style**.

## Installation

1. In Anki, go to **Tools → Add-ons** and click **Install from file…**.
2. Pick `anki_card_styler.ankiaddon` and restart Anki.

## Usage

1. Go to **Tools → Card Styler…** and pick a style.
2. Choose the note types at the bottom (all are ticked at first).
3. Click **Apply**.

## Where your files live

Styles and backups are stored next to your collection, in your Anki profile
folder under `card_styler_styles`, so they survive add-on upgrades. **Open
folder** shows the styles; you can also drop `.css` files in there.
