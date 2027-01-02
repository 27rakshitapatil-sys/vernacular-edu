"""Clean lesson cards on My lessons, matching the home page. Run once:  python lessons_style.py"""
import re
from pathlib import Path

home = Path("core/templates/core/index.html")
page = Path("core/templates/core/student.html")
if not page.is_file():
    raise SystemExit("Run this from the vernacular-edu folder.")

# reuse the home page background, if it is there
found = re.search(r'<style id="home-background">.*?</style>', home.read_text(encoding="utf-8"), re.S)
background = found.group(0) if found else ""

STYLE = """<style id="lessons-style">
  html { background:#eaf6ff; }
  body { min-height:100vh; }
  body > header::after { background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 10' preserveAspectRatio='none'%3E%3Cpath d='M0 2C25 12 60 10 100 3V10H0z' fill='%23dff1ff'/%3E%3C/svg%3E") !important; }
  main { padding-bottom:40px !important; position:relative; }
  main > a.card[href^="/student/"]::before { content:none !important; display:none !important; }
  main > a.card[href^="/student/"] { display:flex !important; flex-direction:column; justify-content:space-between; min-height:120px; padding:18px 20px !important; background:#dfeeff !important; border:2px solid #a9cdfa !important; }
  main > a.card[href^="/student/"]:nth-of-type(3n) { background:#d9f4e5 !important; border-color:#9fdcbc !important; }
  main > a.card[href^="/student/"]:nth-of-type(3n+1) { background:#ece5ff !important; border-color:#c7b6fb !important; }
  main > a.card[href^="/student/"] h2 { font-size:18px; margin:0 0 16px; color:#0a0e4a; }
  main > a.card[href^="/student/"] span { align-self:flex-start; background:#fff; color:#34389e; border-radius:999px; padding:4px 14px; }
  main > a.card[href="/video/"] { background:#fff1c9 !important; border:2px solid #ffd76a !important; }
</style>
"""

text = page.read_text(encoding="utf-8")
if 'id="lessons-style"' in text:
    raise SystemExit("Already applied.")
page.write_text(text.replace("</head>", background + STYLE + "</head>", 1), encoding="utf-8")
print("My lessons page updated.")