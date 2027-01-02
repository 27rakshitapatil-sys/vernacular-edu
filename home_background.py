"""Colourful background for the home page. Run once:  python home_background.py"""
from pathlib import Path
from urllib.parse import quote

page = Path("core/templates/core/index.html")
if not page.is_file():
    raise SystemExit("Run this from the vernacular-edu folder.")

def emoji(x, y, size, icon, turn):
    return ('<text x="%d" y="%d" font-size="%d" transform="rotate(%d %d %d)">%s</text>'
            % (x, y, size, turn, x, y, icon))

DOODLES = ('<svg xmlns="http://www.w3.org/2000/svg" width="420" height="420"><g opacity=".22">'
           + emoji(30, 70, 38, "✏️", -15) + emoji(230, 50, 34, "⭐", 10)
           + emoji(340, 150, 40, "📚", 12) + emoji(120, 180, 34, "🦋", -10)
           + emoji(40, 310, 38, "🍎", 8) + emoji(240, 280, 36, "🎨", -12)
           + emoji(150, 390, 32, "🔤", 6) + emoji(350, 380, 34, "🌈", 0)
           + "</g></svg>")

HILLS = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 160" preserveAspectRatio="none">'
         '<path d="M0 90C220 20 420 40 620 95S1000 30 1200 70V160H0z" fill="#b9e8a4"/>'
         '<path d="M0 130C260 70 480 150 760 115S1060 90 1200 125V160H0z" fill="#8fd47a"/></svg>')

def url(svg):
    return 'url("data:image/svg+xml,%s")' % quote(svg)

STYLE = """<style id="home-background">
  html { background:#eaf6ff; }
  body { background:DOODLES, linear-gradient(180deg,#dff1ff 0%,#fff6dc 55%,#ffeef4 100%) !important; }
  .learn { padding-bottom:6px; }
  .learn h2 { display:inline-block; background:#fff; border-radius:999px; padding:4px 28px; box-shadow:0 8px 20px rgba(22,25,110,.10); }
  .card, .tile { background:#fff !important; box-shadow:0 10px 26px rgba(22,25,110,.10); }
  .grades button { background:#fff; }
  .grades button.on { background:#16196e !important; }
  .page { padding-bottom:160px; position:relative; }
  .page::after { content:""; position:absolute; left:0; right:0; bottom:0; height:160px; background:HILLS no-repeat; background-size:100% 100%; }
  .wave path { fill:#dff1ff; }
  @media print { body { background:#fff !important; } .page { padding:0; } .page::after { display:none; } }
</style>
""".replace("DOODLES", url(DOODLES)).replace("HILLS", url(HILLS))

text = page.read_text(encoding="utf-8")
if 'id="home-background"' in text:
    raise SystemExit("Already applied.")
if 'class="hero' not in text:
    raise SystemExit("Run kids_theme.py first.")
page.write_text(text.replace("</head>", STYLE + "</head>", 1), encoding="utf-8")
print("Home page updated.")