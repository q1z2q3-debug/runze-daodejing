#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按章切分阅读页：read/chNN.html（单文件、零外链、图随文、手机底栏）。

动机：整本阅读版约 310 万像素高（254 幅内联 SVG 撑起来），手机上下滑动极难，
浏览器在高偏移处还会空白。按章切成 81 页，每页一章正文（含随文义理图），
一屏一屏读得下去；底栏四键（上章／章目／下章／顶部）另加字号与夜间。

用法：python3 tools/split_read_pages.py [--only 03] [--dry]
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOOK = os.path.join(ROOT, 'book', '道可道·道德经心法读本.html')
OUT = os.path.join(ROOT, 'read')
CN = '零一二三四五六七八九'


def cn2int(s):
    s = s.replace('第', '').replace('章', '')
    if '十' in s:
        a, _, b = s.partition('十')
        return (CN.index(a) if a else 1) * 10 + (CN.index(b) if b else 0)
    return CN.index(s)


def zh(n):
    d = CN
    if n < 10:
        return d[n]
    t, o = divmod(n, 10)
    return ('' if t == 1 else d[t]) + '十' + (d[o] if o else '')


BAR = """
<div class="rd-bar">
  <a class="rd-b" data-k="prev" href="#">上 章</a>
  <a class="rd-b" href="index.html">章 目</a>
  <a class="rd-b" data-k="next" href="#">下 章</a>
  <button class="rd-b" id="rdFont" type="button">Aa</button>
  <button class="rd-b" id="rdNight" type="button">夜</button>
  <a class="rd-b" href="#top">顶 部</a>
</div>
<a id="top"></a>
<script>
(function () {
  var p = document.body.dataset.prev, n = document.body.dataset.next;
  if (p) document.querySelector('[data-k=prev]').href = p; else document.querySelector('[data-k=prev]').style.visibility = 'hidden';
  if (n) document.querySelector('[data-k=next]').href = n; else document.querySelector('[data-k=next]').style.visibility = 'hidden';
  var i = +(localStorage.getItem('rd-fs') || 0);
  function apply() {
    if (i === 0) { document.documentElement.style.removeProperty('font-size'); }
    else { document.documentElement.style.fontSize = [0, 17, 19][i] + 'px'; }
    localStorage.setItem('rd-fs', i);
  }
  apply();
  document.getElementById('rdFont').onclick = function () { i = (i + 1) % 3; apply(); };

  // 夜间模式（沿用整本页 data-rzk-theme，localStorage 记忆）
  var th = localStorage.getItem('rd-th') || 'paper';
  function applyTheme() {
    document.documentElement.dataset.rzkTheme = th;
    localStorage.setItem('rd-th', th);
    document.getElementById('rdNight').textContent = th === 'night' ? '昼' : '夜';
  }
  applyTheme();
  document.getElementById('rdNight').onclick = function () { th = th === 'night' ? 'paper' : 'night'; applyTheme(); };
})();
</script>
"""

CSS = """
.rd-bar{position:sticky;bottom:0;z-index:60;display:flex;gap:2px;align-items:stretch;
 background:rgba(248,243,230,.96);border-top:1px solid var(--line);backdrop-filter:blur(6px);
 font-family:'Noto Sans CJK SC',sans-serif;font-size:13px;letter-spacing:2px}
.rd-bar a,.rd-bar button{flex:1;text-align:center;padding:12px 0 13px;color:var(--seal);
 text-decoration:none;border:0;background:none;font:inherit;cursor:pointer;-webkit-tap-highlight-color:transparent}
.rd-bar a:active,.rd-bar button:active{background:#EFE7D5}
[data-rzk-theme=night] .rd-bar{background:rgba(24,22,19,.96);border-top-color:#3A342C}
[data-rzk-theme=night]{background:#1B1915;color:#C9C2B4}

body{padding-bottom:0}
main{max-width:34rem;margin:0 auto;padding:3rem 1.6rem 6.8rem}
@media(min-width:900px){main{max-width:36rem;padding:3.4rem 2.6rem 7.2rem}}
@media(max-width:380px){main{padding:2.6rem 1.35rem 6.4rem}}
@media(min-width:900px){.rd-bar{position:static}}
main>p,main>blockquote,main>ul,main>ol{max-width:32rem;margin-left:auto;margin-right:auto}
p{font-size:1.02rem;line-height:1.98;margin:0 0 1.1rem;letter-spacing:.012em}
main>p[align="center"]{font-size:.88rem;line-height:1.95;letter-spacing:.05em;margin:1.05rem 0 1.45rem;text-wrap:balance}
h1{font-size:1.5rem;line-height:1.6;margin:1.2rem 0 1.25rem;letter-spacing:.16em}
h2{font-size:1.08rem;line-height:1.75;margin:2.8rem 0 1.05rem;padding-bottom:.6rem;letter-spacing:.08em}
h3{font-size:1.02rem;margin:2.2rem 0 .7rem;line-height:1.8}
blockquote{margin:1.5rem auto;padding:.35rem 1.1rem .35rem 1.25rem;line-height:1.98;max-width:32rem}
.yili-fig{width:min(94%,660px);margin:2.1rem auto 2.7rem}
.yili-fig figcaption{margin:.85rem auto 0;line-height:1.95;font-size:.86rem;padding:0 .5rem;letter-spacing:.01em}
.yili-fig svg{border-radius:2px}
table{font-size:.88rem}
table td,table th{padding:.42rem .5rem}
table{display:table;width:100%}
.foot{margin-top:3.4rem}
"""


