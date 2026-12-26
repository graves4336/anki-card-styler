# Card Styler

Restyle your Anki cards: pick a `.css` style, preview it on your own cards, and apply it to any of your note types.

![Card Styler, with styles on the left and a card preview on the right](images/gallery.png)

> **⚠️ Warning:** Applying a style changes the note type on all your synced devices, and **Replace** removes its current styling. Use **Undo last apply** to go back, or **Add after** to keep the current styling. Your notes and scheduling are never changed.

## How to use it

1. In Anki, open **Tools → Card Styler…**

   ![Card Styler in Anki's Tools menu](images/open.png)
2. Click **+ Add style** to add one or more `.css` files. You can download some from [anki-prettify-2.0](https://github.com/graves4336/anki-prettify-2.0), in its [`src/styles/css`](https://github.com/graves4336/anki-prettify-2.0/tree/main/src/styles/css) folder. Your current stylings are already saved as **Original**.
3. Pick a style and check the preview. **Shuffle** shows more of your cards.
4. Choose the note types at the bottom, then click **Apply**.

To restyle one note type at a time, switch to **Note types** at the top left:

![Note types and styles side by side](images/note-types.png)

## Good to know

- **"May not fit" warning:** the style was made for a different card layout. **Keep their layout** protects the note types that would lose theirs.
- **Manage styles:** click **☆** to favourite a style, or **⋯** to rename, duplicate or delete it.
- **Undo** covers your last 20 applies.
- **Fonts:** if a style needs its own font files, add them to Anki's media folder.
- **Image Occlusion** note types are never changed.

## Requirements

Desktop Anki. Tested on Windows with Anki 26.11.

## Feedback

[Email me](mailto:graves4336@fastmail.com) or [post an issue](https://github.com/graves4336/anki-card-styler/issues).
