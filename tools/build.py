"""Builds the zakera.a111n.com pages from the app's own Arabic texts.

Run from the repo root:
  SUPABASE_URL=... SUPABASE_PUBLISHABLE_KEY=... python3 tools/build.py <path to app_ar.arb>

The publishable key is public by design (it ships inside the app); the
server's row-level security decides what it can read.
"""

import html
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STORE = "https://play.google.com/store/apps/details?id=com.dhakira.mathquba"

STYLE = """
:root{color-scheme:dark}*{box-sizing:border-box}
body{margin:0;background:#17191d;color:#eee7de;font-family:Tahoma,Arial,sans-serif;line-height:2}
main{max-width:780px;margin:auto;padding:clamp(28px,6vw,70px) 22px}
header{padding-bottom:26px;border-bottom:1px solid #61513c}
.name{color:#d4b684;font-size:15px;text-decoration:none}
h1{font-size:clamp(27px,5vw,39px);line-height:1.5;margin:14px 0}
header p,.muted{color:#c8c2ba}
section{padding:20px 0;border-bottom:1px solid #383631}
h2{color:#dfc394;font-size:19px;margin:0 0 8px}
p{margin:0 0 12px;white-space:pre-line}
a{color:#edd19c;overflow-wrap:anywhere}
footer{padding-top:22px;color:#c8c2ba;font-size:14px}
footer a{margin-inline-end:18px}
.btn{display:inline-block;margin:18px 0 0;padding:10px 22px;border:1px solid #d4b684;border-radius:999px;color:#17191d;background:#d4b684;text-decoration:none;font-weight:bold}
.logo{width:72px;height:auto;display:block;margin-bottom:8px}
"""


def page(title, body, *, robots=True, script=""):
    meta = "" if robots else '<meta name="robots" content="noindex">'
    return f"""<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer">
{meta}
<title>{html.escape(title)} | ذاكرة مثقوبة</title>
<link rel="icon" href="/logo.png">
<style>{STYLE}</style>
{script}
</head>
<body>
<main>
{body}
<footer>
<a href="/">الرئيسية</a><a href="/privacy/">سياسة الخصوصية</a><a href="/terms/">شروط الاستخدام</a>
</footer>
</main>
</body>
</html>
"""


def legal(s, title, intro, sections):
    parts = [
        '<header><a class="name" href="/">ذاكرة مثقوبة</a>',
        f"<h1>{html.escape(s[title])}</h1>",
        f"<p>{html.escape(s[intro])}</p></header>",
    ]
    for head, text in sections:
        parts.append(
            f"<section><h2>{html.escape(s[head])}</h2>"
            f"<p>{html.escape(s[text])}</p></section>"
        )
    return page(s[title], "\n".join(parts))


def write(rel, text):
    path = ROOT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def main():
    s = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    url = os.environ["SUPABASE_URL"].rstrip("/")
    key = os.environ["SUPABASE_PUBLISHABLE_KEY"]

    write(
        "index.html",
        page(
            s["appTitle"],
            f"""<header><img class="logo" src="/logo.png" alt="">
<h1>{html.escape(s["appTitle"])}</h1>
<p>{html.escape(s["aboutCharter"])}</p>
<a class="btn" href="{STORE}">حمّل التطبيق</a></header>
<section><h2>{html.escape(s["aboutAsdaaTitle"])}</h2><p>{html.escape(s["aboutAsdaa"])}</p></section>
<section><h2>{html.escape(s["aboutNuqushTitle"])}</h2><p>{html.escape(s["aboutNuqush"])}</p></section>
<section><h2>{html.escape(s["aboutMalamihTitle"])}</h2><p>{html.escape(s["aboutMalamih"])}</p></section>""",
        ),
    )
    write(
        "privacy/index.html",
        legal(
            s,
            "privacyTitle",
            "privacyIntroLive",
            [
                ("privacyAccountTitle", "privacyAccountBody"),
                ("privacyLocalTitle", "privacyDeviceBody"),
                ("privacyPhotoTitle", "privacyPhotoBodyLive"),
                ("privacyNetworkTitle", "privacyNetworkBodyLive"),
                ("privacyDeleteTitle", "privacyDeleteBody"),
            ],
        ),
    )
    s["termsCharterBody"] = s["aboutCharter"]
    write(
        "terms/index.html",
        legal(
            s,
            "termsTitle",
            "termsIntro",
            [
                ("termsCharterTitle", "termsCharterBody"),
                ("termsContentTitle", "termsContentBody"),
                ("termsForbiddenTitle", "termsForbiddenBody"),
                ("termsModerationTitle", "termsModerationBody"),
                ("termsAccountTitle", "termsAccountBody"),
                ("termsChangesTitle", "termsChangesBody"),
            ],
        ),
    )

    # النقش المشارَك: /p/?id=123. النص بيتجاب من السيرفر ويتحط كنص (مش HTML).
    post_script = f"""<script>
const API = {json.dumps(url)}, KEY = {json.dumps(key)};
document.addEventListener('DOMContentLoaded', async () => {{
  const box = document.getElementById('post');
  const id = new URLSearchParams(location.search).get('id');
  const fail = () => {{
    document.querySelector('h1').textContent = 'النص غير متاح';
    box.textContent = 'ربما حُذف النص أو أصبح خاصًا. يمكنك قراءة نصوص أخرى في التطبيق.';
  }};
  if (!/^\\d+$/.test(id || '')) return fail();
  try {{
    const res = await fetch(`${{API}}/rest/v1/posts?id=eq.${{id}}&select=title,html,author:profiles(name)`, {{
      headers: {{ apikey: KEY, Authorization: `Bearer ${{KEY}}` }},
    }});
    const rows = res.ok ? await res.json() : [];
    if (!rows.length) return fail();
    const post = rows[0];
    document.title = `${{post.title}} | ذاكرة مثقوبة`;
    document.querySelector('h1').textContent = post.title;
    document.getElementById('author').textContent = post.author ? post.author.name : '';
    const doc = new DOMParser().parseFromString(post.html || '', 'text/html');
    box.textContent = '';
    for (const block of doc.body.querySelectorAll('p, h1, h2, h3, blockquote, li')) {{
      const text = block.textContent.trim();
      if (!text) continue;
      const p = document.createElement('p');
      p.textContent = text;
      box.appendChild(p);
    }}
  }} catch (_) {{ fail(); }}
}});
</script>"""
    write(
        "p/index.html",
        page(
            "نص",
            f"""<header><a class="name" href="/">ذاكرة مثقوبة</a>
<h1>…</h1><p class="muted" id="author"></p></header>
<section id="post"><p class="muted">جارٍ التحميل…</p></section>
<a class="btn" href="{STORE}">اقرأ المزيد في التطبيق</a>""",
            robots=False,
            script=post_script,
        ),
    )


if __name__ == "__main__":
    main()
