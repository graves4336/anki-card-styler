# -*- coding: utf-8 -*-
"""Styles, backups and note types: everything that isn't user interface."""

import os
import re
import json
import random
import hashlib
import datetime
from dataclasses import dataclass
from functools import lru_cache

from aqt import mw
from aqt.theme import theme_manager
from send2trash import send2trash

ADDON = __name__.split(".")[0]

SEPARATOR = "\n\n/* ===== Card Styler: appended style ===== */\n\n"
UNDO_LIMIT = 20  # how many applies can be undone
IMAGE_OCCLUSION_KIND = 6  # Anki's originalStockKind for Image Occlusion
CARDS_PER_TYPE = 20  # cards sampled from each note type for the preview


def anki_is_night():
    """Whether Anki is currently showing its night (dark) theme."""
    return bool(theme_manager.night_mode)


# --------------------------------------------------------------------------
# Storage locations
#
# User data is kept next to the collection file (the Anki profile folder),
# NOT inside the add-on folder, because add-on folders are replaced when an
# add-on is upgraded. See https://docs.ankiweb.net/addons/addon-folders
# --------------------------------------------------------------------------

def user_dir():
    """Base folder for this add-on's user data (next to the collection)."""
    if mw.col is None:
        return None
    base = os.path.dirname(os.path.abspath(mw.col.path))
    d = os.path.join(base, "card_styler_styles")
    os.makedirs(d, exist_ok=True)
    return d


def custom_style_dir():
    """Folder where user-added custom .css styles are stored."""
    d = user_dir()
    if d is None:
        return None
    p = os.path.join(d, "custom")
    os.makedirs(p, exist_ok=True)
    return p


def backups_path():
    d = user_dir()
    return os.path.join(d, "backups.json") if d else None


def originals_path():
    """Manifest of style files auto-captured from the collection's own styling."""
    d = user_dir()
    return os.path.join(d, "originals.json") if d else None


def captured_path():
    """Note types whose original styling has already been dealt with."""
    d = user_dir()
    return os.path.join(d, "captured.json") if d else None


def read_json(path, default):
    if not path or not os.path.exists(path):
        return default
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except OSError:
        return default
    except ValueError:
        # keep the damaged file for recovery instead of overwriting it
        try:
            os.replace(path, path + ".damaged")
        except OSError:
            pass
        return default
    return data if isinstance(data, type(default)) else default


def write_text(path, text):
    """Write via a temp file, so a crash can't leave a half-written file."""
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    os.replace(tmp, path)


def write_json(path, data):
    write_text(path, json.dumps(data, ensure_ascii=False, indent=2))


def load_originals():
    return read_json(originals_path(), [])


def save_originals(data):
    write_json(originals_path(), data)


def css_hash(css):
    return hashlib.sha1(css.encode("utf-8", "surrogatepass")).hexdigest()


def load_history():
    """Undo steps, oldest first.

    Each step: {"style", "when", "types": {note type: {"css", "after"}}},
    where "css" is the previous styling and "after" a hash of what was
    applied. Files from older versions ({note type: {css, style, when}})
    are converted, one step per style.
    """
    data = read_json(backups_path(), {})
    if isinstance(data.get("history"), list):
        return data["history"]
    steps = {}
    for nt, entry in data.items():
        if not isinstance(entry, dict) or "css" not in entry:
            continue
        style, when = entry.get("style", ""), entry.get("when", "")
        step = steps.setdefault(style, {"style": style, "when": when, "types": {}})
        step["when"] = max(step["when"], when)
        step["types"][nt] = {"css": entry["css"]}
    return sorted(steps.values(), key=lambda step: step["when"])


def save_history(history):
    write_json(backups_path(), {"history": history[-UNDO_LIMIT:]})


@dataclass
class Style:
    name: str
    path: str
    original: bool = False  # auto-captured from the collection's own styling
    favourite: bool = False

    @property
    def filename(self):
        return os.path.basename(self.path)


def favourites_path():
    d = user_dir()
    return os.path.join(d, "favourites.json") if d else None


def load_favourites():
    return read_json(favourites_path(), [])


def set_favourite(filename, on):
    names = [n for n in load_favourites() if n != filename]
    if on:
        names.append(filename)
    write_json(favourites_path(), names)


def all_styles():
    """Every selectable style: favourites first, then originals, then the rest."""
    d = custom_style_dir()
    if d is None:
        return []
    originals, favourites = set(load_originals()), set(load_favourites())
    styles = [
        Style(fn[:-4], os.path.join(d, fn), fn in originals, fn in favourites)
        for fn in os.listdir(d) if fn.lower().endswith(".css")
    ]
    return sorted(styles, key=lambda s: (not s.favourite, not s.original, s.name.lower()))


