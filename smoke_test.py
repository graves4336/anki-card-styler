# Headless smoke test for the Card Styler add-on (not shipped).
# Runs the real add-on code offscreen: real temporary collection, fake main window.
import importlib.util
import os
import sys
import tempfile
import types

os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, os.path.expandvars(r"%LOCALAPPDATA%\Programs\Anki\app_packages"))

from PyQt6 import QtCore, QtGui, QtWidgets
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from anki.collection import Collection

app = QtWidgets.QApplication([])

# ---- a real Anki collection in a temp folder (never the user's own) --------
col = Collection(os.path.join(tempfile.mkdtemp(), "collection.anki2"))
WHITE = ".card { background-color: #fff; }"


def css_of(name):
    return col.models.by_name(name)["css"]


def set_css(name, css):
    m = dict(col.models.by_name(name))
    m["css"] = css
    col.models.update_dict(m)


def add_note(note_type, front):
    note = col.new_note(col.models.by_name(note_type))
    note.fields[0] = front
    col.add_note(note, 1)


for nt in col.models.all_names_and_ids():
    if nt.name not in ("Basic", "Basic (and reversed card)", "Image Occlusion"):
        col.models.remove(nt.id)
for old, new in (("Basic (and reversed card)", "Basic 2"), ("Image Occlusion", "Bildverdeckung")):
    m = col.models.by_name(old)
    m["name"] = new  # a renamed IO type must still be recognised
    col.models.update_dict(m)
for nt in ("Basic", "Basic 2"):
    set_css(nt, WHITE)

# ---- fake aqt ---------------------------------------------------------------
config = {}
messages = []


class FakeMw(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()
        self.col = col
        self.addonManager = types.SimpleNamespace(
            getConfig=lambda name: dict(config),
            writeConfig=lambda name, data: config.update(data))
        self.form = types.SimpleNamespace(menuTools=QtWidgets.QMenu())
        self.reviewer = types.SimpleNamespace(revHtml=lambda: "")
        self.resets = 0

    def reset(self):
        self.resets += 1

    def prepare_card_text_for_display(self, text):
        return text


class FakeWeb(QtWidgets.QWidget):
    last = ""

    def set_bridge_command(self, func, context):
        pass

    def stdHtml(self, *a, **k):
        pass

    def eval(self, js):
        self.last = js

    def cleanup(self):
        pass


def module(name, **attrs):
    m = types.ModuleType(name)
    vars(m).update(attrs)
    sys.modules[name] = m
    return m


theme_manager = types.SimpleNamespace(
    night_mode=True,
    body_classes_for_card_ord=lambda n, dark: f"card card{n + 1}" + " nightMode night_mode" * dark)
mw = FakeMw()
module("aqt", mw=mw)
module("aqt.theme", theme_manager=theme_manager)
module("aqt.webview", AnkiWebView=FakeWeb)
module("aqt.sound", play_clicked_audio=None,
       av_player=types.SimpleNamespace(stop_and_clear_queue=lambda: None))
utils = module(
    "aqt.utils",
    qconnect=lambda signal, slot: signal.connect(slot),
    showWarning=lambda msg, **k: messages.append(msg),
    tooltip=lambda msg, **k: messages.append(msg),
    askUser=lambda msg, **k: True,
    getText=None,
    saveGeom=lambda *a: None,
    restoreGeom=lambda w, key, default_size: w.resize(*default_size))
qt = module("aqt.qt")
for src in (QtCore, QtGui, QtWidgets):
    for name in dir(src):
        setattr(qt, name, getattr(src, name))

# ---- import the add-on --------------------------------------------------------
here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "anki_card_styler", os.path.join(here, "__init__.py"), submodule_search_locations=[here])
addon = importlib.util.module_from_spec(spec)
sys.modules["anki_card_styler"] = addon
spec.loader.exec_module(addon)
from anki_card_styler import core, dialog

core.send2trash = os.remove  # don't fill the real recycle bin
cdir = core.custom_style_dir()


def write(name, css):
    with open(os.path.join(cdir, name), "w", encoding="utf-8") as f:
        f.write(css)


def names():
    return [s.name for s in core.all_styles()]


def pick(name):
    dlg.select_path(next(s.path for s in dlg._styles if s.name == name))
    dlg._update_header()


