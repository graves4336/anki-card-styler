# Dev-only: renders the dialog offscreen and saves PNGs for visual inspection.
# Not shipped. Reuses the smoke test's fake-Anki harness.
import os
import smoke_test as st  # runs the smoke tests, then exposes stubs

from PyQt6.QtGui import QPalette, QColor, QFont

app = st.app

# fake a realistic set of styles next to the fake collection
cdir = st.addon.custom_style_dir()
for name in ["ayu", "dracula", "github", "gruvbox", "material",
             "minimal", "night-owl", "nord", "one"]:
    with open(os.path.join(cdir, f"{name}.css"), "w") as f:
        f.write(".card { background-color: #fff; color: #333; }\n"
                ".card.night_mode { background-color: #1a1a1a; color: #c9d1d9; }")
st.dlg.refresh()

def dark_palette():
    p = app.palette()
    c = QColor
    pairs = {
        "Window": (32, 32, 35), "WindowBase": None,
        "Base": (26, 26, 29), "Text": (213, 213, 213),
        "WindowText": (213, 213, 213), "Button": (43, 43, 47),
        "ButtonText": (213, 213, 213), "Highlight": (59, 130, 246),
        "HighlightedText": (240, 240, 240),
    }
    roles = {
        "Window": QPalette.ColorRole.Window,
        "Base": QPalette.ColorRole.Base,
        "Text": QPalette.ColorRole.Text,
        "WindowText": QPalette.ColorRole.WindowText,
        "Button": QPalette.ColorRole.Button,
        "ButtonText": QPalette.ColorRole.ButtonText,
        "Highlight": QPalette.ColorRole.Highlight,
        "HighlightedText": QPalette.ColorRole.HighlightedText,
    }
    for k, role in roles.items():
        rgb = pairs[k]
        p.setColor(role, c(rgb[0], rgb[1], rgb[2]))
    return p

def light_palette():
    p = app.palette()
    c = QColor
    roles = {
        "Window": QPalette.ColorRole.Window,
        "Base": QPalette.ColorRole.Base,
        "Text": QPalette.ColorRole.Text,
        "WindowText": QPalette.ColorRole.WindowText,
        "Button": QPalette.ColorRole.Button,
        "ButtonText": QPalette.ColorRole.ButtonText,
        "Highlight": QPalette.ColorRole.Highlight,
        "HighlightedText": QPalette.ColorRole.HighlightedText,
    }
    vals = {"Window": (239, 240, 241), "Base": (255, 255, 255),
            "Text": (25, 25, 25), "WindowText": (25, 25, 25),
            "Button": (245, 245, 246), "ButtonText": (25, 25, 25),
            "Highlight": (59, 130, 246), "HighlightedText": (255, 255, 255)}
    for k, role in roles.items():
        rgb = vals[k]
        p.setColor(role, c(rgb[0], rgb[1], rgb[2]))
    return p

# dark theme, night-mode preview (default), style selected
st.mw.night_mode = True
dlg = st.addon.CardStylerDialog(st.mw)
app.setPalette(dark_palette())
dlg.resize(820, 560)
dlg.style_list.select_row(0)
dlg.grab().save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "shot_dark.png"))
print("saved shot_dark.png")

# light theme, light preview
st.mw.night_mode = False
dlg2 = st.addon.CardStylerDialog(st.mw)
app.setPalette(light_palette())
dlg2.resize(820, 560)
dlg2.style_list.select_row(2)
dlg2.grab().save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "shot_light.png"))
print("saved shot_light.png")