def add_style(path):
    """Copy a .css file into the styles folder; returns the new path.

    Never overwrites: a different style with the same name gets a number.
    Raises ValueError (with a message for the user) if it isn't usable.
    """
    stem, ext = os.path.splitext(os.path.basename(path))
    if ext.lower() != ".css":
        raise ValueError("Please choose a .css file.")
    css = read_style(path)
    if not css.strip():
        raise ValueError("That style file is empty or could not be read.")
    d = custom_style_dir()
    target = os.path.join(d, f"{stem}.css")
    if os.path.exists(target) and normalized(read_style(target)) == normalized(css):
        return target
    target = unique_path(d, stem)
    write_text(target, css)
    return target


def rename_style(style, new_name):
    """Rename a style, keeping its star and original tag; returns the path."""
    stem = safe_filename(new_name).rstrip(". ")
    if not stem:
        raise ValueError("Please enter a name.")
    target = os.path.join(os.path.dirname(style.path), f"{stem}.css")
    if target == style.path:
        return target
    same_file = os.path.normcase(target) == os.path.normcase(style.path)
    if os.path.exists(target) and not same_file:
        raise ValueError(f"There is already a style called '{stem}'.")
    os.rename(style.path, target)
    new = os.path.basename(target)
    if style.original:
        save_originals([new if n == style.filename else n for n in load_originals()])
    if style.favourite:
        set_favourite(style.filename, False)
        set_favourite(new, True)
    return target


def duplicate_style(style):
    target = unique_path(os.path.dirname(style.path), f"{style.name} copy")
    write_text(target, read_style(style.path))
    return target


def delete_style(style):
    """Move a style to the recycle bin."""
    send2trash(style.path)
    if style.original:
        save_originals([n for n in load_originals() if n != style.filename])
    if style.favourite:
        set_favourite(style.filename, False)


def is_image_occlusion(name, model=None):
    """Image Occlusion note types must never be restyled.

    Checks the built-in kind too, so renamed or translated ones are caught.
    """
    if "image occlusion" in name.lower():
        return True
    return bool(model) and model.get("originalStockKind") == IMAGE_OCCLUSION_KIND


def note_types():
    """{name: note type dict} for every note type that may be restyled."""
    out = {}
    for entry in mw.col.models.all_names_and_ids():
        model = mw.col.models.by_name(entry.name)
        if model is not None and not is_image_occlusion(entry.name, model):
            out[entry.name] = model
    return out


def normalized(css):
    """CSS in a form that compares equal regardless of line endings."""
    return (css or "").replace("\r\n", "\n").strip()


def style_is_applied(current, css):
    """Whether `css` is the styling (Replace) or was appended last (Append)."""
    return current == css or current.endswith(normalized(SEPARATOR) + "\n\n" + css)


_style_cache = {}  # path -> ((mtime, size), css)


def read_style(path):
    """The style's CSS, re-read from disk only when the file has changed."""
    try:
        st = os.stat(path)
        key = (st.st_mtime_ns, st.st_size)
        cached = _style_cache.get(path)
        if cached and cached[0] == key:
            return cached[1]
        with open(path, "rb") as f:
            raw = f.read()
    except OSError:
        return ""
    try:
        css = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        css = raw.decode("cp1252", "replace")
    css = css.replace("\r\n", "\n")
    _style_cache[path] = (key, css)
    return css


def safe_filename(name):
    return re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).strip()


def unique_path(folder, stem):
    """A path for <stem>.css that doesn't exist yet."""
    path = os.path.join(folder, f"{stem}.css")
    n = 2
    while os.path.exists(path):
        path = os.path.join(folder, f"{stem} ({n}).css")
        n += 1
    return path


def sync_current_styles():
    """Save each note type's original styling as a style — ONCE, deduped.

    Note types sharing the same styling produce ONE style, named after the
    first of them. A note type is only captured the first time it is seen,
    so styling applied later is never mistaken for an original, and captured
    files are never overwritten. Image Occlusion note types are skipped.
    """
    d = custom_style_dir()
    if d is None or mw.col is None:
        return 0
    files = {fn for fn in os.listdir(d) if fn.lower().endswith(".css")}
    existing_css = {normalized(read_style(os.path.join(d, fn))) for fn in files}
    originals = load_originals()
    captured = set(read_json(captured_path(), []))
    before = (list(originals), set(captured))
    saved = 0
    for name, model in note_types().items():
        stem = f"{safe_filename(name)} styling"
        # Files captured by versions that kept no manifest
        if not before[1] and f"{stem}.css" in files:
            if f"{stem}.css" not in originals:
                originals.append(f"{stem}.css")
            captured.add(name)
        if name in captured:
            continue
        css = normalized(model.get("css"))
        if css and css not in existing_css and SEPARATOR.strip() not in css:
            path = unique_path(d, stem)
            write_text(path, css)
            originals.append(os.path.basename(path))
            existing_css.add(css)
            saved += 1
        captured.add(name)
    if originals != before[0]:
        save_originals(originals)
    if captured != before[1]:
        write_json(captured_path(), sorted(captured))
    return saved


