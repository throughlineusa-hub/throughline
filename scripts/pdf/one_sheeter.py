"""Build the one-page client one-sheeter from business/one-sheeter.md.

    python3 scripts/pdf/one_sheeter.py

Edit the wording in the Markdown, then run this and look at the page before sharing it.
Needs Google Chrome on a Mac. Uses the bundled Noto Sans font and the logo in business/brand/.
Works offline: nothing is sent anywhere.
"""

import html
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "business/one-sheeter.md"
OUTPUT = ROOT / "business/ThroughLine-One-Sheeter.pdf"
FONTS = ROOT / "scripts/pdf/fonts"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def read(text):
    """The wording by place on the page; a missing part stops the build."""
    def one(pattern):
        found = re.search(pattern, text, re.M | re.S)
        if not found:
            raise SystemExit("business/one-sheeter.md: a required section is missing or was reshaped")
        return [html.escape(g.strip(), quote=False) for g in found.groups()]
    steps = [[html.escape(c, quote=False) for c in m] for m in re.findall(r"^\| ([^|]+) \| ([^|]+) \|$", text, re.M)[1:]]
    points = [[html.escape(c, quote=False) for c in m] for m in re.findall(r"^- \*\*(.+?)\*\* (.+)$", text, re.M)]
    if len(steps) != 3 or len(points) != 4:
        raise SystemExit("business/one-sheeter.md: keep three steps and four points")
    head, sub, lead = one(r"^## (.+?)\n\n(.+?)\n\n> (.+?)\n")
    intro, = one(r"\n\n([^|\n]+)\n\n- \*\*")
    offer, detail, invite = one(r"^### (.+?)\n\n(.+?)\n\n\*\*(.+?)\*\*")
    names, email = one(r"^\*\*Contact:\*\* (.+?) · (\S+)$")
    month, year = one(r"Revision date:\*\* (\w+) \d+, (\d{4})")
    return dict(head=head, sub=sub, lead=lead, steps=steps, intro=intro, points=points, offer=offer, detail=detail,
                invite=invite, names=names, email=email, month=month, year=year)


FRAME = '''<svg class="ic" viewBox="0 0 60 56"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#13364b"/><stop offset="1" stop-color="#0b7b71"/></linearGradient></defs><rect x="1" y="1" width="58" height="54" rx="4" fill="#fff" stroke="url(#g)" stroke-width="1.3"/><g fill="none" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">%s</g></svg>'''
ICONS = (
    '''<path stroke="#102e43" d="M15 14h30a3 3 0 0 1 3 3v17a3 3 0 0 1-3 3H29l-8 7v-7h-6a3 3 0 0 1-3-3V17a3 3 0 0 1 3-3z"/><path stroke="#0b7b71" d="M26 22.5a4 4 0 1 1 5.6 3.7c-1.1.5-1.6 1.2-1.6 2.3M30 32.2v.1"/>''',
    '''<circle stroke="#102e43" cx="27" cy="25" r="12"/><path stroke="#102e43" d="m36 34 10 10"/><path stroke="#0b7b71" d="M21 29v-4M27 29v-9M33 29v-6"/>''',
    '''<path stroke="#102e43" d="M18 11h18l7 7v27H18z"/><path stroke="#102e43" d="M36 11v7h7"/><path stroke="#0b7b71" d="m24 30 4.5 4.5L37 26"/><path stroke="#102e43" d="M24 21h7M24 40h13"/>''',
)
STYLE = '''
@font-face{font-family:N;src:url(@FONTS@/NotoSans-Regular.ttf)}@font-face{font-family:N;font-weight:700;src:url(@FONTS@/NotoSans-Bold.ttf)}
@page{size:612pt 792pt;margin:0}*{box-sizing:border-box;margin:0;padding:0}
html{background:#fff}body{background:#fff;width:612pt;height:791pt;position:relative;font:10.3pt/13.6pt N;color:#102e43;-webkit-print-color-adjust:exact;overflow:hidden}
.a{position:absolute}.hero{left:22pt;top:29pt;width:568pt;height:300pt;background:linear-gradient(180deg,rgba(255,255,255,0) 0,rgba(255,255,255,.35) 45%,#fff 96%),linear-gradient(90deg,#d7ede9,#cfeae4 55%,#b5e2d5)}
.band{left:22pt;top:29pt;width:568pt;height:23pt;background:linear-gradient(90deg,#13364b,#076963)}
h1{left:46pt;top:58pt;font-size:19pt;line-height:24pt}.sub{left:46pt;top:92pt;font-size:14pt;line-height:20pt}
.logo{right:45pt;top:62pt;width:142pt}.rule{left:46pt;top:132pt;width:521pt;border-top:1pt solid #102e43}
.lead{left:47pt;top:146pt;width:519pt;font-weight:700;font-size:12.6pt;line-height:17pt}
.cols{left:33pt;top:229pt;width:546pt;display:flex}.cols>div{flex:1;text-align:center;padding:0 15pt;position:relative}
.cols>div+div:before{content:"";position:absolute;left:0;top:59pt;height:106pt;border-left:.7pt solid #c6dcdb}
.ic{width:39pt;display:block;margin:0 auto 20pt}h2{font-size:10.8pt;line-height:15pt;margin-bottom:4pt}
.intro{left:46pt;top:420pt;width:520pt}
ul{left:46pt;top:463pt;width:522pt;display:grid;grid-template-columns:1fr 1fr;gap:12pt 26pt;padding-left:11pt}li::marker{font-size:8pt}li{padding-left:1pt}
.foot{left:22pt;top:601pt;width:568pt;height:115pt;background:#edf6f4}.foot h3{left:24pt;top:15pt;font-size:12.6pt;line-height:18pt}
.foot p{left:24pt;top:37pt;width:300pt}.foot .r{right:24pt;top:42pt;text-align:right;line-height:19pt}a{color:#076963}li b,.foot h3{color:#076963}.fine,.pg{color:#506879}
.fine{left:46pt;top:729pt;font-size:6.6pt;line-height:10pt}.pg{right:52pt;top:729pt;font-size:7.6pt;line-height:10pt}
'''


