#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""导出正文的章—节结构与义理图元数据，供落位判定使用（只读，不改正文）。
输出 data/yili-struct.json：{no: {secs:[{t,body,start}], figs:[{stem,title,one,head}]}}
"""
import glob
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOOK = os.path.join(ROOT, 'book', '道可道·道德经心法读本.html')
FIGS = os.path.join(ROOT, 'book', '义理图')
CN = '一二三四五六七八九十'


def cn2int(t):
    t = t.replace('第', '')
    if t == '十':
        return 10
    if '十' in t:
        a, b = t.split('十')
        return (CN.index(a) + 1 if a else 1) * 10 + (CN.index(b) + 1 if b else 0)
    return CN.index(t) + 1


def clean(x):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', x)).strip()


def main():
    S = open(BOOK, encoding='utf-8').read()
    h1 = list(re.finditer(r'<h1 id="第(.+?)章', S))
    out = {}
    for i, m in enumerate(h1):
        no = cn2int(m.group(1))
        ttl = re.sub(r'<[^>]+>', '', S[m.start():S.find('</h1>', m.start())]).strip()
        end = h1[i + 1].start() if i + 1 < len(h1) else len(S)
        seg = S[m.start():end]
        secs = []
        for x in re.finditer(r'<h2[^>]*>(.*?)</h2>', seg):
            nx = seg.find('<h2', x.end())
            secs.append({'t': clean(x.group(1)),
                         'body': clean(seg[x.end(): nx if nx > 0 else len(seg)])[:4000],
                         'start': m.start() + x.start()})
        caps = [clean(c) for c in re.findall(r'<figcaption>(.*?)</figcaption>', seg, re.S)]
        stems = sorted([os.path.basename(f)[:-4] for f in glob.glob(os.path.join(FIGS, 'ch%02d*.svg' % no))],
                       key=lambda k: (0 if re.match(r'^ch\d\d-', k) else 1, k))
        figs = []
        for st, cap in zip(stems, caps):
            title = re.sub(r'读图一句：.*$', '', cap).strip()
            one = re.search(r'读图一句：(.+)$', cap)
            head = ''
            p = os.path.join(FIGS, st + '.svg')
            if os.path.exists(p):
                tx = [t.strip() for t in re.findall(r'<text[^>]*>([^<]+)</text>', open(p, encoding='utf-8').read()) if t.strip()]
                head = ' / '.join(tx[1:3])[:120]
            figs.append({'stem': st, 'title': title, 'one': (one.group(1).strip() if one else ''), 'head': head})
        out[no] = {'title': ttl, 'secs': secs, 'figs': figs}
    dst = os.path.join(ROOT, 'data', 'yili-struct.json')
    json.dump(out, open(dst, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('章 %d · 节 %d · 图 %d → data/yili-struct.json'
          % (len(out), sum(len(v['secs']) for v in out.values()), sum(len(v['figs']) for v in out.values())))


if __name__ == '__main__':
    main()