def save_note_type_css(changes, label):
    """Write {note type: css} as a single entry in Anki's own undo list."""
    pos = mw.col.add_custom_undo_entry(label)
    try:
        for name, css in changes.items():
            model = dict(mw.col.models.by_name(name))
            model["css"] = css
            mw.col.models.update_dict(model)
    finally:
        mw.col.merge_undo_entries(pos)
        mw.reset()  # redraw any open card with the new styling


# --------------------------------------------------------------------------
# Add-on config (name across Anki versions: getConfig/writeConfig in recent
# versions, read_config/write_config in older ones)
# --------------------------------------------------------------------------

def read_addon_config():
    for name in ("getConfig", "read_config", "read_json"):
        fn = getattr(mw.addonManager, name, None)
        if fn is not None:
            try:
                return fn(ADDON) or {}
            except Exception:
                return {}
    return {}


def write_addon_config(data):
    for name in ("writeConfig", "write_config", "write_json"):
        fn = getattr(mw.addonManager, name, None)
        if fn is not None:
            fn(ADDON, data)
            return True
    return False


# --------------------------------------------------------------------------
# Applying and undoing
# --------------------------------------------------------------------------

def combined_css(current, css, append):
    """The styling a note type ends up with when `css` is applied to it."""
    if append and current.strip():
        return current.rstrip() + SEPARATOR + css
    return css


def apply_style(style_name, css, targets, append=False, keep=()):
    """Apply to the target note types; returns how many were changed.

    Note types named in `keep` get the style added after their current
    styling even when the others have theirs replaced.

    The backup is on disk before anything changes: if saving it fails, the
    OSError propagates and no note type has been touched.
    """
    models = note_types()
    changes, step = {}, {}
    for nt in targets:
        if nt not in models:
            continue
        original = models[nt].get("css", "")
        if style_is_applied(normalized(original), normalized(css)):
            continue  # already on; keep its earlier undo step intact
        changes[nt] = combined_css(original, css, append or nt in keep)
        step[nt] = {"css": original, "after": css_hash(changes[nt])}
    if changes:
        save_history(load_history() + [{
            "style": style_name,
            "when": datetime.datetime.now().isoformat(timespec="seconds"),
            "types": step,
        }])
        save_note_type_css(changes, f"Card Styler: {style_name}")
    return len(changes)


def undo_last():
    """Revert the most recent apply, whichever note types it covered.

    Returns (style name, number restored, names left alone because their
    styling was edited since), or None when there is nothing to undo.
    """
    history = load_history()
    if not history:
        return None
    step = history.pop()
    models = note_types()
    changes, edited = {}, []
    for nt, entry in step["types"].items():
        if nt not in models:
            continue
        current = models[nt].get("css", "")
        if current == entry["css"]:
            continue  # already reverted, e.g. with Anki's own undo
        if "after" in entry and css_hash(current) != entry["after"]:
            edited.append(nt)
            continue
        changes[nt] = entry["css"]
    if changes:
        save_note_type_css(changes, "Card Styler: undo")
    save_history(history)
    return step["style"], len(changes), edited


# --------------------------------------------------------------------------
# Preview data
# --------------------------------------------------------------------------

def sample_card_ids(names):
    """A random mix of cards, a few from each of the given note types."""
    ids = []
    for name in names:
        mid = mw.col.models.id_for_name(name)
        if mid:
            ids += mw.col.db.list(
                "select id from cards where nid in (select id from notes where mid = ?)"
                " order by random() limit ?", mid, CARDS_PER_TYPE)
    random.shuffle(ids)
    return ids


