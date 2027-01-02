"""Nicer Teacher video page. Run once after kids_theme.py:  python video_style.py"""
from pathlib import Path

page = Path("core/templates/core/video.html")
if not page.is_file():
    raise SystemExit("Run this from the vernacular-edu folder.")

STEPS = """<div class="steps" aria-label="How it works">
      <div><i>📤</i><b>1. Add a video</b><span>Choose the teacher's lesson</span></div>
      <div><i>🌐</i><b>2. Pick languages</b><span>Teacher's and yours</span></div>
      <div><i>🎧</i><b>3. Watch and listen</b><span>Captions and voice</span></div>
    </div>
    """

STYLE = """<style id="video-style">
  main { max-width:820px !important; }
  main > p:first-child { display:none; }
  .steps { display:grid; grid-template-columns:repeat(3,1fr); gap:14px; margin-bottom:20px; text-align:center; }
  .steps div { border-radius:18px; padding:14px 8px; background:#e6f3ff; }
  .steps div:nth-child(2) { background:#fff3d6; }
  .steps div:nth-child(3) { background:#e4f8ee; }
  .steps i { display:block; font-style:normal; font-size:38px; }
  .steps b { display:block; }
  .steps span { font-size:14px; color:#5f6b85; }
  #form { display:grid; grid-template-columns:1fr 1fr; gap:16px; padding:26px !important; }
  #form label { margin:0; }
  #form label:nth-of-type(1) { grid-column:1/-1; display:flex; flex-direction:column; align-items:center; gap:10px; padding:28px 16px; border:3px dashed #4b4fc4; border-radius:20px; background:#f4f5ff; font-size:19px; text-align:center; cursor:pointer; }
  #form label:nth-of-type(1)::before { content:"🎬"; font-size:58px; line-height:1; }
  #file { width:100%; max-width:420px; font-size:15px; }
  #file::file-selector-button { font:inherit; font-weight:800; margin-right:12px; padding:9px 20px; border:0; border-radius:999px; background:#4b4fc4; color:#fff; cursor:pointer; }
  #form label:nth-of-type(2), #form label:nth-of-type(3) { padding:14px 16px; border-radius:16px; background:#fff3e8; }
  #form label:nth-of-type(3) { background:#e8f8f0; }
  #form select { display:block; width:100%; margin-top:8px; padding:10px 14px; border:2px solid #cfd2ee; border-radius:12px; background:#fff; font-size:17px; }
  #go { grid-column:1/-1; padding:15px !important; font-size:19px !important; }
  #go::before { content:"✨ "; }
  #status { grid-column:1/-1; margin:0; text-align:center; font-weight:700; }
  #status:empty { display:none; }
  #caption { background:#0a0e4a; color:#fff; border-radius:14px; padding:12px 16px; }
  #save { padding:11px 24px; }
  #all p { padding:8px 12px; border-bottom:1px solid #eef0f7; }
  @media (max-width:600px) { .steps, #form { grid-template-columns:1fr; } }
</style>
"""

text = page.read_text(encoding="utf-8")
if 'id="video-style"' in text:
    raise SystemExit("Already applied.")
if '<form id="form"' not in text:
    raise SystemExit("video.html is not the expected version.")
text = text.replace('<form id="form"', STEPS + '<form id="form"', 1)
text = text.replace("</head>", STYLE + "</head>", 1)
page.write_text(text, encoding="utf-8")
print("Video page updated.")