def main():
    only = None
    for i, a in enumerate(sys.argv):
        if a == '--only':
            only = int(sys.argv[i + 1])
    dry = '--dry' in sys.argv
    s = open(BOOK, encoding='utf-8').read()
    styles = '\n'.join(re.findall(r'<style>.*?</style>', s, flags=re.S))
    body = s[s.index('<body>'):s.index('</body>')]
    allh = [m.start() for m in re.finditer(r'<h1 ', body)]
    heads = [(m.start(), m.group(0)) for m in re.finditer(r'<h1 id="第[^"]+章[^"]*">', body)]
    chapters = []
    for k, (pos, h) in enumerate(heads):
        nxt_h = min([p for p in allh if p > pos] or [len(body)])
        end = nxt_h
        n = cn2int(re.search(r'第(.)+?章', body[pos:pos + 40]).group(0).split('｜')[0])
        # 章标题：h1 后紧跟的文字
        seg = body[pos:end]
        t = re.search(r'<h1[^>]*>(.*?)</h1>', seg, flags=re.S)
        title = re.sub(r'<[^>]+>', '', t.group(1)).strip()
        chapters.append({'n': n, 'title': title, 'html': seg})
    chapters.sort(key=lambda c: c['n'])
    os.makedirs(OUT, exist_ok=True)
    links = []
    for idx, c in enumerate(chapters):
        n = c['n']
        prev = 'ch%02d.html' % chapters[idx - 1]['n'] if idx > 0 else ''
        nxt = 'ch%02d.html' % chapters[idx + 1]['n'] if idx + 1 < len(chapters) else ''
        links.append('<li><a href="ch%02d.html">%d｜%s</a></li>' % (n, n, c['title'].split('｜')[-1]))
        if only and n != only:
            continue
        page = f"""<!DOCTYPE html>
<html lang="zh-CN" data-rzk-theme="paper"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>润泽说 道可道之道德经 · {c['title']}</title>
{styles}
<style>{CSS}</style></head>
<body data-prev="{prev}" data-next="{nxt}"><main>{c['html']}</main>
{BAR}</body></html>"""
        if not dry:
            open(os.path.join(OUT, 'ch%02d.html' % n), 'w', encoding='utf-8').write(page)
        print('ch%02d.html %d B  %s' % (n, len(page.encode()), c['title']))
    if not only and not dry:
        toc = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>润泽说 道可道之道德经 · 分章阅读</title>
{styles}
<style>body{{padding:24px 18px 60px}}ol{{padding-left:1.4em}}li{{margin:9px 0;font-size:15px}}
a{{color:var(--ink);text-decoration:none;border-bottom:1px dotted var(--line)}}h1{{font-size:20px;font-weight:400;letter-spacing:1px}}</style>
</head><body><h1>分章阅读 · 八十一章</h1><ol>{''.join(links)}</ol></body></html>"""
        open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8').write(toc)
        print('index.html', len(toc.encode()), 'B  章数', len(chapters))


if __name__ == '__main__':
    main()
