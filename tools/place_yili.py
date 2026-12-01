#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 254 幅义理图按 data/yili-plan.json 随文落位：母本 md 加占位，阅读版 HTML 拆单图。

幂等：先清掉两侧的全部旧落位（md 的 {{图：…}} 行、HTML 的 yili 块与 yili-fig 块），再按 plan 重插。
用法：
  python3 tools/place_yili.py --dry      # 只报匹配情况，不写盘
  python3 tools/place_yili.py            # 真写
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MD = os.path.join(ROOT, 'book', '道可道·道德经心法读本（全本）.md')
BOOK = os.path.join(ROOT, 'book', '道可道·道德经心法读本.html')
FIGS = os.path.join(ROOT, 'book', '义理图')
STYLE = os.path.join(ROOT, 'book', '义理图-总目.md')
PLAN = json.load(open(os.path.join(ROOT, 'data', 'yili-plan.json'), encoding='utf-8'))
DRY = '--dry' in sys.argv
CN = '一二三四五六七八九十'


def load_catalog():
    """从总目取 图 stem -> (题, 金句)，供 md 占位带题。"""
    import os
    p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'book', '义理图-总目.md')
    out = {}
    try:
        for line in open(p, encoding='utf-8'):
            m = re.match(r'\|\s*第[^|]*\|\s*`(\w+-\w+-\w+)\.svg`\s*\|\s*([^|]+?)\s*\|\s*([^|]*?)\s*\|', line)
            if m:
                out[m.group(1)] = (m.group(2).strip(), m.group(3).strip())
    except FileNotFoundError:
        pass
    return out

def cn2int(s):
    s = s.replace('第', '').replace('章', '')
    if s == '十':
        return 10
    if '十' in s:
        a, b = s.split('十')
        return (CN.index(a) + 1 if a else 1) * 10 + (CN.index(b) + 1 if b else 0)
    return CN.index(s) + 1


def meta():
    """总目表 → {stem: (题, 一句)}"""
    out = {}
    for ln in open(STYLE, encoding='utf-8'):
        if not ln.startswith('|'):
            continue
        cells = [c.strip() for c in ln.strip().strip('|').split('|')]
        stem = None
        for i, c in enumerate(cells):
            c2 = c.strip('`').strip()
            if c2.endswith('.svg'):
                c2 = c2[:-4]
            if re.match(r'^ch\d\d', c2):
                stem, tail = c2, cells[i + 1:]
                break
        if not stem or not tail or re.match(r'^ch\d\d', tail[0].strip('`')):
            continue
        title = tail[0]
        desc = ' '.join(tail[1:]) if len(tail) > 1 else ''
        m = re.search(r'读图一句：(.+?)\.?\s*\|?$', desc)
        one = m.group(1).strip().rstrip('。') if m else ''
        if not one and len(tail) == 2 and desc:
            one = desc.rstrip('。')
        if '旧稿已撤' in desc:
            continue
        out.setdefault(stem, (title, one))
    return out


def norm(t):
    return re.sub(r'[\s　]', '', t).replace('｜', '|')


# ---------- md 侧 ----------
def place_md(dry):
    src = open(MD, encoding='utf-8').read()
    # 清旧占位
    src2 = re.sub(r'\n\{+\{图：[^\}]*\}\}\n', '\n', src)
    src2 = re.sub(r'\{+\{图：[^\}]*\}\}\n?', '', src2)
    src2 = re.sub(r'\n\{图：.*?\}\n', '\n', src2)
    segs = [(m.start(), m.group(0)) for m in re.finditer(r'^# (第.+?章｜.*)$', src2, re.M)]
    miss, ok = [], 0
    out = []
    prev = 0
    bounds = []
    for i, (pos, line) in enumerate(segs):
        bounds.append((pos, cn2int(re.match(r'# 第(.+?)章', line).group(1))))
    for i, (pos, no) in enumerate(bounds):
        nxt = bounds[i + 1][0] if i + 1 < len(bounds) else len(src2)
        out.append(src2[prev:pos])
        seg = src2[pos:nxt]
        h2s = [(m.start(), m.group(1).strip()) for m in re.finditer(r'^## (.+)$', seg, re.M)]
        adds = []
        for stem, p in PLAN.items():
            if p['ch'] != no:
                continue
            target = p['t']
            hit = None
            for j, (sp, txt) in enumerate(h2s):
                if norm(txt) == norm(target) or norm(txt).startswith(norm(target)[:14]):
                    hit = j
                    break
            if hit is None:
                miss.append('%s→第%d章「%s」' % (stem, no, target))
                continue
            end = h2s[hit + 1][0] if hit + 1 < len(h2s) else len(seg)
            adds.append((end, stem))
            ok += 1
        for end, stem in sorted(adds, reverse=True):
            body = seg[:end].rstrip('\n')
            cat = load_catalog().get(stem)
            ph = '{{图：%s}}' % stem if not cat else '{{图：%s｜题：%s｜句：%s}}' % (stem, cat[0], cat[1])
            seg = body + '\n\n' + ph + '\n\n' + seg[end:]
        out.append(seg)
        prev = nxt
    out.append(src2[prev:])
    new = ''.join(out)
    print('[md] 落位 %d / %d，缺 %d' % (ok, len(PLAN), len(miss)))
    for x in miss[:20]:
        print('   miss', x)
    if not dry:
        open(MD, 'w', encoding='utf-8').write(new)
        print('[md] 已写：%d 字节（原 %d）' % (os.path.getsize(MD), len(src)))
    return ok, miss


