# Card Styler

Restyle your Anki cards from one window. Pick a style, see it on **your own cards**, and apply it to as many note types as you like. Every change can be undone.

![Card Styler's Styles view, with a card previewed beside it](images/gallery.png)

> ## ⚠️ Before you apply a style
>
> - **It changes the note type, not just this computer.** The new look reaches your phone and other devices the next time you sync.
> - **"Replace" removes the note type's current styling.** If you wrote CSS of your own, that goes too. It can be undone, or you can use **Add after** to keep it.
> - **All note types are ticked at first.** Check the **Apply** button: it says how many will change.
>
> Your notes, fields, card templates and scheduling are never touched.

## Features

- Two ways to work: browse all your styles, or go note type by note type.
- A live preview on your own cards, front and back, in light and dark.
- Apply to one note type, several, or all of them at once.
- A warning when a style may not suit a note type.
- Undo for your last 20 applies.
- Your original styling is saved automatically.
- Favourite, rename, duplicate and delete styles in the window.

## How to use it

### 1. Open Card Styler

In Anki's main window, click **Tools** in the menu bar, then **Card Styler…**

![Anki's Tools menu with Card Styler highlighted](images/open.png)

### 2. Add your styles

The add-on comes with no themes of its own. Click **+ Add style** and pick a `.css` file. Your note types' current stylings are already in the list, marked **Original**.

### 3. Choose a view

Switch at the top left. Your choice is remembered.

| View | Best for |
|---|---|
| **Styles view** | Choosing by eye, from thumbnails in each style's own colors |
| **Note types** | Seeing what each note type uses now, and changing one at a time |

In **Note types**, pick a note type in the first column and a style in the second:

![Note types view, with note types and styles in two columns](images/note-types.png)

### 4. Preview it on your cards

| Control | What it does |
|---|---|
| **Front / Back** | Shows either side of the card |
| **‹ ›** | Moves through a random set of your cards |
| **Shuffle** | Picks a new set |
| **Light / Dark** | Previews Anki's light or night mode |
| **Card / CSS** | Switches between the card and the style's code |

When several note types are selected, a label above the card says which one it belongs to. If the selected note types have no cards, you'll see a sample card.

### 5. Apply it

At the bottom, choose the note types and how to apply the style, then click **Apply**.

| Option | What it does |
|---|---|
| **Replace** | The note type's styling becomes exactly this style |
| **Add after** | The style is added after the current styling, which stays |

Changed your mind? Click **Undo last apply**.

### If a style may not fit

Styles are often written for one particular card layout. If yours may not suit some of the note types, an amber **⚠ May not fit…** note appears beside **Apply**. Click it for details.

If you click **Apply** anyway, you're asked before anything changes:

![Warning that a style may not fit some note types](images/warning.png)

| Button | What it does |
|---|---|
| **Keep their layout** | Uses **Add after** for the note types that would lose layout, and your chosen option for the rest |
| **Apply anyway** | Applies it to all of them as chosen |
| **Cancel** | Changes nothing |

**Keep their layout** only appears when a note type would lose some.

## Managing your styles

Click **☆** to favourite a style, or **⋯** for the rest. Right-clicking a style works too.

![Menu with Add to favourites, Rename, Duplicate and Delete](images/manage.png)

- **Favourites** get a gold star and are always listed first.
- **Deleting** moves the file to the recycle bin. Cards that use the style keep their look.
- **Open folder** shows the `.css` files, if you'd rather edit them yourself.

## Requirements

- Desktop Anki. Built and tested on Windows with Anki 26.11; other versions are untested.
- At least one `.css` style to apply.

## Good to know

- **Light and dark:** the window follows Anki's theme.

  ![Card Styler in light mode](images/gallery-light.png)
- **The warning is a hint.** It compares the names used in the style and the card templates. It can't tell what a template's scripts really do, so check the preview too.
- **Undo covers the whole last apply**, whichever note types are ticked now. Note types you've edited since are left alone. Applies also appear in Anki's own undo history.
- **Applying doesn't force a full sync.**
- **Styles and undo history stay on this computer.** They're kept in your Anki profile folder, under `card_styler_styles`, and survive add-on updates. Only the styling you apply is synced.
- **Fonts aren't included.** If a style uses its own font files, add them to Anki's media folder yourself.
- **Originals are saved once**, when the add-on first sees a note type. Note types with the same styling share one.
- **Image Occlusion** note types are never listed or changed.

## Feedback

Found a problem or have an idea? Use the buttons at the bottom of the window, or:

- **Email:** [graves4336@fastmail.com](mailto:graves4336@fastmail.com)
- **GitHub:** [post an issue](https://github.com/graves4336/anki-card-styler/issues)
