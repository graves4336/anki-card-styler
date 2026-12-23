# Headless smoke test for the Card Styler add-on (not shipped).
# Runs the real add-on code against fake Anki objects, offscreen.
import os
import sys
import types

os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, r"C:\Users\onion\AppData\Local\Programs\Anki\app_packages")

from PyQt6 import QtCore, QtGui, QtWidgets
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import QWebEngineUrlSchemeHandler

from PyQt6.QtWidgets import QApplication
app = QApplication([])  # must exist before any widget is created

# ---- fake aqt modules ----------------------------------------------------
aqt = types.ModuleType("aqt")

class FakeModels:
    def __init__(self):
        self._models = {
            "Basic": {"css": ".card { background-color: #fff; }"},
            "Basic 2": {"css": ".card { background-color: #fff; }"},  # same styling
            "Image Occlusion: Basic": {"css": ".card { color: red; }"},
        }
    def all_names(self):
        return list(self._models.keys())
    def by_name(self, name):
        return self._models.get(name)
    def save(self, model):
        pass

import tempfile
class FakeCol:
    path = os.path.join(tempfile.mkdtemp(), "collection.anki2")
    models = FakeModels()

class FakeAddonManager:
    def getConfig(self, name):
        return {"last_style": ""}
    def writeConfig(self, name, cfg):
        pass

class FakeMenu:
    def addAction(self, action):
        print("menu action added:", action.text())

class FakeMw(QtWidgets.QWidget):  # real Anki mw is a QObject, so must the fake
    def __init__(self):
        super().__init__()
        self.col = FakeCol()
        self.addonManager = FakeAddonManager()
        self.form = types.SimpleNamespace(menuTools=FakeMenu())
        self.night_mode = True  # preview should default to dark in this fake

mw = FakeMw()
aqt.mw = mw

utils = types.ModuleType("aqt.utils")
def qconnect(signal, slot):
    signal.connect(slot)
def showInfo(msg, *a, **k):
    print("showInfo:", msg.replace("\n", " | "))
def showWarning(msg, *a, **k):
    print("showWarning:", msg.replace("\n", " | "))
utils.qconnect = qconnect
utils.showInfo = showInfo
utils.showWarning = showWarning
aqt.utils = utils

qtmod = types.ModuleType("aqt.qt")
for src in (QtCore, QtGui, QtWidgets):
    for name in dir(src):
        setattr(qtmod, name, getattr(src, name))
qtmod.QWebEngineView = QWebEngineView
aqt.qt = qtmod
sys.modules["aqt"] = aqt
sys.modules["aqt.utils"] = utils
sys.modules["aqt.qt"] = qtmod

# ---- import the add-on ---------------------------------------------------
import importlib.util
spec = importlib.util.spec_from_file_location(
    "anki_card_styler",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "__init__.py"),
)
addon = importlib.util.module_from_spec(spec)
spec.loader.exec_module(addon)
print("add-on module imported OK")

# ---- exercise the dialog --------------------------------------------------

# --- isolate: paint the badge list widget alone ---------------------------
plain = QtWidgets.QListWidget()
plain.addItem("control")
pix = plain.grab()
print("plain list painted OK (control)")

cdir = addon.custom_style_dir()  # temp dir next to the fake collection
lst = addon.StyledStyleList()
fired = []
lst.selectionChanged.connect(lambda: fired.append(True))
lst.set_styles([("alpha", os.path.join(cdir, "a.css"), "custom"),
                ("beta", os.path.join(cdir, "b.css"), "original"),
                ("gamma", os.path.join(cdir, "g.css"), "custom")])
lst.select_row(1)
print("row selected, signal fired:", len(fired) > 0)

# simulate a real mouse click on a row (catches click-wiring bugs)
from PyQt6.QtTest import QTest
from PyQt6.QtCore import Qt
QTest.mouseClick(lst._rows[2], Qt.MouseButton.LeftButton)
print("click on row 2 -> current index:", lst.current_index())
assert lst.current_index() == 2, "row click did not select row 2"
lst.mark_applied_many({os.path.join(cdir, "b.css"): (1, ["beta"])}, 1)
pix = lst.grab()
print("style list painted OK")
print("path_at(1):", lst.path_at(1), "| current:", lst.current_index())

# The offscreen test harness can't handle a real QWebEngineView (hiding it
# aborts the process); its setHtml path was verified separately and works.
# Use a plain widget as the render view for the remaining flows.
addon.QWebEngineView = QtWidgets.QTextEdit
dlg = addon.CardStylerDialog(mw)
print("dialog constructed OK")

# image occlusion must be excluded from the note type list and from targets
nt_names = dlg.nt_list.note_type_names()
assert "Image Occlusion: Basic" not in nt_names, "IO note type leaked into picker"
assert "Image Occlusion: Basic" not in dlg.target_note_types(), "IO note type in all-targets"
print("image occlusion excluded OK")

