"""Kids learning-app look for VidyaVaani (Grades 1-5).
Run from the project folder:  python kids_theme.py
Undo:  git checkout -- core/templates/core
"""
import re
from pathlib import Path

COLOURS = {"#5b4bdb": "#4b4fc4", "#4737c4": "#34389e", "#8b5cf6": "#4b4fc4",
           "#ec6aa0": "#4b4fc4", "#c451b8": "#4b4fc4", "#f5f7ff": "#ffffff"}

TOPBAR = """<style id="kids-theme">
  body { background:#fff !important; }
  .side { position:static !important; width:auto !important; flex-direction:row !important; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:10px !important; padding:12px 24px !important; border:0 !important; border-bottom:1px solid #e5e7f2 !important; }
  .side nav { flex-direction:row !important; flex-wrap:wrap; gap:6px; }
  .side nav a { border:2px solid #4b4fc4; border-radius:999px !important; padding:5px 14px !important; color:#0a0e4a; }
  .side nav a .ic { display:none; }
  .side nav a.active { background:#4b4fc4 !important; color:#fff !important; }
  .side-note { display:none; }
  .logo { background:#4b4fc4 !important; }
  .page { margin-left:0 !important; }
  .card { border:1px solid #e1e3f0 !important; border-radius:20px !important; }
  button { border-radius:999px !important; }
  #go-btn { background:#4b4fc4 !important; }
</style>
"""

HOME_STYLE = """<style>
  .hero { background:#0a0e4a; color:#fff; position:relative; }
  .hero-in { max-width:1000px; margin:0 auto; padding:48px 32px 90px; display:flex; flex-wrap:wrap; gap:24px; align-items:center; justify-content:space-between; }
  .hero-text { flex:1 1 380px; }
  .hero small { color:#7ff0d8; font-size:16px; font-weight:800; }
  .hero h1 { font-size:42px; line-height:1.2; margin:12px 0; }
  .hero h1 em { font-weight:400; }
  .hero a { display:inline-block; background:#fff; color:#4b4fc4; font-weight:800; text-decoration:none; padding:14px 40px; border-radius:999px; margin-top:10px; }
  .owl { width:280px; max-width:100%; }
  .wave { position:absolute; left:0; bottom:-1px; width:100%; height:50px; }
  .learn { max-width:1000px; margin:0 auto; padding:24px 32px 0; text-align:center; }
  .learn h2 { font-size:28px; margin:0 0 16px; color:#12142b; }
  .grades { display:flex; justify-content:center; flex-wrap:wrap; gap:12px; margin-bottom:24px; }
  .grades button { width:54px; height:54px; padding:0; font-size:20px; font-weight:800; border:2px solid #4b4fc4; color:#0a0e4a; }
  .grades button.on { background:#16196e; border-color:#16196e; color:#fff; }
  .tiles { display:grid; grid-template-columns:repeat(auto-fit,minmax(240px,1fr)); gap:20px; text-align:left; }
  .tile { display:block; border:1px solid #e1e3f0; border-radius:18px; padding:12px; text-decoration:none; color:#12142b; transition:transform .15s, box-shadow .15s; }
  .tile:hover { transform:translateY(-6px); box-shadow:0 14px 30px rgba(22,25,110,.16); }
  .pic { height:150px; border-radius:12px; display:grid; place-items:center; font-size:66px; }
  .tile b { display:block; font-size:21px; margin:10px 0 6px; }
  .tile span.tag { display:inline-block; background:#d6ebff; color:#1670c9; font-weight:700; font-size:13px; border-radius:6px; padding:2px 10px; margin:0 6px 4px 0; }
  @media (max-width:600px) { .hero h1 { font-size:30px; } .owl { display:none; } }
  @media print { .hero, .learn { display:none !important; } }
</style>
"""

OWL = """<svg class="owl" viewBox="0 0 260 240" aria-hidden="true">
  <circle cx="130" cy="120" r="112" fill="#1b1f73"/>
  <circle cx="34" cy="52" r="9" fill="#2fe0c0"/><circle cx="232" cy="70" r="13" fill="#ff6fae"/><circle cx="216" cy="196" r="7" fill="#ffd54a"/>
  <path d="M72 78l8-40 30 22h40l30-22 8 40z" fill="#ffb627"/>
  <ellipse cx="130" cy="128" rx="68" ry="76" fill="#ffb627"/>
  <ellipse cx="130" cy="154" rx="42" ry="44" fill="#ffe3a3"/>
  <circle cx="104" cy="102" r="27" fill="#fff" stroke="#6b3fd1" stroke-width="7"/>
  <circle cx="156" cy="102" r="27" fill="#fff" stroke="#6b3fd1" stroke-width="7"/>
  <circle cx="108" cy="104" r="11" fill="#0a0e4a"/><circle cx="152" cy="104" r="11" fill="#0a0e4a"/>
  <path d="M118 128h24l-12 18z" fill="#f2761b"/>
  <path d="M60 176c26-12 50-10 70 4 20-14 44-16 70-4v36c-26-10-50-8-70 6-20-14-44-16-70-6z" fill="#fff"/>
  <path d="M130 180v38" stroke="#4b4fc4" stroke-width="4"/>
</svg>"""

