#!/usr/bin/env python3
"""门面三图：纸底、无底部工具条、封面只取书名区。字体请求 abort（模拟断网）。"""
import os, time
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = "/home/user/Doubao/chats/38457640285904130"
SHOTS = os.path.join(REPO, "shots")
CHROME = "/opt/vm/preinstall/ms-playwright/chromium-1169/chrome-linux/chrome"
BOOK = "file://" + os.path.join(REPO, "book", "道可道·道德经心法读本.html")
CH01 = "file://" + os.path.join(REPO, "read", "ch01.html")

PREP = """() => {
  try { localStorage.clear(); } catch(e) {}
  document.documentElement.setAttribute('data-rzk-theme','paper');
  const bar = document.querySelector('.rd-bar');
  if (bar) bar.style.display = 'none';
}"""

os.makedirs(SHOTS, exist_ok=True)

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)
    ctx = b.new_context(viewport={"width": 820, "height": 1180}, device_scale_factor=2)
    ctx.route("**miaoda.feishu.cn/**", lambda r: r.abort())
    pg = ctx.new_page()

    pg.goto(BOOK, wait_until="load"); pg.evaluate(PREP); pg.wait_for_timeout(300)
    pg.screenshot(path=os.path.join(OUT, "道德经·封面·纸底.png"),
                  clip={"x": 0, "y": 0, "width": 820, "height": 610})
    pg.screenshot(path=os.path.join(SHOTS, "01-cover.png"),
                  clip={"x": 0, "y": 0, "width": 820, "height": 610})

    pg.goto(CH01, wait_until="load"); pg.evaluate(PREP); pg.wait_for_timeout(300)
    pg.evaluate("window.scrollTo(0,0)"); pg.wait_for_timeout(100)
    pg.screenshot(path=os.path.join(OUT, "道德经·第一章·原文导读·纸底.png"),
                  clip={"x": 0, "y": 0, "width": 820, "height": 1180})
    pg.screenshot(path=os.path.join(SHOTS, "02-ch01-text.png"),
                  clip={"x": 0, "y": 0, "width": 820, "height": 1180})

    top = pg.evaluate("""() => {
      const f = document.querySelector('figure.yili-fig');
      if (!f) return 0;
      const y = f.getBoundingClientRect().top + window.scrollY;
      window.scrollTo(0, Math.max(0, y - 150));
      return y;
    }""")
    pg.wait_for_timeout(500)
    print("义理图 offsetY =", int(top))
    pg.screenshot(path=os.path.join(OUT, "道德经·第一章·义理图·纸底.png"),
                  clip={"x": 0, "y": 0, "width": 820, "height": 1180})
    pg.screenshot(path=os.path.join(SHOTS, "03-ch01-fig.png"),
                  clip={"x": 0, "y": 0, "width": 820, "height": 1180})
    b.close()

for d in (OUT, SHOTS):
    for f in sorted(os.listdir(d)):
        if f.startswith("道德经·") or f.startswith("0"):
            p = os.path.join(d, f)
            if os.path.isfile(p):
                print(os.path.relpath(p, REPO) if d == SHOTS else f, os.path.getsize(p) // 1024, "KB")