def _declarations(css):
    """[(selector, {property: value})] for the simple rules in a stylesheet."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.DOTALL)
    rules = []
    for prelude, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
        decls = {}
        for part in body.split(";"):
            prop, sep, value = part.partition(":")
            if sep:
                decls[prop.strip().lower()] = value.replace("!important", "").strip()
        for selector in prelude.rpartition(";")[2].split(","):
            rules.append((" ".join(selector.split()), decls))
    return rules


# Names Anki itself puts on the page: having them says nothing about whether
# a style was written for a particular template.
ANKI_NAMES = {
    "card", "cloze", "cloze-inactive", "nightmode", "night_mode", "night-mode",
    "mobile", "iphone", "ipad", "android", "win", "mac", "linux", "iswin", "ismac",
    "islin", "chrome", "qa", "answer", "typeans", "typegood", "typebad", "typemissed",
    "replay-button", "replaybutton", "soundlink", "latex", "mathjax", "hint", "drawing",
}


@lru_cache(maxsize=256)
def custom_names(css):
    """Class and id names a stylesheet has rules for, minus Anki's own."""
    names = set()
    for selector, _decls in _declarations(css):
        selector = re.sub(r"\[[^\]]*\]", "", selector)  # [src="x.png"] isn't a class
        names.update(re.findall(r"[.#]([A-Za-z_][\w-]*)", selector))
    return frozenset(n for n in names
                     if n.lower() not in ANKI_NAMES and not re.match(r"card\d+$", n))


@lru_cache(maxsize=256)
def template_names(text):
    """Every word in a template's tags and scripts that could be a class or id."""
    text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    parts = re.findall(r"<script\b[^>]*>(.*?)</script>", text, re.DOTALL | re.IGNORECASE)
    for quoted, bare in re.findall(
            r"""\b(?:class|id)\s*=\s*(?:["']([^"']*)["']|([^\s"'>]+))""", text, re.IGNORECASE):
        parts.append(quoted or bare)
    return frozenset(re.findall(r"[A-Za-z_][\w-]*", " ".join(parts)))


def check_fit(model, css, append=False):
    """How a style may not suit a note type, judged by the names they share.

    "lost":   the note type's current styling has rules its templates use and
              the new style lacks, so replacing would drop them.
    "unused": the style is written for a layout these templates don't have.
    None:     nothing to warn about.

    This can't see what scripts really do, so treat it as a hint.
    """
    current = model.get("css", "")
    if style_is_applied(normalized(current), normalized(css)):
        return None
    used = template_names("\n".join(t["qfmt"] + "\n" + t["afmt"] for t in model["tmpls"]))
    offered = custom_names(css)
    if not append and (custom_names(current) & used) - offered:
        return "lost"
    if offered and not offered & used:
        return "unused"
    return None


def parse_color(value):
    """(r, g, b) for a hex or rgb() color, or None."""
    m = re.match(r"#([0-9a-f]{3,8})\b", value, re.IGNORECASE)
    if m:
        h = m.group(1)
        if len(h) in (3, 4):
            h = "".join(c * 2 for c in h)
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) if len(h) in (6, 8) else None
    m = re.match(r"rgba?\(\s*(\d+)[\s,]+(\d+)[\s,]+(\d+)", value, re.IGNORECASE)
    if m:
        return tuple(min(255, int(c)) for c in m.groups())
    return {"white": (255, 255, 255), "black": (0, 0, 0), "blue": (0, 0, 255),
            "red": (255, 0, 0), "green": (0, 128, 0)}.get(value.split(" ")[0].lower())


_palette_cache = {}


def style_palette(css, dark):
    """The colors that sum a style up, for thumbnails and swatches.

    {"page", "card", "text", "a", "b"} as (r, g, b): a best effort at
    reading the stylesheet, with sensible stand-ins for what isn't found.
    """
    key = (css, dark)
    if key in _palette_cache:
        return _palette_cache[key]
    night = re.compile(r"\.night_?-?mode", re.IGNORECASE)
    props, accents = {}, {}
    for want_night in ((False, True) if dark else (False,)):
        for selector, decls in _declarations(css):
            if bool(night.search(selector)) != want_night:
                continue
            base = night.sub("", selector).strip()
            if base in (".card", ":root", "html", "body", ""):
                props.update(decls)
            elif base in (".cloze", ".card .cloze") and "color" in decls:
                accents["a"] = decls["color"]
            elif base in ("b", "strong", ".card b", ".card strong") and "color" in decls:
                accents["b"] = decls["color"]

    def color(*values):
        for value in values:
            for _ in range(5):  # follow var(--x) chains
                m = re.match(r"var\(\s*(--[\w-]+)", value or "")
                if not m:
                    break
                value = props.get(m.group(1), "")
            found = parse_color(value or "")
            if found:
                return found
        return None

    page = color(props.get("background-color"), props.get("background")) or (
        (44, 44, 44) if dark else (255, 255, 255))
    card = color(props.get("--card-bg")) or page
    readable = (235, 235, 235) if sum(card) < 380 else (30, 30, 30)
    text = color(props.get("--text-fg"), props.get("color")) or readable
    palette = {
        "page": page, "card": card, "text": text,
        "a": color(props.get("--cloze-fg"), accents.get("a")) or text,
        "b": color(props.get("--bold-fg"), accents.get("b")) or text,
    }
    _palette_cache[key] = palette
    return palette