def tile(link, colours, icon, title, tags):
    chips = "".join('<span class="tag">%s</span>' % t for t in tags)
    return ('<a class="tile" href="%s"><div class="pic" style="background:linear-gradient(%s)">%s</div>'
            '<b>%s</b>%s</a>' % (link, colours, icon, title, chips))

TILES = "".join([
    tile("#lesson-form", "160deg,#cdeeff,#8fd3ff", "📖✏️", "Make a lesson", ["Easy text", "Story"]),
    tile("/student/", "160deg,#ffd6e7,#ff9cc2", "🐰🎒", "My lessons", ["Read", "Listen"]),
    tile("/library/", "160deg,#d8f7c8,#8fdc78", "🐘📚", "Textbooks", ["Class 3 EVS"]),
    tile("/live/", "160deg,#ffe9a8,#ffc94a", "🦜🎤", "Live class", ["Speak", "Translate"]),
    tile("/video/", "160deg,#e0d4ff,#b39dff", "🐼🎬", "Videos", ["Watch", "My language"]),
    tile("/history/", "160deg,#c9f5ee,#6fdccb", "🐢⭐", "Past lessons", ["Saved"]),
])

HERO = """<section class="hero no-print">
  <div class="hero-in">
    <div class="hero-text">
      <small>ಕನ್ನಡ | हिन्दी | मराठी | தமிழ் | తెలుగు &nbsp;•&nbsp; Grade 1 to 5</small>
      <h1>Children see <em>fun.</em><br>Teachers see real <em>learning.</em></h1>
      <p>Lessons, stories and questions in your own mother tongue.</p>
      <a href="#lesson-form">Start a lesson</a>
    </div>
    """ + OWL + """
  </div>
  <svg class="wave" viewBox="0 0 100 10" preserveAspectRatio="none" aria-hidden="true"><path d="M0 2C25 12 60 10 100 3V10H0z" fill="#fff"/></svg>
</section>
<section class="learn no-print">
  <h2>Choose your class</h2>
  <div class="grades">""" + "".join('<button type="button" data-grade="%d">%d</button>' % (n, n) for n in range(1, 6)) + """</div>
  <div class="tiles">""" + TILES + """</div>
</section>
<script>
document.addEventListener('DOMContentLoaded', function () {
  const box = document.querySelector('input[name="grade"]');
  const buttons = document.querySelectorAll('.grades button');
  function mark() { buttons.forEach(b => b.classList.toggle('on', b.dataset.grade === box.value)); }
  buttons.forEach(b => b.addEventListener('click', () => { box.value = b.dataset.grade; mark(); }));
  box.addEventListener('input', mark);
  mark();
});
</script>"""

def bar(page):
    child = page in ("student.html", "student_lesson.html", "live.html", "video.html", "worksheet.html")
    links = [("/", "🏠 Home"), ("/student/", "🎒 My lessons"), ("/library/", "📚 Textbooks"),
             ("/live/", "🎤 Live class"), ("/video/", "🎬 Videos")]
    if not child:
        links += [("/history/", "⭐ Past lessons"), ("/evaluation/", "📊 Evaluation")]
    here = {"index.html": "/", "student.html": "/student/", "student_lesson.html": "/student/",
            "library.html": "/library/", "live.html": "/live/", "video.html": "/video/",
            "history.html": "/history/", "review.html": "/history/", "evaluation.html": "/evaluation/"}.get(page)
    items = "".join('<a href="%s"%s>%s</a>' % (u, ' class="on"' if u == here else "", n) for u, n in links)
    return ('<div class="vv-bar no-print"><a class="vv-brand" href="/">🦉 VidyaVaani</a>'
            '<div class="vv-links">%s</div></div>' % items)


COMMON = """<style id="vv-common">
  body { margin:0 !important; max-width:none !important; padding:0 !important; background:#fff !important; font-family:"Nunito","Segoe UI",system-ui,"Noto Sans Kannada","Noto Sans Devanagari","Noto Sans Tamil","Noto Sans Telugu",sans-serif !important; }
  .vv-bar { display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:10px; padding:12px 24px; background:#fff; border-bottom:1px solid #e5e7f2; text-align:left; }
  .vv-bar a { margin:0; padding:5px 14px; border:2px solid #4b4fc4; border-radius:999px; background:#fff; color:#0a0e4a; font-size:14px; font-weight:800; text-decoration:none; box-shadow:none; }
  .vv-bar a.on { background:#4b4fc4; color:#fff; }
  .vv-bar a.vv-brand { border:0; background:none; color:#0a0e4a; font-size:22px; padding:0; }
  .vv-links { display:flex; flex-wrap:wrap; gap:6px; }
  .page { margin-left:0 !important; }
  @media print { .vv-bar { display:none !important; } }
</style>
"""