def run():
    global dlg
    # upgrading: a style captured before the manifest existed is recognised
    write("Basic 2 styling.css", ".card { color: blue; }")
    dlg = dialog.CardStylerDialog(mw)
    assert names() == ["Basic 2 styling", "Basic styling"], names()
    assert all(s.original for s in core.all_styles())
    assert dlg.targets() == ["Basic", "Basic 2"], "IO type leaked, or not all by default"
    assert not dlg.hint.isHidden(), "only originals: should say where to get styles"
    print("originals + targets OK")

    # ---- views ----
    write("nord.css", ".card { background-color: #ececec; --card-bg: #fff; }"
                      ".card.night_mode { background-color: #242933; --card-bg: #2e3440;"
                      " --cloze-fg: #88c0d0 }")
    write("zebra.css", ".card { color: red; }")
    dlg.refresh()
    assert dlg.hint.isHidden()
    for key, _label in dialog.VIEWS:
        dlg.view_switch.choose(key)
        dlg.show()
        app.processEvents()
        assert not dlg.grab().isNull() and config.get("view", "gallery") == key
    assert len(dlg.targets()) == 1 and dlg.types.isVisible() and dlg.list.isVisible() and not dlg.targets_btn.isVisible()
    second = dlg.types.visualRect(dlg.types_model.index(1)).center()
    QTest.mouseClick(dlg.types.viewport(), Qt.MouseButton.LeftButton, pos=second)
    assert dlg.targets() == ["Basic 2"] and dlg.apply_btn.text() == "Apply to Basic 2"
    dlg.view_switch.choose("gallery")
    app.processEvents()
    row = names().index("zebra")
    spot = dlg.gallery.visualRect(dlg.model.index(row)).center()
    QTest.mouseClick(dlg.gallery.viewport(), Qt.MouseButton.LeftButton, pos=spot)
    assert dlg.current_style().name == "zebra"
    assert dlg.list.currentIndex().data() == "zebra", "views don't share the selection"
    assert dlg.targets() == ["Basic", "Basic 2"]
    # a view saved by an earlier version that no longer exists
    config["view"] = "list"
    other = dialog.CardStylerDialog(mw)
    assert other.view() == "gallery"
    other.done(0)
    print("view switching OK")

    opened = []
    dialog.QDesktopServices = types.SimpleNamespace(
        openUrl=lambda url: opened.append(url.toString()) or len(opened) < 5)
    dlg.email_btn.click()
    dlg.github_btn.click()
    assert opened[0].startswith("mailto:graves4336@fastmail.com") and opened[1] == dialog.ISSUES_URL
    dlg.get_btn.click()
    dlg.add_btn.menu().actions()[2].trigger()
    assert opened[2:] == [dialog.STYLES_URL] * 2
    dlg.email_btn.click()  # no mail app: show the address instead
    assert dialog.EMAIL in messages[-1]
    print("feedback buttons OK")

    # searching hides rows without losing the selected style
    dlg.search.setText("NOR")
    assert [s.name for s in dlg.model.items] == ["nord"]
    assert dlg.current_style().name == "zebra"
    dlg.search.clear()
    assert dlg.list.currentIndex().data() == "zebra"
    print("search OK")

    # ---- preview ----
    pv = dlg.preview
    pv.render_now()
    assert "capital of" in pv.web.last and pv.info.text() == "Sample card"
    assert "nightMode" in pv.web.last and "color: red" in pv.web.last
    for i in range(3):
        add_note("Basic", f"my question {i}")
    pv.shuffle()
    pv.render_now()
    assert "my question" in pv.web.last and pv.info.text() == "Your cards · 1 of 3"
    assert ">Basic</span>" in pv.web.last, "note type isn't named with several selected"
    before = pv.web.last
    pv.next_btn.click()
    pv.render_now()
    assert pv.web.last != before and "2 of 3" in pv.info.text()
    dlg.picker.select(["Basic 2"])
    pv.render_now()
    assert pv.info.text() == "Sample card", "should fall back when a type has no cards"
    dlg.picker.select(["Basic", "Basic 2"])
    dlg.picker.select(["Basic"])
    pv.render_now()
    assert "my question" in pv.web.last and ">Basic</span>" not in pv.web.last
    dlg.picker.select(["Basic", "Basic 2"])
    ids = list(pv._ids)
    col.remove_notes([col.get_card(ids[0]).nid])  # a card deleted meanwhile is skipped
    pv.render_now()
    assert "of 2" in pv.info.text()
    dlg.shade.choose("light")
    pv.render_now()
    assert "nightMode" not in pv.web.last
    dlg.set_append(True)
    pv.render_now()
    assert "#fff" in pv.web.last and "color: red" in pv.web.last
    dlg.set_append(False)
    assert core.style_palette(core.read_style(os.path.join(cdir, "nord.css")), True) == {
        "page": (36, 41, 51), "card": (46, 52, 64), "text": (235, 235, 235),
        "a": (136, 192, 208), "b": (235, 235, 235)}
    print("preview OK")

    # ---- managing styles ----
    pick("zebra")
    dlg.toggle_favourite()
    assert names()[0] == "zebra" and core.all_styles()[0].favourite
    dialog.getText = lambda *a, **k: ("Zebra: two", 1)
    dlg.rename_style()
    assert names()[0] == "Zebra_ two" and core.all_styles()[0].favourite, "rename lost the star"
    assert dlg.current_style().name == "Zebra_ two"
    dialog.getText = lambda *a, **k: ("nord", 1)
    dlg.rename_style()
    assert "already" in messages[-1] and "Zebra_ two" in names()
    dlg.duplicate_style()
    assert dlg.current_style().name == "Zebra_ two copy" and not dlg.current_style().favourite
    dlg.delete_style()
    assert "Zebra_ two copy" not in names() and dlg.current_style()
    pick("Basic 2 styling")
    dialog.getText = lambda *a, **k: ("My look", 1)
    dlg.rename_style()
    assert next(s for s in core.all_styles() if s.name == "My look").original
    assert "Basic 2 styling" not in names(), "a renamed original was captured again"
    assert len(dlg.style_menu().actions()) == 6
    print("favourite, rename, duplicate, delete OK")

    # ---- apply / undo ----
    set_css("Basic", ".card { color: green; }")
    dlg.refresh()
    usage = dlg._usage[next(s.path for s in dlg._styles if s.name == "Basic styling")]
    assert usage == ["Basic 2"]
    dlg.picker.select(["Basic"])
    pick("Basic styling")
    dlg.apply()
    assert css_of("Basic") == WHITE and css_of("Basic 2") == WHITE and mw.resets == 1
    dlg.apply()  # again: changes nothing and must not eat the undo step
    assert len(core.load_history()) == 1
    # undo covers the note types of the last apply, whatever is ticked now
    dlg.picker.select(["Basic 2"])
    dlg.undo_last_apply()
    assert css_of("Basic") == ".card { color: green; }"
    assert not dlg.undo_btn.isEnabled()

    # several applies undo one at a time, newest first
    dlg.picker.select(["Basic", "Basic 2"])
    start = css_of("Basic"), css_of("Basic 2")
    pick("nord")
    dlg.apply()
    mid = css_of("Basic")
    dlg.set_append(True)
    pick("My look")
    dlg.apply()
    assert core.SEPARATOR in css_of("Basic")
    assert dlg.status_of(dlg.current_style())[0] == "On all note types"
    count = len(names())
    dlg.refresh()
    assert len(names()) == count, "applied styling captured as an original"
    dlg.undo_last_apply()
    assert css_of("Basic") == mid
    dlg.undo_last_apply()
    assert (css_of("Basic"), css_of("Basic 2")) == start

    # styling edited after an apply survives undo; Anki's own undo works too
    dlg.set_append(False)
    pick("nord")
    dlg.apply()
    col.undo()
    assert (css_of("Basic"), css_of("Basic 2")) == start, "not a single Anki undo entry"
    dlg.undo_last_apply()
    assert "already been undone" in messages[-1]
    dlg.apply()
    set_css("Basic", "/* mine */")
    dlg.undo_last_apply()
    assert css_of("Basic") == "/* mine */" and css_of("Basic 2") == start[1]

    # nothing changes when the backup can't be written
    real = core.save_history

    def broken(_history):
        raise OSError("disk full")
    core.save_history = broken
    dlg.apply()
    core.save_history = real
    assert css_of("Basic") == "/* mine */" and "disk full" in messages[-1]

    # undo data from older versions still loads
    core.write_json(core.backups_path(), {
        "Basic": {"css": "old", "style": "x", "when": "2026-01-01T00:00:00"}})
    dlg.undo_last_apply()
    assert css_of("Basic") == "old"
    print("apply + undo OK")

    # ---- mismatch warning ----
    theme_css = ".card { color: red } .box { margin: 0 } .cloze { color: blue }"
    plain = {"css": WHITE, "tmpls": [{"qfmt": "{{F}}", "afmt": "<hr id=answer>box"}]}
    boxed = {"css": WHITE, "tmpls": [{"qfmt": '<div class="box big">{{F}}</div>', "afmt": ""}]}
    fit = core.check_fit
    assert fit(plain, theme_css) == fit(plain, theme_css, True) == "unused"
    assert fit(boxed, theme_css) is None
    assert fit(plain, ".card { color: red } .night_mode img { width: 1px }") is None
    # rules of its own would go, including for names only a script uses
    own = {"css": theme_css + " .pick { color: red } @media print { .big { margin: 0 } }",
           "tmpls": [{"qfmt": '<div class="box">x</div><script>el.className = "pick";</script>',
                      "afmt": ""}]}
    assert fit(own, theme_css) == "lost" and fit(own, theme_css, True) is None
    own["css"] = theme_css + " .leftover { color: red }"
    assert fit(own, theme_css) is None, "warned about rules the template never uses"
    own["css"] = theme_css
    assert fit(own, theme_css) is None, "warned about a style that is already on"

    m = col.models.by_name("Basic")
    m["css"] = WHITE + ".mine { color: red }"
    m["tmpls"][0]["qfmt"] = '<p class="mine">{{Front}}</p>'
    col.models.update_dict(m)
    write("boxy.css", theme_css)
    dlg.refresh()
    pick("boxy")
    assert dlg.misfits() == {"lost": ["Basic"], "unused": ["Basic 2"]}
    asked = []

    def click(label):
        def fake_exec(box):
            asked.append(box.text())
            next(b for b in box.buttons() if b.text() == label).click()
        dialog.QMessageBox.exec = fake_exec

    before = css_of("Basic"), css_of("Basic 2"), len(core.load_history())
    assert not dlg.warning_btn.isHidden() and "2 note types" in dlg.warning_btn.text()
    click("Close")
    dlg.warning_btn.click()
    assert "Basic 2" in asked.pop()
    click("Cancel")
    dlg.apply()
    assert len(asked) == 1 and "Basic 2" in asked[0]
    assert (css_of("Basic"), css_of("Basic 2"), len(core.load_history())) == before
    # keeping the layout only affects the note types that would lose theirs
    click("Keep their layout")
    dlg.apply()
    assert ".mine" in css_of("Basic") and css_of("Basic 2") == theme_css
    dlg.undo_last_apply()
    assert (css_of("Basic"), css_of("Basic 2")) == before[:2], "not one undo step"
    click("Apply anyway")
    dlg.apply()
    assert css_of("Basic") == css_of("Basic 2") == theme_css
    dlg.undo_last_apply()
    pick("nord")
    dlg.picker.select(["Basic 2"])
    assert dlg.warning_btn.isHidden()
    asked.clear()
    dlg.apply()
    assert not asked, "nord has no layout rules, so nothing to warn about"
    dlg.undo_last_apply()
    print("mismatch warning OK")

    # ---- files ----
    # adding never overwrites a style with the same name; odd encodings are fine
    src = os.path.join(tempfile.mkdtemp(), "Basic styling.css")
    with open(src, "wb") as f:
        f.write(".card::after { content: '\u00e9'; }".encode("cp1252"))
    chosen = [src]
    dialog.QFileDialog = types.SimpleNamespace(getOpenFileNames=lambda *a: (chosen, ""))
    kept = core.read_style(os.path.join(cdir, "Basic styling.css"))
    dlg.add_custom_styles()
    assert core.read_style(os.path.join(cdir, "Basic styling.css")) == kept
    assert dlg.current_style().name == "Basic styling (2)"
    assert "\u00e9" in core.read_style(dlg.current_style().path)
    # several at once: a bad file is reported, the others are still added
    chosen = []
    for name, css in (("one.css", ".card { top: 1px }"), ("empty.css", " "),
                      ("two.css", ".card { top: 2px }")):
        chosen.append(os.path.join(os.path.dirname(src), name))
        with open(chosen[-1], "w") as f:
            f.write(css)
    dlg.add_custom_styles()
    assert {"one", "two"} <= set(names()) and "empty" not in names()
    assert dlg.current_style().name == "one"
    assert "Added 2 styles" in messages[-2] and "empty.css" in messages[-1]
    count = len(names())
    chosen = []  # cancelled
    dlg.add_custom_styles()
    assert len(names()) == count
    # a short style isn't "applied" just because the CSS ends the same way
    assert not core.style_is_applied("a {} .card {}", ".card {}")
    # a note type whose name isn't a valid file name still gets captured
    m = col.models.new("What*?")
    col.models.add_field(m, col.models.new_field("F"))
    tm = col.models.new_template("T")
    tm["qfmt"], tm["afmt"] = "{{F}}", "x"
    col.models.add_template(m, tm)
    m["css"] = "/* odd name */"
    col.models.add(m)
    dlg.refresh()
    assert "What__ styling.css" in core.load_originals()
    print("files OK")

    # ---- no styles at all ----
    for s in core.all_styles():
        os.remove(s.path)
    dlg.refresh()
    dlg.preview.render_now()
    assert not dlg.hint.isHidden()
    assert dlg.current_style() is None and not dlg.apply_btn.isEnabled()
    dlg.done(0)
    print("ALL SMOKE TESTS PASSED")


if __name__ == "__main__":
    # PyQt turns errors inside slots into aborts; report them as failures
    sys.excepthook = lambda *e: (sys.__excepthook__(*e), os._exit(1))
    run()