# default state: 'All note types' checked -> targets everything (minus IO)
assert dlg.nt_list._all_check.isChecked(), "All note types should default to on"
assert dlg.target_note_types() == ["Basic", "Basic 2"], dlg.target_note_types()
print("all-note-types default OK")

# Basic + Basic 2 share styling -> exactly ONE captured custom style
styles_now = addon.all_styles()
assert len(styles_now) == 1, f"dedupe failed: {styles_now}"
print("dedupe of identical stylings OK:", styles_now[0][0])

# captured styles are tracked as 'original' in the manifest
assert styles_now[0][2] == "original", f"missing original tag: {styles_now}"
assert addon.load_originals(), "originals manifest empty"
print("original manifest OK:", addon.load_originals())

# force painting (exercises StyledStyleList.paintEvent)
pix = dlg.grab()
print("dialog painted OK")

# exercise preview paths
print("render_view type:", type(dlg.render_view).__name__)
# preview defaults to the user's Anki night-mode setting (fake: night_mode=True)
assert dlg.dark_btn.isChecked(), "preview should default to dark when Anki is in night mode"
assert dlg.dark_btn.text() == "Night mode", "dark label wrong"
print("night-mode default OK")
# dark sample sits on a dark page background
html_dark = addon.build_sample_html(".card{}", dark=True)
assert "night_mode" in html_dark and "#111111" in html_dark, "dark page bg missing"
html_light = addon.build_sample_html(".card{}", dark=False)
assert "#111111" not in html_light, "light sample got dark bg"
print("dark/light sample html OK")
dlg.dark_btn.setChecked(False)
print("back to light, label:", dlg.dark_btn.text())
assert dlg.dark_btn.text() == "Light mode", "light label wrong"
dlg.dark_btn.setChecked(True)

print("toggling css view...")
dlg.css_btn.setChecked(True)
print("css toggled OK")
print("dark/css toggles OK")

# add a fake custom style file and refresh
cdir = addon.custom_style_dir()
with open(os.path.join(cdir, "zz_custom.css"), "w") as f:
    f.write(".card { color: red; }")
# backfill case: a style captured by an older version (pre-manifest) named
# exactly like a note type's capture pattern must get the original tag
with open(os.path.join(cdir, "Basic 2 styling.css"), "w") as f:
    f.write(".card { color: blue; }")
dlg.refresh()
print("refresh with custom style OK")
pix = dlg.grab()
print("repainted OK")

# originals sort to the top, customs after; original chip visible, applied hidden
ordered = dlg._styles
sources = [s[2] for s in ordered]
assert sources[0] == "original", f"original not first: {ordered}"
assert sources[-1] == "custom", f"custom not last: {ordered}"
assert sources.count("original") == 2, f"backfill missed: {ordered}"
assert ordered[0][0].startswith("Basic"), "original should be the captured style"
row_orig = dlg.style_list._rows[0]
assert not row_orig._chip_original.isHidden(), "original chip hidden on original row"
row_custom = dlg.style_list._rows[-1]
assert row_custom._chip_original.isHidden(), "custom row shows original chip"
print("sorting + badges + backfill OK:", sources)

# multi-select: ticking one box turns 'All note types' off and targets just it
dlg.nt_list._checks["Basic"].setChecked(True)
assert not dlg.nt_list._all_check.isChecked(), "All should turn off on individual pick"
assert dlg.target_note_types() == ["Basic"], dlg.target_note_types()
print("multi-select OK")

# counted badge: style on 1 of the 2 targeted note types shows 'applied 1/2'
mw.col.models._models["Basic"]["css"] = ".card { color: green; }"
dlg.nt_list.select(["Basic", "Basic 2"])
assert dlg.target_note_types() == ["Basic", "Basic 2"], dlg.target_note_types()
dlg.update_applied_badges()
idx = next(i for i, (n, _p, _s) in enumerate(dlg._styles) if n == "Basic styling")
row0 = dlg.style_list._rows[idx]  # matches Basic 2 only (Basic is now green)
assert not row0._chip_applied.isHidden(), "applied badge missing"
assert row0._chip_applied.text() == "applied 1/2", row0._chip_applied.text()
assert dlg.style_list.applied_names(idx) == ["Basic 2"], dlg.style_list.applied_names(idx)
print("counted applied badge OK:", row0._chip_applied.text())

# apply flow (single type via checkbox selection)
dlg.nt_list.select(["Basic"])
dlg.style_list.select_by_name("Basic styling")
dlg.apply()
print("apply flow OK")
pix = dlg.grab()
print("repainted after apply OK")

dlg.undo_last_apply()
print("undo flow OK")

print("ALL SMOKE TESTS PASSED")