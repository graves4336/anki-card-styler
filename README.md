# Card Styler — Anki Add-on

Manually pick and apply card styling (CSS) themes for your note types —
no need to pull new styling online. Choose a style, choose a note type (or
all of them), and apply. Undo is built in.

## Features

- **Your styles only**: the add-on ships with no themes — the list contains
  the `.css` styles from your collection's styles folder. Add your own with
  *Add custom style…* and pick any `.css` file.
- **Note-type multi-select**: **All note types** is checked by default;
  uncheck it and tick individual checkboxes to pick note types one-by-one.
- **Counted applied badges**: a style already in use gets a green
  **applied** badge. When it covers only some of the targeted note types
  the badge shows the count — e.g. **applied 6/8** means it's on 6 of your
  8 note types. **Click a badge** to see exactly which note types it's
  applied to. Your auto-captured original stylings are sorted to the
  **top** of the list with an amber **original** badge.
- **Image Occlusion is excluded**: image-occlusion note types are skipped
  everywhere — they never appear in the note-type picker and are never
  restyled, even with **All note types** checked.
- **Rendered card preview**: the preview pane shows a sample card styled
  with the selected theme (not just raw CSS). It **defaults to your Anki
  night-mode setting** — dark when Anki is in night mode. The toggle button
  shows the mode currently previewed (**Light mode** / **Night mode**) —
  click it to switch. Use **View CSS** to see the raw stylesheet text instead.
- **Cohesive modern look**: the whole dialog shares one styling — rounded
  panels for the style list and preview, matching buttons and dropdowns,
  and a blue-accent **Apply** button.
- **Apply to one or all note types**, in two modes:
  - *Replace existing styling* — the note type's styling becomes exactly
    the chosen style.
  - *Append to existing styling* — the chosen style is added after your
    current styling.
- **Live preview** of the selected style's CSS, plus a **selected-style
  indicator** showing exactly which style is picked.
- **Your original styling is backed up automatically**: the first time the
  dialog opens, the styling your note types currently use is saved as
  custom styles named *"<note type> styling"* — even if you styled them
  outside this add-on. Note types sharing the same styling produce **one**
  style, not one per note type. These backups are **never overwritten**
  and are listed at the top of the style list with an **original** badge,
  so you can always return to your original styling no matter what you
  apply afterwards.
- **Undo last apply** — the previous styling of each note type is backed
  up automatically and can be restored.

## Installation

1. Open `anki_card_styler.ankiaddon` (in this folder).
2. In Anki, go to **Tools → Add-ons** and click **Install from file…**.
3. Pick the `.ankiaddon` file and restart Anki.

## Usage

1. In Anki, go to **Tools → Card Styler…**.
2. Pick note types: **All note types** is checked by default — uncheck it
   and tick individual checkboxes to select them one-by-one.
3. Pick a style from the list — the preview pane shows a sample card with
   that style applied, defaulting to light or dark based on your Anki
   night-mode setting. The toggle button shows the mode currently previewed
   (**Light mode** / **Night mode**) — click it to switch; **View CSS**
   shows the raw stylesheet text instead.
4. Choose **Replace** or **Append**, then click **Apply styling**.
5. Changed your mind? **Undo last apply** restores the previous styling.

## Where your files live

- Custom styles and styling backups are stored **next to your collection
  file** (in your Anki profile folder), under `card_styler_styles\` —
  *not* inside the add-on folder, so they survive add-on upgrades.
- Click **Open styles folder** in the dialog to browse that folder
  directly and drop in `.css` files yourself.


