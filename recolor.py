"""Give every VidyaVaani page a calm navy colour theme.
Run from the project folder:  python recolor.py
Undo:  git checkout -- core/templates/core
"""
from pathlib import Path

NAVY = "#1e3a5f"
PALE = "#e8eef6"
GREY = "#f1f5f9"

CHANGES = {
    # main colour
    "#5b4bdb": NAVY, "#4737c4": "#152a45", "#8b5cf6": "#26486f",
    "#ec6aa0": "#2c5282", "#c451b8": "#2c5282",
    # logo
    "#ff8a3d": "#2563a8", "#ff5c8a": NAVY,
    # buttons (orange and green)
    "#f2761b": "#334e68", "#13875a": "#2f6f62",
    # soft backgrounds and borders
    "#efedff": PALE, "#dcd8ff": "#cbd5e1", "#fcfcff": "#ffffff",
    "#f5f7ff": "#f4f6f8", "#f7f6ff": "#f4f6f8",
    "#fff3e8": GREY, "#e8f8f0": GREY, "#fff7f0": GREY,
    "#fff0e5": PALE, "#ffe9f0": PALE, "#e4f8ee": PALE,
    "#e2ecff": PALE, "#fff3d6": PALE,
    # menu icons
    "#d9600f": NAVY, "#148a55": NAVY, "#d12f66": NAVY,
    "#2450a8": NAVY, "#8a5a00": NAVY,
    # text and focus outline
    "#23304d": "#1f2937", "#99f6e4": "#93c5fd",
    "rgba(70,60,160,.08)": "rgba(15,23,42,.08)",
    "rgba(91,75,219,.3)": "rgba(30,58,95,.25)",
    # font, corners, cartoon picture
    "family=Nunito": "family=Inter", '"Nunito",': '"Inter",',
    "border-radius:24px": "border-radius:12px",
    "border-radius:20px": "border-radius:10px",
    "border-radius:999px; padding:13px": "border-radius:8px; padding:13px",
    ".art { position:absolute;": ".art { display:none; position:absolute;",
}

folder = Path("core/templates/core")
if not folder.is_dir():
    raise SystemExit("Run this from the vernacular-edu folder.")

for page in sorted(folder.glob("*.html")):
    old = page.read_text(encoding="utf-8")
    new = old
    for before, after in CHANGES.items():
        new = new.replace(before, after)
    if new != old:
        page.write_text(new, encoding="utf-8")
        print("updated", page.name)
print("Done.")