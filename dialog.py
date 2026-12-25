# -*- coding: utf-8 -*-
"""The Card Styler window."""

import html
import json
import math
import os
import re

from aqt import mw
from aqt.qt import (
    QAbstractItemView,
    QAbstractListModel,
    QButtonGroup,
    QCheckBox,
    QColor,
    QDesktopServices,
    QDialog,
    QFileDialog,
    QFont,
    QFrame,
    QHBoxLayout,
    QIcon,
    QItemSelectionModel,
    QLabel,
    QLineEdit,
    QListView,
    QMenu,
    QMessageBox,
    QModelIndex,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPlainTextEdit,
    QPoint,
    QPointF,
    QPushButton,
    QRect,
    QRectF,
    QScrollArea,
    QSize,
    QStackedWidget,
    QStyle,
    QStyledItemDelegate,
    Qt,
    QTimer,
    QUrl,
    QVBoxLayout,
    QWidget,
    pyqtSignal,
)
from aqt.sound import av_player, play_clicked_audio
from aqt.theme import theme_manager
from aqt.utils import (
    askUser,
    getText,
    qconnect,
    restoreGeom,
    saveGeom,
    showWarning,
    tooltip,
)
from aqt.webview import AnkiWebView

from . import core

VIEWS = (("gallery", "Styles view"), ("types", "Note types"))

EMAIL = "graves4336@fastmail.com"
ISSUES_URL = "https://github.com/graves4336/anki-card-styler/issues"
STYLES_URL = "https://github.com/graves4336/anki-prettify-2.0"
STYLES_FOLDER = "src/styles/css"  # where that repository keeps its .css files

SAMPLE_QUESTION = """\
<div class="prettify-flashcard">
  <div class="prettify-deck">Example Deck <span class="prettify-subdeck">&#8250; Geography</span></div>
  <div class="prettify-tags"><span class="prettify-tag">capitals</span> <span class="prettify-tag">europe</span></div>
  <div class="prettify-field">
    What is the capital of <span class="cloze">France</span>?<br><br>
    Hint: it starts with <strong>P</strong> and has <em>five</em> letters.
  </div>
  {answer}
</div>"""
SAMPLE_ANSWER = """\
<div class="prettify-divider prettify-divider--answer"></div>
  <div class="prettify-field prettify-field--back" id="answer"><strong>Paris</strong></div>"""

# Names the note type above a card when several are previewed together. It has
# its own colors, so it stays readable on any style.
NOTE_TYPE_LABEL = (
    '<div style="all: initial; display: block; text-align: center; margin: 0 0 12px;">'
    '<span style="all: initial; display: inline-block; padding: 3px 12px;'
    ' border-radius: 12px; background: #3f4654; color: #ffffff;'
    ' font: 13px system-ui, sans-serif;">{}</span></div>'
)

# --------------------------------------------------------------------------
# Look: one small set of colors per theme, used by the stylesheet and by the
# painted lists alike
# --------------------------------------------------------------------------

DARK = {
    "bg": "#1f1f22", "panel": "#28282c", "hover": "#323238", "line": "#3a3a41",
    "text": "#ececef", "muted": "#a3a3ad", "accent": "#5b9bff",
    "selected": "#263a5a", "on_accent": "#0c1a30", "ok": "#7bd49a", "star": "#f2c14e",
}
LIGHT = {
    "bg": "#f7f7f9", "panel": "#ffffff", "hover": "#eeeef2", "line": "#dcdce3",
    "text": "#1d1d22", "muted": "#62626d", "accent": "#1f66d6",
    "selected": "#e2edfd", "on_accent": "#ffffff", "ok": "#1b7a41", "star": "#c98a00",
}

QSS = """
QDialog, QMessageBox { background: %(bg)s; }
QLabel, QCheckBox { color: %(text)s; background: transparent; border: none; }
QLabel#title { font-size: 16px; font-weight: 600; }
QLabel#muted { color: %(muted)s; }
QPushButton { color: %(text)s; background: %(panel)s; border: 1px solid %(line)s;
  border-radius: 8px; padding: 0 12px; min-height: 30px; margin: 0; }
QPushButton:hover { background: %(hover)s; border: 1px solid %(line)s; }
QPushButton:focus { border: 1px solid %(accent)s; }
QPushButton:disabled { color: %(muted)s; }
QPushButton::menu-indicator { image: none; width: 0; }
QPushButton#primary { background: %(accent)s; border-color: %(accent)s;
  color: %(on_accent)s; font-weight: 600; padding: 0 18px; }
QPushButton#primary:disabled { background: %(hover)s; border-color: %(line)s; color: %(muted)s; }
QPushButton#icon { padding: 0; min-width: 32px; max-width: 32px; }
QPushButton#warning { background: transparent; border-color: transparent; color: %(star)s; }
QPushButton#warning:hover { background: %(hover)s; }
QPushButton#warning:focus { border-color: %(accent)s; }
QFrame#segments { background: %(panel)s; border: 1px solid %(line)s; border-radius: 8px; }
QFrame#segments QPushButton { background: transparent; border: 1px solid transparent;
  border-radius: 6px; min-height: 24px; color: %(muted)s; }
QFrame#segments QPushButton:hover { color: %(text)s; }
QFrame#segments QPushButton:checked { background: %(selected)s; color: %(text)s; }
QFrame#segments QPushButton:focus { border-color: %(accent)s; }
QLineEdit { color: %(text)s; background: %(panel)s; border: 1px solid %(line)s;
  border-radius: 8px; padding: 0 10px; min-height: 30px; }
QLineEdit:focus { border: 1px solid %(accent)s; }
QListView { background: transparent; border: none; outline: none; }
QFrame#hint { background: %(panel)s; border: 1px solid %(line)s; border-radius: 10px; }
QFrame#preview { background: %(panel)s; border: 1px solid %(line)s; border-radius: 10px; }
QPlainTextEdit { color: %(text)s; background: %(panel)s; border: none; }
QFrame#rule { background: %(line)s; border: none; max-height: 1px; min-height: 1px; }
QFrame#popup { background: %(panel)s; border: 1px solid %(line)s; }
QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; border: none; }
QMenu { color: %(text)s; background: %(panel)s; border: 1px solid %(line)s; padding: 5px; }
QMenu::item { padding: 6px 22px 6px 12px; border-radius: 5px; background: transparent; }
QMenu::item:selected { background: %(hover)s; }
QMenu::item:disabled { color: %(muted)s; }
QMenu::separator { height: 1px; background: %(line)s; margin: 4px 6px; }
QScrollBar:vertical { background: transparent; border: none; width: 10px; margin: 0; }
QScrollBar::handle:vertical { background: %(line)s; border: none; border-radius: 4px;
  min-height: 28px; margin: 0 1px; }
QScrollBar::handle:vertical:hover { background: %(muted)s; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; width: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
"""


