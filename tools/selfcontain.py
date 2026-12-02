#!/usr/bin/env python3
"""离线自包含 + 首屏优先（幂等，可重复跑）

对 book/ 与 read/ 下的阅读页做三件事：
1. 外链字体（miaoda Noto Serif）改非阻塞：media=print + onload 切回，并给 noscript 兜底。
2. 相对路径 ../reader.css、../reader-toc.js、../reader.js 就地内联，单文件拷走不丢样式与目录。
3. 给章内义理图（内联 SVG）加 content-visibility:auto，屏外跳过渲染——254 幅不再一次性上屏。

为什么这么改：4.9 MB 单文件 + 254 幅内联 SVG 本身解析即重；
而 <link rel=stylesheet> 指向远端字体是 render-blocking，网络稍差就整屏白等，
这是「首屏一秒出字」的直接障碍。字体改为非阻塞后，系统宋体先出字，字体到了再替换。

用法：python3 tools/selfcontain.py [--check]
"""
import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
SELF_MARK = "<!-- selfcontain:v1 -->"
FONT_RE = re.compile(
    r'<link rel="stylesheet" href="https://miaoda\.feishu\.cn/fonts/css2[^"]*"\s*/>\s*\n?')
BLOCKING_FONT = (
    '<link rel="stylesheet" media="print" onload="this.media=\'all\'"\n'
    '      href="https://miaoda.feishu.cn/fonts/css2?family=Noto+Serif+SC:wght@400;600;700&display=swap" />\n'
    '<noscript><link rel="stylesheet" '
    'href="https://miaoda.feishu.cn/fonts/css2?family=Noto+Serif+SC:wght@400;600;700&display=swap" /></noscript>\n')

EXTRA_CSS = """
/* 离线自包含：义理图为内联 SVG，屏外先不渲染，回到视口再画 */
figure.yili-fig, .yili-fig, figure[id^="fig"]{content-visibility:auto;contain-intrinsic-size:auto 540px}
"""


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def write(p, s):
    with open(p, "w", encoding="utf-8") as f:
        f.write(s)


def selfcontain(path):
    s = read(path)
    changed = []

    if 'href="https://miaoda.feishu.cn/fonts/css2' in s:
        s2, n = FONT_RE.subn(BLOCKING_FONT, s)
        if n:
            s, changed = s2, changed + ["font-nonblocking"]

    for link, src, kind in (
        ('<link rel="stylesheet" href="../reader.css">', "reader.css", "css"),
        ('<script src="../reader-toc.js" defer></script>', "reader-toc.js", "js"),
        ('<script src="../reader.js" defer></script>', "reader.js", "js"),
    ):
        if link in s:
            body = read(os.path.join(REPO, src))
            if kind == "css":
                inline = "<style>\n/* inlined %s */\n%s\n</style>" % (src, body)
            else:
                inline = "<script>\n/* inlined %s */\n%s\n</script>" % (src, body)
            s = s.replace(link, inline)
            changed.append("inline:" + src)

    if SELF_MARK not in s:
        s = s.replace("</head>", "<style>%s</style>\n%s\n</head>" % (EXTRA_CSS, SELF_MARK), 1)
        changed.append("lazy-fig")

    if changed:
        write(path, s)
    return changed


def main():
    check = "--check" in sys.argv
    targets = sorted(glob.glob(os.path.join(REPO, "book", "*.html")))
    for p in targets:
        ch = selfcontain(p)
        rel = os.path.relpath(p, REPO)
        if check:
            print(("待处理" if ch else "已自包含"), rel, len(ch))
        elif ch:
            print("已处理", rel, "→", ", ".join(ch), "%.2f MB"
                  % (os.path.getsize(p) / 1048576))


if __name__ == "__main__":
    main()