# ---------- HTML 侧 ----------
def strip_blocks(html):
    """删 yili 容器块与 yili-fig 单图块（按标签深度配对，绝不跨块贪婪）。"""
    def cut(html, opener):
        while True:
            i = html.find(opener)
            if i < 0:
                return html
            depth = 0
            j = i
            while j < len(html):
                m = re.compile(r'<div\b|</div>').search(html, j)
                if not m:
                    return html
                depth += 1 if m.group(0).startswith('<div') else -1
                j = m.end()
                if depth == 0:
                    break
            k = j
            if html.startswith('\n', k):
                k += 1
            html = html[:i] + html[k:]
    html = cut(html, '<div class="yili">')
    # 单图块：figure 自带闭合
    html = re.sub(r'<figure class="yili-fig"[^>]*>.*?</figure>\n?', '', html, flags=re.S)
    return html


def fig_html(stem, no, sec_title, m, k, total):
    svg = open(os.path.join(FIGS, stem + '.svg'), encoding='utf-8').read()
    svg = re.sub(r'<\?xml[^>]*\?>', '', svg).strip()
    title, one = m.get(stem, (stem, ''))
    cap = '<b>%s</b>' % title
    if one:
        cap += '读图一句：%s。' % one
    return ('<figure class="yili-fig" data-ch="%02d" data-stem="%s">\n%s\n'
            '<figcaption><i>义理图 %d／%d · 承「%s」</i>%s</figcaption>\n</figure>\n'
            % (no, stem, svg, k, total, sec_title.replace('|', '｜'), cap))


def place_html(dry, m):
    html = open(BOOK, encoding='utf-8').read()
    html = strip_blocks(html)
    heads = list(re.finditer(r'<h1 id="第(.+?)章', html))
    # 章范围
    spans = []
    for i, x in enumerate(heads):
        spans.append((cn2int(x.group(1)), x.start(), heads[i + 1].start() if i + 1 < len(heads) else len(html)))
    ok, miss = 0, []
    inserts = []
    for no, a, b in spans:
        seg = html[a:b]
        h2s = [(x.start(), re.sub(r'<[^>]+>', '', x.group(1)).strip()) for x in re.finditer(r'<h2[^>]*>(.*?)</h2>', seg, re.S)]
        total = sum(1 for s, p in PLAN.items() if p['ch'] == no)
        k = 0
        for stem, p in PLAN.items():
            if p['ch'] != no:
                continue
            hit = None
            for j, (sp, txt) in enumerate(h2s):
                if norm(txt) == norm(p['t']) or norm(txt).startswith(norm(p['t'])[:14]):
                    hit = j
                    break
            if hit is None:
                miss.append('%s→第%d章「%s」' % (stem, no, p['t']))
                continue
            end = h2s[hit + 1][0] if hit + 1 < len(h2s) else len(seg)
            k += 1
            inserts.append((a + end, fig_html(stem, no, p['t'], m, k, total)))
            ok += 1
    for pos, block in sorted(inserts, reverse=True):
        seg = html[:pos].rstrip('\n')
        html = seg + '\n\n' + block + html[pos:]
    print('[html] 落位 %d / %d，缺 %d' % (ok, len(PLAN), len(miss)))
    for x in miss[:20]:
        print('   miss', x)
    if not dry:
        open(BOOK, 'w', encoding='utf-8').write(html)
        print('[html] 已写：%d 字节' % os.path.getsize(BOOK))
    return ok, miss


def css_once():
    html = open(BOOK, encoding='utf-8').read()
    if '.yili-fig{' in html:
        return
    css = """
.yili-fig{width:min(92vw,720px);margin:30px 0 36px calc(50% - min(46vw,360px));cursor:zoom-in}
.yili-fig svg{display:block;width:100%;height:auto;background:#F8F3E6;border:1px solid var(--line)}
.yili-fig figcaption{margin:10px auto 0;font-size:13px;line-height:1.85;color:var(--muted);max-width:520px}
.yili-fig figcaption b{display:block;color:var(--ink);font-weight:600;letter-spacing:.08em;margin-bottom:3px}
.yili-fig figcaption i{display:block;font-style:normal;font-size:11px;letter-spacing:.12em;color:var(--ochre);margin-bottom:5px}
.yili-fig.zoom{position:fixed;inset:0;z-index:80;margin:0;padding:16px;cursor:zoom-out;background:#F5F2ED;display:flex;align-items:center;justify-content:center}
.yili-fig.zoom svg{width:auto;height:92vh;max-width:96vw;border:none}
.yili-fig.zoom figcaption{display:none}
[data-rzk-theme="night"] .yili-fig svg,[data-rzk-theme="night"] .yili-fig.zoom svg{filter:brightness(.46) contrast(1.06)}
[data-rzk-theme="night"] .yili-fig svg{border-color:#3A342C}
@media(max-width:520px){.yili-fig figcaption{font-size:12.5px}}
"""
    html = html.replace('</style>', css + '</style>', 1)
    # zoom 脚本覆盖两类块
    if '.yili-fig",' not in html and 'yili-fig' not in html.split('<script id="yiliZoom">')[-1][:400]:
        html = html.replace('document.querySelectorAll(".yili figure")',
                            'document.querySelectorAll(".yili figure, .yili-fig")')
    open(BOOK, 'w', encoding='utf-8').write(html)
    print('[css] 已补 yili-fig 样式')


if __name__ == '__main__':
    mt = meta()
    print('总目题解 %d 条' % len(mt))
    a, ma = place_md(DRY)
    b, mb = place_html(DRY, mt)
    if not DRY:
        css_once()
    print('合计 落位 md %d / html %d / 计划 %d' % (a, b, len(PLAN)))
