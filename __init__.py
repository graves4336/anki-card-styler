# -*- coding: utf-8 -*-
"""
Card Styler — an Anki add-on for picking and applying card styling.

core.py    styles, backups, applying and undoing
dialog.py  the window

Styles are .css files kept next to the collection. The styling each note
type has when the add-on first sees it is saved there too, so the original
looks stay available. Image Occlusion note types are never restyled.
"""

from aqt import mw
from aqt.qt import QAction
from aqt.utils import qconnect, showWarning


def open_dialog():
    if mw.col is None:
        showWarning("Open a collection first.")
        return
    from .dialog import CardStylerDialog

    try:
        dlg = CardStylerDialog(mw)
    except Exception as e:
        # Show ONE readable error instead of letting it crash or spam.
        showWarning(f"Could not open Card Styler:\n\n{e}")
        return
    try:
        dlg.exec()
    finally:
        dlg.deleteLater()  # otherwise each opening leaks a web view


action = QAction("Card Styler…", mw)
qconnect(action.triggered, open_dialog)
mw.form.menuTools.addAction(action)
