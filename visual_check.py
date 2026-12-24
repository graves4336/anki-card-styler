# Dev-only: saves a PNG of each view, dark and light, for visual inspection.
# Not shipped. Reuses the smoke test's stand-ins, so the card preview is blank.
import os

os.environ["QT_QPA_FONTDIR"] = r"C:\Windows\Fonts"
import smoke_test as st

for name, page, card, accent in (
        ("nord", "#242933", "#2e3440", "#88c0d0"), ("gruvbox", "#1d2021", "#282828", "#8ec07c"),
        ("solarized", "#eee8d5", "#fdf6e3", "#2aa198"), ("github", "#f6f8fa", "#ffffff", "#8250df")):
    st.write(f"{name}.css", f".card {{ background-color: {page}; --card-bg: {card};"
                            f" --cloze-fg: {accent}; }}")
st.core.set_favourite("nord.css", True)
for shade in ("dark", "light"):
    st.theme_manager.night_mode = shade == "dark"
    dlg = st.dialog.CardStylerDialog(st.mw)
    dlg.show()
    for view, _label in st.dialog.VIEWS:
        dlg.view_switch.choose(view)
        st.app.processEvents()
        path = os.path.join(st.here, f"shot_{shade}_{view}.png")
        dlg.grab().save(path)
        print("saved", path)
