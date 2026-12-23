# -*- coding: utf-8 -*-
"""
Card Styler — an Anki add-on for manually picking and applying card styling.

Styles live in your own collection folder (custom .css files). The first
time the dialog opens, the styling each of your note types currently uses
is saved automatically as a custom style (deduplicated: note types sharing
the same styling produce one style), so your original looks are always
available as backups. These auto-captured styles are tracked in a manifest
and sorted to the top of the list with an "original" badge. Image
Occlusion note types are never restyled.
"""

import os
import json
import shutil
import datetime

from aqt import mw
from aqt.utils import qconnect, showInfo, showWarning
from aqt.qt import (
    QAction,
    Qt,
    QDialog,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QLabel,
    QCheckBox,
    QComboBox,
    QTextEdit,
    QStackedWidget,
    QScrollArea,
    QFrame,
    QFileDialog,
    QDesktopServices,
    QUrl,
    QFont,
    pyqtSignal,
    QWebEngineView,
)

ADDON_DIR = os.path.dirname(os.path.abspath(__file__))

SEPARATOR = "\n\n/* ===== Card Styler: appended style ===== */\n\n"
PREVIEW_LIMIT = 20000  # chars of CSS shown in the preview pane

# Sample card shown in the rendered preview. The class names mirror the
# anki-prettify card template (.card / .card.night_mode / .prettify-*), and
# the ids cover common generic selectors (#question / #answer / .card).
SAMPLE_HTML = """\
<!doctype html>
<html>
<head>
<meta charset="utf-8">
<style>{page}{css}</style>
</head>
<body>
<div class="card{night}">
  <div class="prettify-flashcard">
    <div class="prettify-deck">Example Deck <span class="prettify-subdeck">&#8250; Geography</span></div>
    <div class="prettify-tags"><span class="prettify-tag">capitals</span> <span class="prettify-tag">europe</span></div>
    <div class="prettify-field" id="question">
      What is the capital of <span class="cloze">France</span>?<br><br>
      Hint: it starts with <b>P</b> and has <i>five</i> letters.
    </div>
    <div class="prettify-divider prettify-divider--answer"></div>
    <div class="prettify-field prettify-field--back" id="answer">
      <b>Paris</b>
    </div>
  </div>
</div>
</body>
</html>
"""


def build_sample_html(css, dark=False):
    """Render the sample card with the given CSS applied.

    In dark (night) mode the sample sits on a dark page background and
    gets the night_mode class, matching how Anki renders night-mode cards.
    """
    page = "html,body { background-color: #111111; color-scheme: dark; }" \
        if dark else ""
    return SAMPLE_HTML.format(css=css, night=" night_mode" if dark else "", page=page)


def anki_is_night():
    """Whether Anki's night mode is currently on (mw.night_mode).

    Used so the preview opens in the same mode the user is looking at.
    """
    return bool(getattr(mw, "night_mode", False))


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


def load_originals():
    p = originals_path()
    if p and os.path.exists(p):
        try:
            with open(p, encoding="utf-8") as f:
                return json.load(f)
        except (OSError, json.JSONDecodeError):
            return []
    return []