def page(t):
    logo = (ROOT / "business/brand/ThroughLine-logo.svg").read_text(encoding="utf-8").replace("<svg ", '<svg class="a logo" ', 1)
    steps = "".join(f"<div>{FRAME % icon}<h2>{name}</h2><p>{text}</p></div>" for icon, (name, text) in zip(ICONS, t["steps"]))
    points = "".join(f"<li><b>{name}</b> {text}</li>" for name, text in t["points"])
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>ThroughLine | One-sheeter</title>
<style>{STYLE.replace("@FONTS@", FONTS.as_uri())}</style><body><div class="a hero"></div><div class="a band"></div>
<h1 class="a">{t["head"]}</h1><p class="a sub">{t["sub"]}</p>{logo}<div class="a rule"></div>
<p class="a lead">{t["lead"]}</p><div class="a cols">{steps}</div><p class="a intro">{t["intro"]}</p><ul class="a">{points}</ul>
<div class="a foot"><h3 class="a">{t["offer"]}</h3><p class="a">{t["detail"]}</p>
<div class="a r">{t["invite"]}<br><a href="mailto:{t["email"]}">{t["email"]}</a></div></div>
<p class="a fine">© {t["year"]} ThroughLine · {t["names"]} · {t["month"]} {t["year"]}</p><p class="a pg">1</p></body></html>"""


def main():
    content = page(read(SOURCE.read_text(encoding="utf-8")))
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        source, made = Path(temp) / "page.html", Path(temp) / "page.pdf"
        source.write_text(content, encoding="utf-8")
        try:
            subprocess.run([CHROME, "--headless=new", "--no-first-run", "--disable-gpu", f"--user-data-dir={temp}/profile",
                            "--no-pdf-header-footer", f"--print-to-pdf={made}", source.as_uri()],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=40)
        except subprocess.TimeoutExpired:
            pass  # judged by the file it leaves
        data = made.read_bytes() if made.is_file() else b""
        if not data.rstrip().endswith(b"%%EOF") or len(re.findall(rb"/Type\s*/Page\b", data)) != 1:
            raise SystemExit("The one-sheeter did not render as a single page; the saved PDF is unchanged.")
        OUTPUT.write_bytes(data)
    print(f"Built {OUTPUT.relative_to(ROOT)}. Look at the page before sharing it.")


if __name__ == "__main__":
    main()
