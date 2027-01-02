"""Soft colours for the large boxes on the home page. Run once:  python card_colours.py"""
from pathlib import Path

page = Path("core/templates/core/index.html")
if not page.is_file():
    raise SystemExit("Run this from the vernacular-edu folder.")

STYLE = """<style id="card-colours">
  @media screen {
    main section.card:has(#search-form) { background:#fff1c9 !important; border:2px solid #ffd76a !important; }
    main section.card.input-card { background:#dfeeff !important; border:2px solid #a9cdfa !important; }
    main .card:has(a[href="/video/"]) { background:#ece5ff !important; border:2px solid #c7b6fb !important; }
    .input-card .tool { background:#ffe2c7 !important; }
    .input-card .tool + .tool { background:#d4f3e1 !important; }
    .input-card textarea, #topic { background:#fff !important; }
    .input-card .generate-row { border-top-color:#a9cdfa !important; }
  }
</style>
"""

text = page.read_text(encoding="utf-8")
if 'id="card-colours"' in text:
    raise SystemExit("Already applied.")
page.write_text(text.replace("</head>", STYLE + "</head>", 1), encoding="utf-8")
print("Home page boxes recoloured.")