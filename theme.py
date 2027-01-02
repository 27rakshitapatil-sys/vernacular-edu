"""Bright school theme for VidyaVaani: books, pencils and animals.
Run from the project folder:  python theme.py
Undo:  git checkout -- core/templates/core
"""
import re
from pathlib import Path

COLOURS = {
    "#5b4bdb": "#1769c2", "#4737c4": "#0f559f", "#8b5cf6": "#1b8fd6",
    "#ec6aa0": "#12a89d", "#c451b8": "#12a89d",
    "#efedff": "#e6f3ff", "#dcd8ff": "#bfe0fb", "#fcfcff": "#fffef9",
    "#f5f7ff": "#fff9ec", "#f7f6ff": "#fff9ec",
    "rgba(91,75,219,.3)": "rgba(23,105,194,.3)",
}

MENU = {"/": "🏠", "/history/": "🕘", "/evaluation/": "📊", "/library/": "📚",
        "/student/": "🧒", "/live/": "🎤", "/video/": "🎬"}

ANIMALS = '<div class="art pals" aria-hidden="true"><span>🦉</span><span>🐘</span><span>🐯</span><span>🦋</span><span>📚</span><span>✏️</span></div>'

STYLE = """<style id="school-theme">
  .emo { width:34px; height:34px; display:grid; place-items:center; border-radius:10px; background:#fff3c4; font-size:19px; flex:none; }
  nav a:nth-child(3n+2) .emo { background:#dff5e7; }
  nav a:nth-child(3n) .emo { background:#ffe3dc; }
  nav a.active .emo { background:#ffc93c; }
  .head { border-bottom:6px solid #ffc93c !important; }
  .head-text { max-width:560px !important; }
  .art.pals { display:grid !important; grid-template-columns:repeat(3,62px); gap:8px; width:auto; height:auto; right:24px; top:50%; bottom:auto; transform:translateY(-50%); }
  .pals span { display:grid; place-items:center; width:62px; height:62px; border-radius:50%; background:#fff; font-size:34px; }
  .input-card h2::after { content:" ✏️"; }
  #search-form button::before { content:"🔍 "; }
  #mic-btn::before { content:"🎤 "; }
  #scan-btn::before { content:"📷 "; }
  #go-btn::before { content:"✨ "; }
  #result .card:nth-of-type(1) h2::before, #result .card:nth-of-type(1) h3::before { content:"📖 "; }
  #result .card:nth-of-type(2) h2::before, #result .card:nth-of-type(2) h3::before { content:"❓ "; }
  #result .card:nth-of-type(3) h2::before, #result .card:nth-of-type(3) h3::before { content:"🦁 "; }
  body::after { content:"🐰📚✏️🐢"; position:fixed; left:18px; bottom:52px; font-size:30px; pointer-events:none; }
  @media (max-width:800px) { .art.pals { display:none !important; } body::after { display:none; } }
  @media print { body::after { display:none; } }
</style>
"""

folder = Path("core/templates/core")
if not folder.is_dir():
    raise SystemExit("Run this from the vernacular-edu folder.")

for page in sorted(folder.glob("*.html")):
    if page.name in ("worksheet.html", "wer.html"):  # printed or testing pages
        continue
    text = page.read_text(encoding="utf-8")
    if 'id="school-theme"' in text or "</head>" not in text:
        continue
    for before, after in COLOURS.items():
        text = text.replace(before, after)
    for link, icon in MENU.items():
        pattern = r'(<a href="%s"[^>]*>)\s*<svg class="ic".*?</svg>' % re.escape(link)
        text = re.sub(pattern, lambda m: m.group(1) + '<span class="emo">%s</span>' % icon, text, flags=re.S)
    text = re.sub(r'<svg class="art".*?</svg>', ANIMALS, text, flags=re.S)
    text = text.replace("</head>", STYLE + "</head>", 1)
    page.write_text(text, encoding="utf-8")
    print("updated", page.name)
print("Done.")