WAVE = "url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 10' preserveAspectRatio='none'%3E%3Cpath d='M0 2C25 12 60 10 100 3V10H0z' fill='white'/%3E%3C/svg%3E\")"

BANNER = """<style id="vv-banner">
  .head, body > header, body > h1, main > header { position:relative; background:#0a0e4a !important; color:#fff !important; border:0 !important; border-radius:0 !important; margin:0 !important; width:auto !important; max-width:none !important; padding:38px 24px 66px !important; text-align:center; }
  .head::after, body > header::after, body > h1::after, main > header::after { content:""; position:absolute; left:0; right:0; bottom:-1px; height:40px; background:WAVE no-repeat; background-size:100% 100%; }
  .head-text { margin:0 auto; }
  .head h1, body > header h1, main > header h1 { color:#fff; font-size:34px; margin:0; }
  .head .art, .chips { display:none !important; }
  main > header { border-radius:18px !important; }
  .card { border:1px solid #e1e3f0 !important; border-radius:20px !important; box-shadow:0 8px 22px rgba(22,25,110,.07); }
  button { border-radius:999px !important; }
</style>
""".replace("WAVE", WAVE)

PAGES = {
    "student.html": """<style>
  main { max-width:980px !important; display:grid; grid-template-columns:repeat(auto-fill,minmax(260px,1fr)); gap:20px; align-content:start; }
  main > * { grid-column:1/-1; margin:0 !important; }
  main > br { display:none; }
  main > a.card[href^="/student/"] { grid-column:auto; padding:12px 16px 16px; transition:transform .15s; }
  a.card:hover { transform:translateY(-5px); }
  a.card[href^="/student/"]::before { content:"🐰📖"; display:grid; place-items:center; height:130px; margin-bottom:10px; border-radius:12px; font-size:54px; background:linear-gradient(160deg,#cdeeff,#8fd3ff); }
  a.card[href^="/student/"]:nth-of-type(3n)::before { content:"🐘✏️"; background:linear-gradient(160deg,#d8f7c8,#8fdc78); }
  a.card[href^="/student/"]:nth-of-type(3n+1)::before { content:"🦜🌟"; background:linear-gradient(160deg,#ffe9a8,#ffc94a); }
  a.card h2 { font-size:18px; line-height:1.4; margin:0 0 8px; display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden; }
  a.card span { background:#d6ebff; color:#1670c9; font-weight:800; font-size:13px; border-radius:6px; padding:3px 10px; }
  main > a.card[href="/video/"] { background:#fff3d6; text-align:center; }
  select { border:2px solid #4b4fc4; border-radius:999px !important; }
</style>
""",
    "student_lesson.html": """<style>
  .card:nth-of-type(1) { border-top:8px solid #4b4fc4 !important; }
  .card:nth-of-type(2) { border-top:8px solid #f2761b !important; }
  .card:nth-of-type(3) { border-top:8px solid #13875a !important; }
</style>
""",
    "live.html": """<style>
  body > p, body > #talk { margin-left:auto !important; margin-right:auto !important; }
  body > p:first-of-type:not(:has(select)) { display:none; }
  #heard, #out { max-width:720px; margin:14px auto !important; }
  h1 { margin-bottom:18px !important; }
</style>
""",
}

folder = Path("core/templates/core")
if not folder.is_dir():
    raise SystemExit("Run this from the vernacular-edu folder.")

for page in sorted(folder.glob("*.html")):
    if page.name == "wer.html":
        continue
    text = page.read_text(encoding="utf-8")
    if 'id="vv-common"' in text or "</head>" not in text:
        continue
    for before, after in COLOURS.items():
        text = text.replace(before, after)
    top = bar(page.name)
    text, had_side = re.subn(r'<aside class="side">.*?</aside>', lambda m: top, text, flags=re.S)
    if not had_side:
        text = re.sub(r"<body[^>]*>", lambda m: m.group(0) + "\n" + top, text, count=1)
    extra = COMMON
    if page.name == "index.html":
        text, found = re.subn(r'<header class="head">.*?</header>', lambda m: HERO, text, flags=re.S)
        if not found:
            raise SystemExit("index.html is not the expected version. Run: git checkout -- core/templates/core")
        extra += TOPBAR + HOME_STYLE
    elif page.name != "worksheet.html":
        extra += BANNER + PAGES.get(page.name, "")
    text = text.replace("</head>", extra + "</head>", 1)
    page.write_text(text, encoding="utf-8")
    print("updated", page.name)
print("Done.")