def save_originals(data):
    p = originals_path()
    if p:
        try:
            with open(p, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except OSError:
            pass


def load_backups():
    p = backups_path()
    if p and os.path.exists(p):
        try:
            with open(p, encoding="utf-8") as f:
                return json.load(f)
        except (OSError, json.JSONDecodeError):
            return {}
    return {}


def save_backups(data):
    p = backups_path()
    if p:
        try:
            with open(p, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except OSError:
            pass


def all_styles():
    """Every selectable style: (display name, file path, source).

    Only user styles are listed (custom folder next to the collection);
    the add-on ships with no themes of its own. Auto-captured styles (the
    collection's original stylings, per the manifest) come first, tagged
    'original'; everything else is 'custom'.
    """
    originals = set(load_originals())
    out_custom = []
    cdir = custom_style_dir()
    if cdir:
        for fn in sorted(os.listdir(cdir)):
            if fn.lower().endswith(".css"):
                if fn in originals:
                    out_custom.append((fn[:-4], os.path.join(cdir, fn), "original"))
                else:
                    out_custom.append((fn[:-4], os.path.join(cdir, fn), "custom"))
    # originals first (alphabetical within each group), customs after
    out = [s for s in out_custom if s[2] == "original"] + \
          [s for s in out_custom if s[2] == "custom"]
    return out


def is_image_occlusion(name):
    """Image Occlusion note types must never be restyled."""
    return "image occlusion" in name.lower()


def read_style(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def sync_current_styles():
    """Save the collection's current stylings as custom styles — ONCE, deduped.

    Note types sharing the same styling produce ONE custom style (named
    after the first note type in that group), not one per note type. Each
    captured styling is written only the first time it is seen and is never
    overwritten, so these stay as permanent backups of the styling you had
    before using this add-on. Image Occlusion note types are skipped.
    """
    d = custom_style_dir()
    if d is None or mw.col is None:
        return 0
    invalid = '<>:"/\\|?'
    # stylings already captured (by content), so dedupe holds across refreshes
    existing_css = set()
    for fn in os.listdir(d):
        if fn.lower().endswith(".css"):
            try:
                with open(os.path.join(d, fn), encoding="utf-8") as f:
                    existing_css.add(f.read().strip())
            except OSError:
                continue
    originals = load_originals()
    # Backfill: styles captured by earlier versions (before the manifest
    # existed) follow the exact "<note type> styling.css" naming — match
    # them against current note type names so they still get the badge.
    existing_files = set(os.listdir(d))
    for name in mw.col.models.all_names():
        if is_image_occlusion(name):
            continue
        safe = "".join("_" if c in invalid else c for c in name).strip()
        fn = f"{safe} styling.css"
        if fn in existing_files and fn not in originals:
            originals.append(fn)
            save_originals(originals)
    saved = 0
    groups = {}
    for name in mw.col.models.all_names():
        if is_image_occlusion(name):
            continue
        model = mw.col.models.by_name(name)
        if model is None:
            continue
        css = (model.get("css", "") or "").strip()
        if not css:
            continue
        groups.setdefault(css, []).append(name)
    for css, names in groups.items():
        if css in existing_css:
            continue
        safe_name = "".join("_" if c in invalid else c for c in names[0]).strip()
        path = os.path.join(d, f"{safe_name} styling.css")
        if os.path.exists(path):
            continue  # keep the original backup untouched, forever
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(css)
            saved += 1
            fname = os.path.basename(path)
            if fname not in originals:
                originals.append(fname)
                save_originals(originals)
        except OSError:
            continue
    return saved


# --------------------------------------------------------------------------
# Add-on config (name across Anki versions: getConfig/writeConfig in recent
# versions, read_config/write_config in older ones)
# --------------------------------------------------------------------------

def read_addon_config():
    for name in ("getConfig", "read_config", "read_json"):
        fn = getattr(mw.addonManager, name, None)
        if fn is not None:
            try:
                return fn(__name__) or {}
            except Exception:
                return {}
    return {}


def write_addon_config(data):
    for name in ("writeConfig", "write_config", "write_json"):
        fn = getattr(mw.addonManager, name, None)
        if fn is not None:
            fn(__name__, data)
            return True
    return False


# --------------------------------------------------------------------------
# Style list: clickable rows with badge chips
#
# Anki themes its widgets with stylesheets (not palette colors), so custom
# painting that reads palette colors would render invisible text in dark
# themes. Rows are plain widgets instead: names use the theme's own colors
# (always readable), badges are fixed-color chips via stylesheet.
# --------------------------------------------------------------------------

CHIP_STYLE = (
    "color: #ffffff; border-radius: 9px; padding: 2px 10px;"
    " font-size: 11px; font-weight: 600;"
)
CHIP_COLORS = {
    "applied": "#22c75e",   # green
    "original": "#d97706",  # amber
}
ROW_SELECTED = (
    "background-color: rgba(96, 165, 250, 0.22);"
    " border: 1px solid rgba(96, 165, 250, 0.55);"
    " border-radius: 10px;"
)

# One stylesheet for the WHOLE dialog so every widget shares the same look:
# translucent neutrals + rounded corners + accent tints. Because it only
# uses translucent grays/accents (never opaque colors), it reads well in
# both Anki's light and dark themes, whose text colors come from the theme.
DIALOG_QSS = (
    "QDialog { }"
    # buttons
    "QPushButton { padding: 7px 14px; border-radius: 9px;"
    " border: 1px solid rgba(127, 127, 127, 0.35);"
    " background-color: rgba(127, 127, 127, 0.12); }"
    "QPushButton:hover { border-color: rgba(127, 127, 127, 0.60);"
    " background-color: rgba(127, 127, 127, 0.20); }"
    "QPushButton:pressed { background-color: rgba(127, 127, 127, 0.26); }"
    "QPushButton#primary { border-color: rgba(59, 130, 246, 0.70);"
    " background-color: rgba(59, 130, 246, 0.28); font-weight: 600; }"
    "QPushButton#primary:hover { background-color: rgba(59, 130, 246, 0.40); }"
    # dropdowns
    "QComboBox { padding: 5px 10px; border-radius: 9px;"
    " border: 1px solid rgba(127, 127, 127, 0.35);"
    " background-color: rgba(127, 127, 127, 0.12); min-height: 24px; }"
    "QComboBox:hover { border-color: rgba(127, 127, 127, 0.60);"
    " background-color: rgba(127, 127, 127, 0.18); }"
    # panels (the two big rounded containers)
    "QFrame#panel { border-radius: 12px;"
    " border: 1px solid rgba(127, 127, 127, 0.28);"
    " background-color: rgba(127, 127, 127, 0.06); }"
    # inline chips (selected-style indicator)
    "QLabel#chip { padding: 3px 10px; border-radius: 8px;"
    " border: 1px solid rgba(127, 127, 127, 0.30);"
    " background-color: rgba(127, 127, 127, 0.14); font-weight: 600; }"
    # list rows
    "StyleRow:hover { background-color: rgba(127, 127, 127, 0.18);"
    " border-radius: 10px; }"
    # text areas
    "QTextEdit { border-radius: 10px; border: 1px solid rgba(127, 127, 127, 0.25);"
    " background-color: rgba(127, 127, 127, 0.08); padding: 6px; }"
    # keep scroll areas invisible inside panels
    "QScrollArea { background-color: transparent; border: none; }"
)


class ChipLabel(QLabel):
    """A badge chip that can be clicked (e.g. to see what it refers to)."""

    clicked = pyqtSignal()

    def mousePressEvent(self, event):
        self.clicked.emit()
        super().mousePressEvent(event)


class StyleRow(QWidget):
    """One selectable row: style name + badge chips. Click to select."""

    appliedClicked = pyqtSignal(int)  # row index; fires on green badge click

    def __init__(self, parent, owner, index, name, source):
        super().__init__(parent)
        # owner = the StyledStyleList that manages selection (the parent
        # widget is just the scroll-area container, not the list itself)
        self._owner = owner
        self._index = index
        self._source = source
        self._selected = False
        self._applied_count = 0
        self._applied_names = []
        lay = QHBoxLayout(self)
        lay.setContentsMargins(8, 5, 8, 5)
        lay.setSpacing(8)
        self.name_label = QLabel(name)
        lay.addWidget(self.name_label)
        self._chip_original = QLabel("original")
        self._chip_original.setStyleSheet(
            CHIP_STYLE + f" background-color: {CHIP_COLORS['original']};"
        )
        self._chip_original.setVisible(source == "original")
        lay.addWidget(self._chip_original)
        self._chip_applied = ChipLabel("applied")
        self._chip_applied.setStyleSheet(
            CHIP_STYLE + f" background-color: {CHIP_COLORS['applied']};"
        )
        self._chip_applied.hide()
        self._chip_applied.clicked.connect(lambda: self.appliedClicked.emit(self._index))
        lay.addWidget(self._chip_applied)
        lay.addStretch(1)

    def mousePressEvent(self, event):
        if self._owner is not None:
            self._owner.select_row(self._index)
        super().mousePressEvent(event)

    def set_selected(self, on):
        if on == self._selected:
            return
        self._selected = on
        self.setStyleSheet(ROW_SELECTED if on else "")

    def set_applied(self, count, total, names):
        """Show the green badge.

        Badge text is plain 'applied' when the style covers every targeted
        note type, and 'applied N/M' when it covers only some of them.
        Clicking the badge reports which note types it is on.
        """
        self._applied_count = count
        self._applied_names = list(names)
        on = count > 0
        if on:
            if total and count < total:
                self._chip_applied.setText(f"applied {count}/{total}")
                self._chip_applied.setToolTip(
                    "Click to see which note types this style is applied to."
                )
            else:
                self._chip_applied.setText("applied")
                self._chip_applied.setToolTip("")
        self._chip_applied.setVisible(on)


class StyledStyleList(QWidget):
    """Scrollable list of style rows with selection and badge support."""

    selectionChanged = pyqtSignal()
    appliedClicked = pyqtSignal(int)  # row index; from a green badge click

    def __init__(self, parent=None):
        super().__init__(parent)
        self._rows = []
        self._styles = []
        self._current = -1
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setStyleSheet("background-color: transparent; border: none;")
        self.inner = QWidget()
        inner_lay = QVBoxLayout(self.inner)
        inner_lay.setContentsMargins(0, 0, 0, 0)
        inner_lay.addStretch(1)
        self.scroll.setWidget(self.inner)
        self._inner_lay = inner_lay
        outer.addWidget(self.scroll, 1)

    def set_styles(self, styles):
        """(name, path, source) tuples; rebuilds the rows."""
        for row in self._rows:
            self._inner_lay.removeWidget(row)
            row.deleteLater()
        self._rows = []
        self._styles = list(styles)
        self._current = -1
        for i, (name, path, source) in enumerate(styles):
            row = StyleRow(self.inner, self, i, name, source)
            row.setToolTip(path)
            row.appliedClicked.connect(self.appliedClicked)
            self._inner_lay.insertWidget(self._inner_lay.count() - 1, row)
            self._rows.append(row)

    def select_row(self, i):
        if i == self._current or i < 0 or i >= len(self._rows):
            return
        for j, row in enumerate(self._rows):
            row.set_selected(j == i)
        self._current = i
        self.selectionChanged.emit()

    def select_by_name(self, name):
        for i, (n, _p, _s) in enumerate(self._styles):
            if n == name:
                self.select_row(i)
                return

    def current_index(self):
        return self._current

    def path_at(self, i):
        if 0 <= i < len(self._styles):
            return self._styles[i][1]
        return None

    def count(self):
        return len(self._rows)

    def mark_applied_many(self, infos, total):
        """Mark badges for every style in `infos` (path -> (count, names)).

        Styles not in `infos` get no badge. `total` is how many note types
        are targeted, used for the 'applied N/M' badge text.
        """
        for i, row in enumerate(self._rows):
            path = self._styles[i][1]
            count, names = infos.get(path, (0, []))
            row.set_applied(count, total, names)

    def applied_names(self, i):
        """Note types the style at row i is currently applied to."""
        if 0 <= i < len(self._rows):
            return self._rows[i]._applied_names
        return []


# --------------------------------------------------------------------------
# Note-type picker: checkbox multi-select
#
# "All note types" is checked by default (the previous behaviour); ticking
# individual boxes switches to picking note types one-by-one.
# --------------------------------------------------------------------------

class NoteTypeList(QWidget):
    """Checkbox list of note types: pick targets one-by-one, or all at once."""

    changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._checks = {}  # note type name -> QCheckBox (insertion order kept)
        self._all_check = None
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setStyleSheet("background-color: transparent; border: none;")
        self.inner = QWidget()
        inner_lay = QVBoxLayout(self.inner)
        inner_lay.setContentsMargins(0, 0, 0, 0)
        inner_lay.addStretch(1)
        self.scroll.setWidget(self.inner)
        self._inner_lay = inner_lay
        outer.addWidget(self.scroll, 1)

    def set_note_types(self, names):
        """(Re)build the checkbox rows; 'All note types' checked by default."""
        self._checks = {}
        self._all_check = None
        # drop the old rows (the trailing stretch is a layout item, kept)
        for i in reversed(range(self._inner_lay.count())):
            item = self._inner_lay.itemAt(i)
            w = item.widget()
            if w is not None:
                self._inner_lay.removeWidget(w)
                w.deleteLater()
        # "All note types" row
        self._all_check = QCheckBox("All note types")
        self._all_check.setChecked(True)
        qconnect(self._all_check.toggled, self._on_all_toggled)
        self._inner_lay.insertWidget(0, self._all_check)  # top row, above the stretch
        # one checkbox per note type
        for name in names:
            cb = QCheckBox(name)
            cb.setChecked(False)
            cb.setEnabled(False)  # greyed out while "All" is on
            qconnect(cb.toggled, self._on_item_toggled)
            self._inner_lay.insertWidget(self._inner_lay.count() - 1, cb)
            self._checks[name] = cb

    def _on_all_toggled(self, checked):
        for cb in self._checks.values():
            cb.blockSignals(True)
            if checked:
                cb.setChecked(False)  # "All" wins: clear individual picks
            cb.setEnabled(not checked)  # individual picks only when "All" is off
            cb.blockSignals(False)
        self.changed.emit()

    def _on_item_toggled(self, checked):
        if checked and self._all_check is not None and self._all_check.isChecked():
            # picking one type individually turns "All note types" off
            self._all_check.setChecked(False)  # re-enables the item boxes
        self.changed.emit()

    def select(self, names):
        """Check exactly the given note types (turns 'All' off)."""
        wanted = set(names)
        for name, cb in self._checks.items():
            cb.blockSignals(True)
            cb.setChecked(name in wanted)
            cb.setEnabled(True)
            cb.blockSignals(False)
        if self._all_check is not None:
            self._all_check.blockSignals(True)
            self._all_check.setChecked(False)
            self._all_check.blockSignals(False)
        self.changed.emit()

    def targets(self):
        """The note types currently targeted for applying a style."""
        if self._all_check is not None and self._all_check.isChecked():
            return list(self._checks.keys())
        return [name for name, cb in self._checks.items() if cb.isChecked()]

    def note_type_names(self):
        return list(self._checks.keys())


# --------------------------------------------------------------------------
# Dialog
# --------------------------------------------------------------------------

class CardStylerDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Card Styler")
        self.resize(820, 620)
        self._styles = []  # list of (name, path, source)

        # One shared stylesheet for the whole dialog (see DIALOG_QSS):
        # rounded panels, matching buttons/dropdowns, translucent accents.
        self.setStyleSheet(DIALOG_QSS)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(10)

        # --- two panels side by side: note types + styles | preview ------
        cols = QHBoxLayout()
        cols.setSpacing(12)

        # left panel: note-type picker, style list + its actions
        list_panel = QFrame()
        list_panel.setObjectName("panel")
        list_lay = QVBoxLayout(list_panel)
        list_lay.setContentsMargins(12, 10, 12, 10)
        list_lay.setSpacing(8)
        list_lay.addWidget(QLabel("Note types"))
        self.nt_list = NoteTypeList()
        self.nt_list.setToolTip(
            "Choose which note type(s) to restyle.\n"
            "'All note types' is on by default — uncheck it and tick\n"
            "individual boxes to pick note types one-by-one.\n"
            "Image Occlusion note types are never listed."
        )
        self.nt_list.setMaximumHeight(170)  # a compact strip; styles get the rest
        list_lay.addWidget(self.nt_list)
        list_lay.addWidget(QLabel("Styles"))
        self.sel_label = QLabel("No style selected")
        self.sel_label.setObjectName("chip")
        self.sel_label.setToolTip("The style currently selected in the list.")
        list_lay.addWidget(self.sel_label, 0, Qt.AlignmentFlag.AlignLeft)
        self.style_list = StyledStyleList()
        self.style_list.setToolTip(
            "Styles come from your collection's styles folder — add your\n"
            "own with 'Add custom style…'.\n"
            "The styling each note type originally used is saved once as\n"
            "'<note type> styling' (never overwritten) so you can always\n"
            "return to it — those styles are listed at the top with an\n"
            "'original' badge. Styles already in use get a green 'applied'\n"
            "badge (showing 'applied N/M' when only some of the selected\n"
            "note types use it) — click a badge to see which note types."
        )
        list_lay.addWidget(self.style_list, 1)
        btns = QHBoxLayout()
        btns.setSpacing(8)
        self.add_btn = QPushButton("Add custom style…")
        self.open_btn = QPushButton("Open styles folder")
        btns.addWidget(self.add_btn)
        btns.addWidget(self.open_btn)
        btns.addStretch(1)
        list_lay.addLayout(btns)
        cols.addWidget(list_panel, 2)

        # right panel: preview + its toggles
        preview_panel = QFrame()
        preview_panel.setObjectName("panel")
        pv_lay = QVBoxLayout(preview_panel)
        pv_lay.setContentsMargins(12, 10, 12, 10)
        pv_lay.setSpacing(8)
        head = QHBoxLayout()
        head.addWidget(QLabel("Preview"))
        head.addStretch(1)
        self.dark_btn = QPushButton()
        self.dark_btn.setCheckable(True)
        # Open in the same mode the user is looking at in Anki:
        self.dark_btn.setChecked(anki_is_night())
        self._update_dark_label(self.dark_btn.isChecked())
        self.dark_btn.setToolTip(
            "The mode currently previewed — click to switch.\n"
            "Defaults to your Anki night-mode setting.\n"
            "Dark mode adds the night_mode class, like Anki's night mode."
        )
        self.css_btn = QPushButton("View CSS")
        self.css_btn.setCheckable(True)
        self.css_btn.setToolTip("Show the raw CSS text instead of the rendered sample.")
        head.addWidget(self.dark_btn)
        head.addWidget(self.css_btn)
        pv_lay.addLayout(head)

        self.preview_stack = QStackedWidget()
        try:
            self.render_view = QWebEngineView()
        except Exception:
            self.render_view = QTextEdit()  # fallback: no rich rendering
        self.css_view = QTextEdit()
        self.css_view.setReadOnly(True)
        self.css_view.setFont(QFont("monospace"))
        self.preview_stack.addWidget(self.render_view)
        self.preview_stack.addWidget(self.css_view)
        pv_lay.addWidget(self.preview_stack, 1)
        cols.addWidget(preview_panel, 3)

        layout.addLayout(cols, 1)

        # --- bottom bar: mode + actions, all in one row -------------------
        row2 = QHBoxLayout()
        row2.setSpacing(8)
        row2.addWidget(QLabel("Mode"))
        self.mode_combo = QComboBox()
        self.mode_combo.addItem("Replace existing styling", "replace")
        self.mode_combo.addItem("Append to existing styling", "append")
        self.mode_combo.setToolTip(
            "Replace: the note type's styling becomes exactly the chosen style.\n"
            "Append: the chosen style is added after your current styling."
        )
        row2.addWidget(self.mode_combo)
        row2.addStretch(1)
        self.undo_btn = QPushButton("Undo last apply")
        self.apply_btn = QPushButton("Apply styling")
        self.apply_btn.setObjectName("primary")  # blue accent, from DIALOG_QSS
        self.close_btn = QPushButton("Close")
        row2.addWidget(self.undo_btn)
        row2.addWidget(self.apply_btn)
        row2.addWidget(self.close_btn)
        layout.addLayout(row2)

        qconnect(self.add_btn.clicked, self.add_custom_style)
        qconnect(self.open_btn.clicked, self.open_styles_folder)
        qconnect(self.apply_btn.clicked, self.apply)
        qconnect(self.undo_btn.clicked, self.undo_last_apply)
        qconnect(self.close_btn.clicked, self.reject)
        qconnect(self.dark_btn.toggled, self.show_preview)
        qconnect(self.dark_btn.toggled, self._update_dark_label)
        qconnect(self.css_btn.toggled, self.toggle_css_view)
        qconnect(self.nt_list.changed, self.update_applied_badges)
        self.style_list.selectionChanged.connect(self.show_preview)
        self.style_list.appliedClicked.connect(self.show_applied_details)

        self.refresh()

    def _update_dark_label(self, checked):
        """Button label shows the mode currently being previewed."""
        self.dark_btn.setText("Night mode" if checked else "Light mode")

    # --- UI helpers --------------------------------------------------------

    def refresh(self):
        """Rebuild the note type and style lists."""
        names = [n for n in mw.col.models.all_names()
                 if not is_image_occlusion(n)]  # IO types are never restyled
        self.nt_list.set_note_types(names)

        # Capture the collection's current stylings as custom styles —
        # once, deduped, so they stay as permanent backups of your
        # original styling (see sync_current_styles).
        sync_current_styles()

        self._styles = all_styles()
        self.style_list.set_styles(self._styles)

        # Preselect the last used style if still available.
        cfg = read_addon_config()
        last = cfg.get("last_style", "")
        if last:
            self.style_list.select_by_name(last)
        self.update_applied_badges()
        self.show_preview()

    def update_applied_badges(self):
        """Badge every style with how many targeted note types it is on.

        A style counts as applied to a note type when its CSS matches that
        type's current styling — either exactly (Replace mode) or as the
        tail of it (Append mode). The badge reads 'applied N/M' when a
        style covers only some of the M targeted note types, and plain
        'applied' when it covers all of them. Clicking a badge opens the
        list of note types it is applied to.
        """
        targets = self.target_note_types()
        current = {}
        for nt in targets:
            model = mw.col.models.by_name(nt)
            if model is None:
                continue
            css = (model.get("css", "") or "").strip()
            if css:
                current[nt] = css
        infos = {}
        for name, path, source in self._styles:
            css = read_style(path).strip()
            if not css:
                continue
            names = [nt for nt, c in current.items()
                     if c == css or c.endswith(css)]
            if names:
                infos[path] = (len(names), names)
        self.style_list.mark_applied_many(infos, len(targets))

    def show_applied_details(self, i):
        """Popup listing the note types the style at row i is applied to."""
        names = self.style_list.applied_names(i)
        if not names:
            return
        if 0 <= i < len(self._styles):
            style_name = self._styles[i][0]
        else:
            style_name = "?"
        d = QDialog(self)
        d.setWindowTitle("Applied note types")
        d.setStyleSheet(self.styleSheet())  # same cohesive look
        lay = QVBoxLayout(d)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(8)
        lay.addWidget(QLabel(f"“{style_name}” is applied to {len(names)} note type(s):"))
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("background-color: transparent; border: none;")
        inner = QWidget()
        inner_lay = QVBoxLayout(inner)
        inner_lay.setContentsMargins(0, 0, 0, 0)
        inner_lay.addStretch(1)
        for nt in names:
            row = QWidget()
            row_lay = QHBoxLayout(row)
            row_lay.setContentsMargins(4, 3, 4, 3)
            row_lay.addWidget(QLabel(nt))
            row_lay.addStretch(1)
            inner_lay.insertWidget(inner_lay.count() - 1, row)
        scroll.setWidget(inner)
        lay.addWidget(scroll, 1)
        btns = QHBoxLayout()
        btns.addStretch(1)
        ok_btn = QPushButton("Close")
        btns.addWidget(ok_btn)
        lay.addLayout(btns)
        qconnect(ok_btn.clicked, d.accept)
        d.exec()

    def selected_style(self):
        return self.style_list.path_at(self.style_list.current_index())

    def toggle_css_view(self, checked):
        try:
            self.preview_stack.setCurrentIndex(1 if checked else 0)
        except Exception:
            pass

    def show_preview(self, _=None):
        path = self.selected_style()
        if not path:
            self.css_view.setPlainText("Select a style to preview it.")
            self.sel_label.setText("No style selected")
            return
        name, source = "", ""
        for n, p, s in self._styles:
            if p == path:
                name, source = n, s
                break
        self.sel_label.setText(f"Selected: {name}")
        css = read_style(path)

        # raw CSS pane
        shown = css
        if len(shown) > PREVIEW_LIMIT:
            shown = shown[:PREVIEW_LIMIT] + "\n… (preview truncated)"
        self.css_view.setPlainText(shown)

        # rendered sample pane (light or dark)
        html = build_sample_html(css, dark=self.dark_btn.isChecked())
        try:
            if hasattr(self.render_view, "setHtml"):
                self.render_view.setHtml(html)
            else:
                self.render_view.setPlainText(
                    "(Rendered preview is unavailable in this Anki version.)"
                )
        except Exception:
            pass  # never let a preview error break the dialog

    def add_custom_style(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Add a custom style",
            "",
            "Stylesheets (*.css);;All files (*)",
        )
        if not path:
            return
        dest = custom_style_dir()
        if dest is None:
            showWarning("Could not locate the collection folder.")
            return
        target = os.path.join(dest, os.path.basename(path))
        try:
            shutil.copyfile(path, target)
        except OSError as e:
            showWarning(f"Could not copy the style file: {e}")
            return
        self.refresh()
        showInfo(f"Added custom style '{os.path.basename(path)[:-4]}'.")

    def open_styles_folder(self):
        d = custom_style_dir()
        if d:
            QDesktopServices.openUrl(QUrl.fromLocalFile(d))

    # --- targets -------------------------------------------------------------

    def target_note_types(self):
        return self.nt_list.targets()

    # --- apply / undo ----------------------------------------------------------

    def apply(self):
        path = self.selected_style()
        if not path:
            showWarning("Select a style first.")
            return
        targets = self.target_note_types()
        if not targets:
            showWarning("Select at least one note type first.")
            return
        style_name = os.path.basename(path)[:-4]
        css = read_style(path)
        if not css.strip():
            showWarning("That style file is empty.")
            return

        mode = self.mode_combo.currentData()
        backups = load_backups()
        applied = 0
        skipped = []
        for nt in self.target_note_types():
            model = mw.col.models.by_name(nt)
            if model is None:
                skipped.append(nt)
                continue
            original = model.get("css", "")
            backups[nt] = {
                "css": original,
                "style": style_name,
                "when": datetime.datetime.now().isoformat(timespec="seconds"),
            }
            if mode == "append":
                model["css"] = (original.rstrip() + SEPARATOR + css) if original.strip() else css
            else:
                model["css"] = css
            mw.col.models.save(model)
            applied += 1

        save_backups(backups)
        cfg = read_addon_config()
        cfg["last_style"] = style_name
        write_addon_config(cfg)

        msg = f"Applied '{style_name}' styling to {applied} note type(s)."
        if skipped:
            msg += "\nSkipped (not found): " + ", ".join(skipped)
        showInfo(msg)
        self.update_applied_badges()
        self.show_preview()

    def undo_last_apply(self):
        backups = load_backups()
        if not backups:
            showInfo("Nothing to undo — no backups were saved yet.")
            return
        restored = 0
        for nt in self.target_note_types():
            entry = backups.get(nt)
            if entry is None:
                continue
            model = mw.col.models.by_name(nt)
            if model is None:
                continue
            model["css"] = entry.get("css", "")
            mw.col.models.save(model)
            del backups[nt]
            restored += 1
        save_backups(backups)
        self.update_applied_badges()
        if restored:
            showInfo(f"Restored the previous styling for {restored} note type(s).")
        else:
            showInfo("No backup found for the selected note type(s).")


# --------------------------------------------------------------------------
# Menu entry
# --------------------------------------------------------------------------

def open_dialog():
    if mw.col is None:
        showWarning("Open a collection first.")
        return
    try:
        dlg = CardStylerDialog(mw)
    except Exception as e:
        # Show ONE readable error instead of letting it crash or spam.
        showWarning(f"Could not open Card Styler:\n\n{e}")
        return
    dlg.exec()


action = QAction("Card Styler…", mw)
qconnect(action.triggered, open_dialog)
mw.form.menuTools.addAction(action)