def theme():
    return DARK if core.anki_is_night() else LIGHT


def star_path(rect):
    """A five-pointed star filling `rect`."""
    path = QPainterPath()
    c, r = QRectF(rect).center(), rect.width() / 2
    for i in range(10):
        radius = r if i % 2 == 0 else r * 0.42
        angle = math.radians(i * 36 - 90)
        point = QPointF(c.x() + radius * math.cos(angle), c.y() + radius * math.sin(angle))
        path.moveTo(point) if i == 0 else path.lineTo(point)
    path.closeSubpath()
    return path


def star_icon(filled):
    pixmap = QPixmap(48, 48)
    pixmap.fill(Qt.GlobalColor.transparent)
    p = QPainter(pixmap)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    color = QColor(theme()["star"] if filled else theme()["muted"])
    p.setPen(QPen(color, 3.5))
    p.setBrush(color if filled else Qt.BrushStyle.NoBrush)
    p.drawPath(star_path(QRectF(5, 5, 38, 38)))
    p.end()
    return QIcon(pixmap)


def external_icon():
    """A box with an arrow leaving it: this opens outside Anki."""
    pixmap = QPixmap(64, 48)  # the extra width is a gap after the text
    pixmap.fill(Qt.GlobalColor.transparent)
    p = QPainter(pixmap)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.translate(16, 0)
    p.setPen(QPen(QColor(theme()["muted"]), 4.5, Qt.PenStyle.SolidLine,
                  Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    for points in (((22, 11), (8, 11), (8, 40), (37, 40), (37, 26)),  # box
                   ((22, 26), (41, 7)), ((29, 7), (41, 7), (41, 19))):  # arrow
        path = QPainterPath(QPointF(*points[0]))
        for point in points[1:]:
            path.lineTo(QPointF(*point))
        p.drawPath(path)
    p.end()
    return QIcon(pixmap)


# --------------------------------------------------------------------------
# Lists: one model of styles, painted as tiles or as rows
# --------------------------------------------------------------------------

ITEM = Qt.ItemDataRole.UserRole


class ItemModel(QAbstractListModel):
    """A list of objects with a name; delegates paint the object itself."""

    def __init__(self, parent, tip):
        super().__init__(parent)
        self.items = []
        self._tip = tip

    def set_items(self, items):
        self.beginResetModel()
        self.items = list(items)
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.items)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        item = self.items[index.row()]
        if role == ITEM:
            return item
        if role == Qt.ItemDataRole.DisplayRole:
            return item.name
        if role == Qt.ItemDataRole.ToolTipRole:
            return self._tip(item)
        return None


class Painter(QStyledItemDelegate):
    """Shared drawing helpers. `dialog` supplies palettes and usage counts."""

    def __init__(self, dialog):
        super().__init__(dialog)
        self.dialog = dialog
        self.tile_width = 100  # grids widen this to fill the view

    def frame(self, p, option, rect, always=False):
        """Background and border for a row or tile."""
        t = theme()
        selected = option.state & QStyle.StateFlag.State_Selected
        hovered = option.state & QStyle.StateFlag.State_MouseOver
        if not (selected or hovered or always):
            return
        fill = t["selected"] if selected else t["hover"] if hovered else t["panel"]
        edge = t["accent"] if selected else t["line"] if always else fill
        p.setPen(QPen(QColor(edge), 1))
        p.setBrush(QColor(fill))
        p.drawRoundedRect(QRectF(rect).adjusted(0.5, 0.5, -0.5, -0.5), 8, 8)

    def text(self, p, rect, text, color="text", size=0, align=Qt.AlignmentFlag.AlignLeft):
        font = QFont(self.dialog.font())
        if size:
            font.setPointSizeF(max(7.0, font.pointSizeF() + size))
        p.setFont(font)
        p.setPen(QColor(theme()[color]))
        text = p.fontMetrics().elidedText(text, Qt.TextElideMode.ElideRight, rect.width())
        p.drawText(rect, align | Qt.AlignmentFlag.AlignVCenter, text)
        return p.fontMetrics().horizontalAdvance(text)

    def swatch(self, p, rect, palette):
        """Three color bars; an empty outline when there is no known style."""
        clip = QPainterPath()
        clip.addRoundedRect(QRectF(rect), 4, 4)
        if palette:
            p.save()
            p.setClipPath(clip)
            third = rect.width() / 3
            for i, key in enumerate(("card", "b", "a")):
                p.fillRect(QRectF(rect.x() + i * third, rect.y(), third + 1, rect.height()),
                           QColor(*palette[key]))
            p.restore()
        p.setPen(QPen(QColor(theme()["line"]), 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(clip)

    def star(self, p, rect):
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(theme()["star"]))
        p.drawPath(star_path(rect))

    def begin(self, p):
        p.save()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)


class GalleryPainter(Painter):
    """A tile with a miniature card in the style's own colors."""

    def sizeHint(self, option, index):
        return QSize(self.tile_width, 122)

    def paint(self, p, option, index):
        style = index.data(ITEM)
        self.begin(p)
        r = option.rect.adjusted(4, 4, -4, -4)
        self.frame(p, option, r, always=True)
        c = {k: QColor(*v) for k, v in self.dialog.palette_of(style).items()}
        page = QRectF(r.x() + 6, r.y() + 6, r.width() - 12, 60)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(c["page"])
        p.drawRoundedRect(page, 5, 5)
        card = page.adjusted(9, 9, -9, -9)
        p.setBrush(c["card"])
        p.drawRoundedRect(card, 4, 4)
        x, y, w = card.x() + 8, card.y() + 9, card.width() - 16
        for color, dx, dy, width in (("text", 0, 0, 0.75), ("a", 0, 11, 0.30),
                                     ("b", 0.36, 11, 0.22), ("text", 0, 22, 0.5)):
            p.setBrush(c[color])
            p.drawRoundedRect(QRectF(x + w * dx, y + dy, w * width, 4), 2, 2)
        name = QRect(r.x() + 9, r.y() + 70, r.width() - 18, 20)
        if style.favourite:
            self.star(p, QRectF(name.right() - 12, name.y() + 3, 13, 13))
            name.setWidth(name.width() - 18)
        self.text(p, name, style.name)
        label, color = self.dialog.status_of(style)
        self.text(p, QRect(r.x() + 9, r.y() + 89, r.width() - 18, 18), label, color, -1)
        p.restore()


class ListPainter(Painter):
    """A slim row: swatch, name, star, status."""

    def sizeHint(self, option, index):
        return QSize(self.tile_width, 38)

    def paint(self, p, option, index):
        style = index.data(ITEM)
        self.begin(p)
        r = option.rect.adjusted(1, 1, -1, -1)
        self.frame(p, option, r)
        self.swatch(p, QRect(r.x() + 9, r.center().y() - 8, 32, 17),
                    self.dialog.palette_of(style))
        name = QRect(r.x() + 50, r.y(), r.width() - 59, r.height())
        label, color = self.dialog.status_of(style, short=True)
        if label:
            used = self.text(p, name, label, color, -1, Qt.AlignmentFlag.AlignRight)
            name.setWidth(name.width() - used - 8)
        if style.favourite:
            self.star(p, QRectF(name.right() - 12, r.center().y() - 6, 13, 13))
            name.setWidth(name.width() - 18)
        self.text(p, name, style.name)
        p.restore()


class TypePainter(Painter):
    """A note type with the style it currently uses underneath."""

    def sizeHint(self, option, index):
        return QSize(100, 52)

    def paint(self, p, option, index):
        nt = index.data(ITEM)
        self.begin(p)
        r = option.rect.adjusted(1, 1, -1, -1)
        self.frame(p, option, r)
        style = nt.style
        self.swatch(p, QRect(r.x() + 9, r.center().y() - 8, 32, 17),
                    self.dialog.palette_of(style) if style else None)
        w = r.width() - 59
        self.text(p, QRect(r.x() + 50, r.y() + 6, w, 20), nt.name)
        self.text(p, QRect(r.x() + 50, r.y() + 26, w, 18),
                  style.name if style else "Not a saved style", "muted", -1)
        p.restore()


class NoteType:
    def __init__(self, name, style):
        self.name, self.style = name, style


class ItemList(QListView):
    """List view preset; `tile_width` makes it a grid that fills the width."""

    def __init__(self, painter, tile_width=0):
        super().__init__()
        self.setItemDelegate(painter)
        self.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setMouseTracking(True)
        self.setUniformItemSizes(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self._tile_width = tile_width
        if tile_width:
            self.setViewMode(QListView.ViewMode.IconMode)
            self.setMovement(QListView.Movement.Static)
            self.setResizeMode(QListView.ResizeMode.Adjust)
            # keep the bar on, so filtering can't change the column widths
            self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)

    def resizeEvent(self, event):
        if self._tile_width:
            width = self.viewport().width() - 1
            columns = max(1, width // self._tile_width)
            painter = self.itemDelegate()
            painter.tile_width = width // columns
            self.setGridSize(painter.sizeHint(None, None))
        super().resizeEvent(event)


# --------------------------------------------------------------------------
# Small widgets
# --------------------------------------------------------------------------

class ElidedLabel(QLabel):
    """One line of text that ends in … when there isn't room for it."""

    def paintEvent(self, event):
        p = QPainter(self)
        text = self.fontMetrics().elidedText(
            self.text(), Qt.TextElideMode.ElideRight, self.width())
        p.setPen(self.palette().color(self.foregroundRole()))
        p.drawText(self.rect(), Qt.AlignmentFlag.AlignVCenter, text)


class Segments(QFrame):
    """A row of buttons of which exactly one is on."""

    changed = pyqtSignal(str)

    def __init__(self, options, current):
        super().__init__()
        self.setObjectName("segments")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(2, 2, 2, 2)
        lay.setSpacing(2)
        self._group = QButtonGroup(self)
        self.buttons = {}
        for key, label in options:
            b = QPushButton(label)
            b.setCheckable(True)
            b.setAutoDefault(False)
            b.setChecked(key == current)
            self._group.addButton(b)
            self.buttons[key] = b
            lay.addWidget(b)
            qconnect(b.toggled, lambda on, k=key: on and self.changed.emit(k))

    def current(self):
        return next(k for k, b in self.buttons.items() if b.isChecked())

    def choose(self, key):
        self.buttons[key].setChecked(True)


class TypePicker(QFrame):
    """Popup with a checkbox per note type, plus one for all of them."""

    changed = pyqtSignal()

    def __init__(self, parent):
        super().__init__(parent, Qt.WindowType.Popup)
        self.setObjectName("popup")
        self.checks = {}
        self._first = True
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 10, 6, 10)
        lay.setSpacing(8)
        self.all_check = QCheckBox("All note types")
        qconnect(self.all_check.clicked, self._on_all_clicked)
        lay.addWidget(self.all_check)
        rule = QFrame()
        rule.setObjectName("rule")
        lay.addWidget(rule)
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        lay.addWidget(self._scroll)

    def set_names(self, names):
        """Rebuild the boxes; everything starts ticked, later picks are kept."""
        picked = set(names) if self._first or self.all_selected() else set(self.targets())
        self._first = False
        inner = QWidget()
        lay = QVBoxLayout(inner)
        lay.setContentsMargins(0, 0, 8, 0)
        lay.setSpacing(8)
        self.checks = {}
        for name in names:
            box = QCheckBox(name.replace("&", "&&"))
            box.setChecked(name in picked)
            qconnect(box.toggled, self._on_toggled)
            lay.addWidget(box)
            self.checks[name] = box
        lay.addStretch(1)
        self._scroll.setWidget(inner)  # deletes the previous one
        self._sync_all()

    def _sync_all(self):
        self.all_check.setChecked(self.all_selected())

    def _on_toggled(self, _on):
        self._sync_all()
        self.changed.emit()

    def _on_all_clicked(self, on):
        self.select(list(self.checks) if on else [])

    def select(self, names):
        for name, box in self.checks.items():
            box.blockSignals(True)
            box.setChecked(name in names)
            box.blockSignals(False)
        self._sync_all()
        self.changed.emit()

    def all_selected(self):
        return bool(self.checks) and all(b.isChecked() for b in self.checks.values())

    def targets(self):
        return [name for name, box in self.checks.items() if box.isChecked()]

    def popup_above(self, button):
        content = self._scroll.widget().sizeHint()
        self._scroll.setFixedHeight(min(content.height() + 4, 300))
        self.setFixedWidth(max(button.width(), min(content.width() + 50, 420)))
        self.adjustSize()
        self.move(button.mapToGlobal(QPoint(0, -self.height() - 6)))
        self.show()


class CardPreview(QWidget):
    """Shows a style on the user's own cards, or on a sample without any.

    Uses the same page and scripts as Anki's reviewer, so math, audio
    buttons and scripted templates look as they do in a review.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.css = ""
        self.append = False
        self.dark = core.anki_is_night()
        self._names = None
        self._ids = []
        self._pos = 0
        self._card = None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)

        frame = QFrame()
        frame.setObjectName("preview")
        frame_lay = QVBoxLayout(frame)
        frame_lay.setContentsMargins(5, 5, 5, 5)
        self.stack = QStackedWidget()
        self.web = AnkiWebView(self)
        self.web.set_bridge_command(self._on_command, self)
        self.web.stdHtml(
            mw.reviewer.revHtml(),
            css=["css/reviewer.css"],
            js=["js/mathjax.js", "js/vendor/mathjax/tex-chtml-full.js", "js/reviewer.js"],
            context=self,
        )
        self.css_view = QPlainTextEdit()
        self.css_view.setReadOnly(True)
        mono = QFont("Consolas")
        mono.setStyleHint(QFont.StyleHint.Monospace)
        self.css_view.setFont(mono)
        self.stack.addWidget(self.web)
        self.stack.addWidget(self.css_view)
        frame_lay.addWidget(self.stack)
        lay.addWidget(frame, 1)

        nav = QHBoxLayout()
        nav.setSpacing(8)
        self.side = Segments((("front", "Front"), ("back", "Back")), "back")
        self.prev_btn = QPushButton("‹")
        self.next_btn = QPushButton("›")
        for b, tip in ((self.prev_btn, "Previous card"), (self.next_btn, "Next card")):
            b.setObjectName("icon")
            b.setAutoDefault(False)
            b.setToolTip(tip)
            b.setAccessibleName(tip)
        self.shuffle_btn = QPushButton("Shuffle")
        self.shuffle_btn.setAutoDefault(False)
        self.shuffle_btn.setToolTip("Pick another random set of your cards")
        self.info = QLabel()
        self.info.setObjectName("muted")
        self.info.setMinimumWidth(0)
        nav.addWidget(self.side)
        nav.addWidget(self.info, 1)
        nav.addWidget(self.prev_btn)
        nav.addWidget(self.next_btn)
        nav.addWidget(self.shuffle_btn)
        lay.addLayout(nav)

        qconnect(self.side.changed, lambda _k: self.render())
        qconnect(self.prev_btn.clicked, lambda: self.step(-1))
        qconnect(self.next_btn.clicked, lambda: self.step(1))
        qconnect(self.shuffle_btn.clicked, self.shuffle)

        # Holding an arrow key in the list shouldn't render every style.
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(40)
        qconnect(self._timer.timeout, self.render_now)

    def set_note_types(self, names):
        if names != self._names:
            self._names = list(names)
            self.shuffle()

    def shuffle(self):
        self._ids = core.sample_card_ids(self._names or [])
        self._pos = 0
        self.render()

    def step(self, by):
        if self._ids:
            self._pos = (self._pos + by) % len(self._ids)
            self.render()

    def render(self):
        self._timer.start()

    def _load_card(self):
        """The current card; cards that can't be shown are dropped."""
        while self._ids:
            self._pos %= len(self._ids)
            try:
                card = mw.col.get_card(self._ids[self._pos])
                out = card.render_output()
                return card, out.question_text, out.answer_text
            except Exception:
                del self._ids[self._pos]
        return None, "", ""

    def render_now(self):
        self._timer.stop()
        front = self.side.current() == "front"
        self._card, question, answer = self._load_card()
        css, ord_ = self.css, 0
        if self._card:
            ord_ = self._card.ord
            note_type = self._card.note_type()
            if not css:
                css = note_type["css"]
            else:
                css = core.combined_css(note_type["css"], css, self.append)
            text = mw.prepare_card_text_for_display(question if front else answer)
            if len(self._names) > 1:
                text = NOTE_TYPE_LABEL.format(html.escape(note_type["name"])) + text
            text = re.sub(r"\[\[type:[^\]]+\]\]",
                          '<center><input type="text" id="typeans" disabled></center>', text)
            self.info.setText(f"Your cards · {self._pos + 1} of {len(self._ids)}")
            self.info.setToolTip(f"Note type: {note_type['name']}")
        else:
            text = SAMPLE_QUESTION.format(answer="" if front else SAMPLE_ANSWER)
            self.info.setText("Sample card")
            self.info.setToolTip("The selected note types have no cards to show.")
        for b in (self.prev_btn, self.next_btn, self.shuffle_btn):
            b.setEnabled(len(self._ids) > 1)
        self.css_view.setPlainText(self.css)
        # a stray closing tag in the file must not end the <style> block
        css = re.sub(r"</(?=style)", r"<\\/", css, flags=re.IGNORECASE)
        classes = theme_manager.body_classes_for_card_ord(ord_, self.dark)
        dark = json.dumps(self.dark)
        self.web.eval(
            f"document.documentElement.classList.toggle('night-mode', {dark});"
            # the question function, as the answer one scrolls down to the answer
            f"_showQuestion({json.dumps(f'<style>{css}</style>{text}')}, '', {json.dumps(classes)});"
        )

    def _on_command(self, cmd):
        if cmd.startswith("play:") and self._card:
            play_clicked_audio(cmd, self._card)

    def cleanup(self):
        self._timer.stop()
        av_player.stop_and_clear_queue()
        self.web.cleanup()


# --------------------------------------------------------------------------
# Dialog
# --------------------------------------------------------------------------

class CardStylerDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Card Styler")
        self.setMinimumSize(920, 560)
        self.setStyleSheet(QSS % theme())
        self._config = core.read_addon_config()
        self._styles = []
        self._usage = {}      # style path -> note types using it
        self._type_count = 0
        self._selected = None  # path; survives being filtered out by a search
        self._append = False

        self.model = ItemModel(self, self._style_tip)
        self.types_model = ItemModel(self, lambda nt: nt.name)
        self.picker = TypePicker(self)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(12)
        lay.addLayout(self._build_top())
        body = QHBoxLayout()
        body.setSpacing(16)
        self._build_views()
        body.addWidget(self.types_column)
        body.addWidget(self.styles_column)
        body.addWidget(self._build_preview(), 1)
        self._body = body
        lay.addLayout(body, 1)
        rule = QFrame()
        rule.setObjectName("rule")
        lay.addWidget(rule)
        lay.addLayout(self._build_bottom())
        lay.addLayout(self._build_feedback())
        for b in self.findChildren(QPushButton):
            b.setAutoDefault(False)  # Enter in the search box must not apply

        qconnect(self.picker.changed, self._on_targets_changed)
        self.refresh()
        self.set_view(self.view_switch.current())
        restoreGeom(self, "cardStyler", default_size=(1080, 720))

    # --- building ----------------------------------------------------------

    def _build_top(self):
        row = QHBoxLayout()
        row.setSpacing(10)
        saved = self._config.get("view")
        self.view_switch = Segments(VIEWS, saved if saved in dict(VIEWS) else "gallery")
        self.view_switch.setToolTip("Choose how styles are listed")
        qconnect(self.view_switch.changed, self._on_view_chosen)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search styles")
        self.search.setClearButtonEnabled(True)
        qconnect(self.search.textChanged, self._filter)
        self.add_btn = QPushButton("+  Add style  ▾")
        self.add_btn.setToolTip("Add .css files, or find some to download")
        menu = QMenu(self.add_btn)
        qconnect(menu.addAction("Choose .css files…").triggered,
                 lambda _=False: self.add_custom_styles())
        menu.addSeparator()
        action = menu.addAction(external_icon(), "Get styles from anki-prettify-2.0")
        qconnect(action.triggered, lambda _=False: self.get_styles())
        menu.addAction(f"The .css files are in {STYLES_FOLDER}").setEnabled(False)
        self.add_btn.setMenu(menu)
        self.folder_btn = QPushButton("Open folder")
        self.folder_btn.setToolTip("Open the folder your styles are kept in")
        qconnect(self.folder_btn.clicked, self.open_styles_folder)
        row.addWidget(self.view_switch)
        row.addWidget(self.search, 1)
        row.addWidget(self.add_btn)
        row.addWidget(self.folder_btn)
        return row

    def _build_views(self):
        self.gallery = ItemList(GalleryPainter(self), tile_width=145)
        self.list = ItemList(ListPainter(self))
        self.types = ItemList(TypePainter(self))
        self.types.setModel(self.types_model)
        qconnect(self.types.selectionModel().currentChanged, self._on_type_chosen)
        for view in (self.gallery, self.list):
            view.setModel(self.model)
            view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            qconnect(view.customContextMenuRequested,
                     lambda pos, v=view: self._on_context_menu(v, pos))
        # one selection for every view
        self.selection = self.gallery.selectionModel()
        self.list.setSelectionModel(self.selection)
        qconnect(self.selection.currentChanged, self._on_style_chosen)
        self.views = QStackedWidget()
        self.views.addWidget(self.gallery)
        self.views.addWidget(self.list)
        self.types_column, _ = self._column("Note types", self.types)
        self.types_column.setFixedWidth(235)
        self.styles_column, self.styles_heading = self._column("Styles", self.views)
        self.hint = self._build_hint()
        self.styles_column.layout().addWidget(self.hint)

    def _build_hint(self):
        """Points people who only have their original stylings to some more."""
        hint = QFrame()
        hint.setObjectName("hint")
        lay = QVBoxLayout(hint)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(10)
        label = QLabel("Want more styles? Download some from anki-prettify-2.0 on GitHub, "
                       f"in the {STYLES_FOLDER} folder. Then click Add style.")
        label.setWordWrap(True)
        self.get_btn = QPushButton("Get styles")
        self.get_btn.setToolTip(f"Opens your browser: {STYLES_URL}")
        self._mark_external(self.get_btn)
        qconnect(self.get_btn.clicked, lambda: self.get_styles())
        lay.addWidget(label)
        # absolute, as the button's own layout runs right to left
        lay.addWidget(self.get_btn, 0,
                      Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignAbsolute)
        return hint

    def _column(self, heading, widget):
        column = QWidget()
        lay = QVBoxLayout(column)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        label = QLabel(heading)
        label.setObjectName("muted")
        lay.addWidget(label)
        lay.addWidget(widget, 1)
        return column, label

    def _build_preview(self):
        panel = QWidget()
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)
        head = QHBoxLayout()
        head.setSpacing(8)
        names = QVBoxLayout()
        names.setSpacing(1)
        self.title = ElidedLabel()
        self.title.setObjectName("title")
        self.used_by = ElidedLabel()
        self.used_by.setObjectName("muted")
        for label in (self.title, self.used_by):
            label.setTextFormat(Qt.TextFormat.PlainText)
            label.setMinimumWidth(1)  # long names must not widen the window
            names.addWidget(label)
        self.star_btn = QPushButton()
        self.star_btn.setObjectName("icon")
        self.star_btn.setIconSize(QSize(17, 17))
        qconnect(self.star_btn.clicked, self.toggle_favourite)
        self.more_btn = QPushButton("⋯")
        self.more_btn.setObjectName("icon")
        self.more_btn.setToolTip("Rename, duplicate or delete this style")
        self.more_btn.setAccessibleName("Manage style")
        qconnect(self.more_btn.clicked, lambda: self.style_menu().exec(
            self.more_btn.mapToGlobal(QPoint(0, self.more_btn.height() + 4))))
        self.preview = CardPreview()
        self.kind = Segments((("card", "Card"), ("css", "CSS")), "card")
        qconnect(self.kind.changed,
                 lambda k: self.preview.stack.setCurrentIndex(int(k == "css")))
        self.shade = Segments((("light", "Light"), ("dark", "Dark")),
                              "dark" if self.preview.dark else "light")
        qconnect(self.shade.changed, self._on_shade_chosen)
        head.addLayout(names, 1)
        for w in (self.star_btn, self.more_btn, self.kind, self.shade):
            head.addWidget(w)
        lay.addLayout(head)
        lay.addWidget(self.preview, 1)
        return panel

    def _build_bottom(self):
        row = QHBoxLayout()
        row.setSpacing(10)
        self.undo_btn = QPushButton("Undo last apply")
        qconnect(self.undo_btn.clicked, self.undo_last_apply)
        self.targets_btn = QPushButton()
        self.targets_btn.setToolTip("Choose which note types to restyle")
        qconnect(self.targets_btn.clicked, lambda: self.picker.popup_above(self.targets_btn))
        self.mode_btn = QPushButton()
        menu = QMenu(self.mode_btn)
        for label, append in (("Replace the current styling", False),
                              ("Add after the current styling", True)):
            action = menu.addAction(label)
            qconnect(action.triggered, lambda _=False, a=append: self.set_append(a))
        self.mode_btn.setMenu(menu)
        self.apply_btn = QPushButton()
        self.apply_btn.setObjectName("primary")
        qconnect(self.apply_btn.clicked, self.apply)
        self.warning_btn = QPushButton()
        self.warning_btn.setObjectName("warning")
        self.warning_btn.setToolTip("Click for details")
        self.warning_btn.hide()
        qconnect(self.warning_btn.clicked, self.show_warning)
        row.addWidget(self.undo_btn)
        row.addStretch(1)
        row.addWidget(self.warning_btn)
        row.addWidget(self.targets_btn)
        row.addWidget(self.mode_btn)
        row.addWidget(self.apply_btn)
        self._update_mode_button()
        return row

    def _build_feedback(self):
        row = QHBoxLayout()
        row.setSpacing(8)
        label = QLabel("Found a problem or have an idea?")
        label.setObjectName("muted")
        self.email_btn = QPushButton("Email me")
        self.email_btn.setToolTip(f"Opens your email app: {EMAIL}")
        qconnect(self.email_btn.clicked,
                 lambda: self._open_link(f"mailto:{EMAIL}?subject=Card%20Styler", EMAIL))
        self.github_btn = QPushButton("Post an issue on GitHub")
        self.github_btn.setToolTip(f"Opens your browser: {ISSUES_URL}")
        qconnect(self.github_btn.clicked, lambda: self._open_link(ISSUES_URL, ISSUES_URL))
        row.addWidget(label)
        for b in (self.email_btn, self.github_btn):
            self._mark_external(b)
            row.addWidget(b)
        row.addStretch(1)
        return row

    def _mark_external(self, button):
        button.setIcon(external_icon())
        button.setIconSize(QSize(18, 13))
        button.setLayoutDirection(Qt.LayoutDirection.RightToLeft)  # icon after the text

    def get_styles(self):
        self._open_link(STYLES_URL, STYLES_URL)

    def _open_link(self, url, address):
        if not QDesktopServices.openUrl(QUrl(url)):
            showWarning(f"Could not open it. The address is:\n\n{address}", parent=self)

    # --- what the lists show -------------------------------------------------

    def palette_of(self, style):
        return core.style_palette(core.read_style(style.path), self.preview.dark)

    def status_of(self, style, short=False):
        """(text, color) describing where a style is used."""
        used = len(self._usage.get(style.path, ()))
        if used:
            if used == self._type_count:
                return ("All" if short else "On all note types"), "ok"
            count = f"{used} of {self._type_count}"
            return (count if short else f"On {count}"), "ok"
        return ("Original" if style.original else ""), "muted"

    def _style_tip(self, style):
        used = self._usage.get(style.path)
        return style.name + ("\nUsed by: " + ", ".join(used) if used else "")

    # --- state ---------------------------------------------------------------

    def refresh(self):
        """Re-read styles and note types, keeping the current picks."""
        core.sync_current_styles()  # save originals before anything can change them
        self._styles = core.all_styles()
        self.hint.setVisible(all(s.original for s in self._styles))
        paths = {s.path for s in self._styles}
        if self._selected not in paths:
            last = self._config.get("last_style", "")
            self._selected = next((s.path for s in self._styles if s.name == last),
                                  self._styles[0].path if self._styles else None)
        self._update_usage()
        self.picker.blockSignals(True)
        self.picker.set_names([nt.name for nt in self.types_model.items])
        self.picker.blockSignals(False)
        self._filter()
        self._on_targets_changed()
        self._update_undo_button()

    def _update_usage(self):
        """Work out which style each note type uses."""
        css_by_path = {s.path: core.normalized(core.read_style(s.path)) for s in self._styles}
        self._usage, rows = {}, []
        models = core.note_types()
        self._type_count = len(models)
        for name, model in models.items():
            current = core.normalized(model.get("css"))
            style = None
            for s in self._styles:
                css = css_by_path[s.path]
                if css and core.style_is_applied(current, css):
                    self._usage.setdefault(s.path, []).append(name)
                    style = style or s
            rows.append(NoteType(name, style))
        chosen = self.current_type()
        self.types_model.set_items(rows)
        row = next((i for i, nt in enumerate(rows) if chosen and nt.name == chosen.name), 0)
        if rows:
            sel = self.types.selectionModel()
            sel.blockSignals(True)
            sel.setCurrentIndex(self.types_model.index(row),
                                QItemSelectionModel.SelectionFlag.ClearAndSelect)
            sel.blockSignals(False)

    def _filter(self, _text=None):
        query = self.search.text().strip().lower()
        self.model.set_items([s for s in self._styles if query in s.name.lower()])
        self.select_path(self._selected)
        self._update_header()

    def select_path(self, path):
        """Select a style, wherever it is listed (it may be filtered out)."""
        self._selected = path
        for row, style in enumerate(self.model.items):
            if style.path == path:
                index = self.model.index(row)
                self.selection.setCurrentIndex(
                    index, QItemSelectionModel.SelectionFlag.ClearAndSelect)
                for view in (self.gallery, self.list):
                    view.scrollTo(index)
                return

    def current_style(self):
        return next((s for s in self._styles if s.path == self._selected), None)

    def current_type(self):
        index = self.types.currentIndex()
        return index.data(ITEM) if index.isValid() else None

    def view(self):
        return self.view_switch.current()

    def targets(self):
        """The note types Apply will change."""
        if self.view() == "types":
            nt = self.current_type()
            return [nt.name] if nt else []
        return self.picker.targets()

    # --- reactions -----------------------------------------------------------

    def _on_view_chosen(self, key):
        self.set_view(key)
        self._config["view"] = key
        core.write_addon_config(self._config)

    def set_view(self, key):
        gallery, types = key == "gallery", key == "types"
        self.views.setCurrentWidget(self.gallery if gallery else self.list)
        self.types_column.setVisible(types)
        self.styles_heading.setVisible(types)
        # lists are slim columns; the gallery gets real width
        self._body.setStretch(1, 5 if gallery else 0)
        self._body.setStretch(2, 4 if gallery else 1)
        self.styles_column.setMinimumWidth(320 if gallery else 250)
        self.styles_column.setMaximumWidth(16777215 if gallery else 250)
        self.targets_btn.setVisible(key != "types")
        if key == "types":
            self._on_type_chosen()
        else:
            self._on_targets_changed()
        self.select_path(self._selected)

    def _on_type_chosen(self, *_):
        """Show the note type as it looks now, ready to try other styles."""
        nt = self.current_type()
        if nt and nt.style:
            self.select_path(nt.style.path)
            self._update_header()
        self._on_targets_changed()

    def _on_style_chosen(self, index, _previous=None):
        if index.isValid():
            self._selected = index.data(ITEM).path
            self._update_header()

    def _on_shade_chosen(self, key):
        self.preview.dark = key == "dark"
        self.preview.render()
        for view in (self.gallery, self.list, self.types):
            view.viewport().update()

    def _on_targets_changed(self):
        targets = self.targets()
        self.preview.set_note_types(targets)
        count = len(self.picker.targets())
        every = self.picker.all_selected()
        self.targets_btn.setText(
            ("All note types" if every else f"{count} note type{'s' * (count != 1)}") + "  ▾")
        if len(targets) == 1:
            name = targets[0] if len(targets[0]) <= 28 else targets[0][:27] + "…"
            self.apply_btn.setText(f"Apply to {name}".replace("&", "&&"))
        elif targets:
            self.apply_btn.setText(f"Apply to {len(targets)} note types")
        else:
            self.apply_btn.setText("Choose a note type")
        self.apply_btn.setEnabled(bool(targets and self.current_style()))
        self._update_warning()

    def set_append(self, append):
        self._append = self.preview.append = append
        self._update_mode_button()
        self._update_warning()
        self.preview.render()

    def _update_mode_button(self):
        self.mode_btn.setText(("Add after" if self._append else "Replace") + "  ▾")
        self.mode_btn.setToolTip(
            "The style is added after the note type's current styling."
            if self._append else
            "The note type's styling becomes exactly this style.")

    def _update_undo_button(self):
        history = core.load_history()
        self.undo_btn.setEnabled(bool(history))
        self.undo_btn.setToolTip(
            f"Undo applying '{history[-1]['style']}'" if history else "Nothing to undo")

    def _update_header(self):
        """Show the selected style in the header and preview."""
        style = self.current_style()
        for b in (self.star_btn, self.more_btn):
            b.setEnabled(style is not None)
        if style is None:
            self.title.setText("No styles yet")
            self.used_by.setText("Add a .css file to get started.")
            self.star_btn.setIcon(star_icon(False))
            self.preview.css = ""
        else:
            self.title.setText(style.name)
            self.title.setToolTip(style.name)
            used = self._usage.get(style.path)
            self.used_by.setText("Used by " + ", ".join(used) if used else "Not used yet")
            self.used_by.setToolTip("\n".join(used or ()))
            self.star_btn.setIcon(star_icon(style.favourite))
            tip = "Remove from favourites" if style.favourite else "Add to favourites"
            self.star_btn.setToolTip(tip)
            self.star_btn.setAccessibleName(tip)
            self.preview.css = core.read_style(style.path)
        self._update_warning()
        self.preview.render()

    # --- mismatch warning ----------------------------------------------------

    def misfits(self):
        """{"lost": [...], "unused": [...]}: targets the style may not suit."""
        found = {"lost": [], "unused": []}
        style = self.current_style()
        if style:
            css = core.read_style(style.path)
            models = core.note_types()
            for name in self.targets():
                problem = name in models and core.check_fit(models[name], css, self._append)
                if problem:
                    found[problem].append(name)
        return found

    def _update_warning(self):
        """The amber note beside Apply."""
        found = self.misfits()
        names = found["lost"] + found["unused"]
        if len(names) == 1 and len(names[0]) <= 24:
            label = names[0].replace("&", "&&")
        else:
            label = f"{len(names)} note types"
        self.warning_btn.setText(f"⚠  May not fit {label}")
        self.warning_btn.setVisible(bool(names))

    def _warning_box(self, found):
        """A message box explaining what `misfits` found, without buttons."""
        name = self.current_style().name
        parts = []
        if found["lost"]:
            parts.append(
                "Some layout may be lost on:\n"
                + "\n".join(f"  •  {n}" for n in found["lost"])
                + f"\n\nTheir current styling has rules for parts of the card that "
                f"'{name}' doesn't cover. When you apply, 'Keep their layout' adds "
                f"'{name}' after those rules instead of replacing them.")
        if found["unused"]:
            parts.append(
                "The style may only partly show on:\n"
                + "\n".join(f"  •  {n}" for n in found["unused"])
                + f"\n\n'{name}' is written for a card layout these templates "
                "don't use. Colors and fonts usually still work.")
        box = QMessageBox(self)
        box.setWindowTitle("This style may not fit")
        box.setIcon(QMessageBox.Icon.Warning)
        box.setTextFormat(Qt.TextFormat.PlainText)
        box.setText("\n\n\n".join(parts))
        return box

    def show_warning(self):
        """Details for the amber note."""
        box = self._warning_box(self.misfits())
        box.addButton("Close", QMessageBox.ButtonRole.RejectRole)
        box.exec()
        box.deleteLater()

    def confirm_misfits(self):
        """Warn before applying a style that may not fit.

        Returns the note types whose current rules should be kept, or None
        if the user would rather not apply.
        """
        found = self.misfits()
        if not any(found.values()):
            return []
        box = self._warning_box(found)
        role = QMessageBox.ButtonRole
        keep = box.addButton("Keep their layout", role.AcceptRole) if found["lost"] else None
        anyway = box.addButton("Apply anyway", role.AcceptRole)
        cancel = box.addButton("Cancel", role.RejectRole)
        box.setDefaultButton(keep or anyway)
        box.setEscapeButton(cancel)
        box.exec()
        clicked = box.clickedButton()
        box.deleteLater()
        if keep is not None and clicked is keep:
            return found["lost"]
        return [] if clicked is anyway else None

    # --- managing styles -------------------------------------------------------

    def _on_context_menu(self, view, pos):
        index = view.indexAt(pos)
        if index.isValid():
            self.select_path(index.data(ITEM).path)
            self.style_menu().exec(view.viewport().mapToGlobal(pos))

    def style_menu(self):
        style = self.current_style()
        menu = QMenu(self)
        menu.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        for label, slot in (
            ("Remove from favourites" if style.favourite else "Add to favourites",
             self.toggle_favourite),
            (None, None),
            ("Rename…", self.rename_style),
            ("Duplicate", self.duplicate_style),
            (None, None),
            ("Delete…", self.delete_style),
        ):
            if label is None:
                menu.addSeparator()
            else:
                qconnect(menu.addAction(label).triggered, lambda _=False, s=slot: s())
        return menu

    def _change(self, change):
        """Run a file operation, then refresh. It may return a path to select."""
        try:
            path = change()
        except (OSError, ValueError) as e:
            showWarning(str(e), parent=self)
            return False
        if path:
            self._selected = path
        self.refresh()
        return True

    def toggle_favourite(self):
        style = self.current_style()
        if style:
            self._change(lambda: core.set_favourite(style.filename, not style.favourite))

    def rename_style(self):
        style = self.current_style()
        if not style:
            return
        name, ok = getText("New name for this style:", parent=self,
                           default=style.name, title="Rename style")
        if ok and name.strip() != style.name:
            self._change(lambda: core.rename_style(style, name))

    def duplicate_style(self):
        style = self.current_style()
        if style:
            self._change(lambda: core.duplicate_style(style))

    def delete_style(self):
        style = self.current_style()
        if not style:
            return
        msg = f"Move '{style.name}' to the recycle bin?"
        if style.original:
            msg += ("\n\nThis is the backup of your original styling. "
                    "Card Styler will not save it again.")
        used = self._usage.get(style.path)
        if used:
            msg += f"\n\n{len(used)} note type(s) use it. Your cards will keep their look."
        if askUser(msg, parent=self, defaultno=True, title="Delete style"):
            self._change(lambda: core.delete_style(style))

    def add_custom_styles(self):
        """Add one or more files; one that can't be used doesn't stop the rest."""
        paths, _ = QFileDialog.getOpenFileNames(self, "Add styles", "", "Stylesheets (*.css)")
        if not paths:
            return
        added, problems = [], []
        for path in paths:
            try:
                added.append(core.add_style(path))
            except (OSError, ValueError) as e:
                problems.append(f"{os.path.basename(path)}: {e}")
        if added:
            self._selected = added[0]
            self.search.clear()
            self.refresh()
            tooltip(f"Added {len(added)} style{'s' * (len(added) != 1)}.", parent=self)
        if problems:
            showWarning("Could not add:\n\n" + "\n".join(problems), parent=self)

    def open_styles_folder(self):
        d = core.custom_style_dir()
        if d:
            QDesktopServices.openUrl(QUrl.fromLocalFile(d))

    # --- apply / undo ------------------------------------------------------------

    def apply(self):
        style, targets = self.current_style(), self.targets()
        if not style or not targets:
            return
        css = core.read_style(style.path)
        if not css.strip():
            showWarning("That style file is empty.", parent=self)
            return
        keep = self.confirm_misfits()
        if keep is None:
            return
        try:
            count = core.apply_style(style.name, css, targets, self._append, keep)
        except Exception as e:
            showWarning(f"Could not apply the style:\n\n{e}", parent=self)
            self.refresh()
            return
        self._config["last_style"] = style.name
        core.write_addon_config(self._config)
        self._after_change()
        name = html.escape(style.name)
        tooltip(f"Applied {name} to {count} note type{'s' * (count != 1)}." if count
                else f"{name} is already on the selected note types.", parent=self)

    def undo_last_apply(self):
        try:
            result = core.undo_last()
        except Exception as e:
            showWarning(f"Could not finish undoing:\n\n{e}", parent=self)
            self.refresh()
            return
        self._after_change()
        if result is None:
            return
        name, count, edited = result
        name = html.escape(name)
        if count:
            msg = f"Undid {name} on {count} note type{'s' * (count != 1)}."
        elif edited:
            msg = f"Nothing was changed for {name}."
        else:
            msg = f"{name} had already been undone."
        if edited:
            msg += "<br>Left alone, edited since: " + html.escape(", ".join(edited))
        tooltip(msg, parent=self)

    def _after_change(self):
        """Note types changed: update everything that shows their styling."""
        self._update_usage()
        self._update_undo_button()
        self._update_header()
        for view in (self.gallery, self.list):
            view.viewport().update()

    def done(self, result):
        saveGeom(self, "cardStyler")
        self.preview.cleanup()
        super().done(result)
