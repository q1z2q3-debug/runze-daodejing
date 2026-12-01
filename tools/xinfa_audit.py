#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""心法实况盘点：逐章输出真实组数（> **心 法** 出现次数）、引用行数、是否缺第 4 条。
输出 data/xinfa-audit.tsv，供逐章补条用（不再依赖汇总口径）。
"""
import re, csv, os

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MD = os.path.join(REPO, 'book', '道可道·道德经心法读本（全本）.md')
OUT = os.path.join(REPO, 'data', 'xinfa-audit.tsv')
CN = '一二三四五六七八九十'


def cn2int(c):
    if c == '十':
        return 10
    if c.startswith('十'):
        return 10 + CN.index(c[1]) + 1
    if '十' in c:
        a, b = c.split('十')
        return CN.index(a) + 1 + (10 if not b else 10 + CN.index(b) + 1) if b else 10
    return CN.index(c) + 1


def main():
    s = open(MD, encoding='utf-8').read()
    heads = [(m.start(), m.group(1)) for m in re.finditer(r'^# 第([一二三四五六七八九十百]+)章｜', s, re.M)]
    rows = []
    for k, (pos, cn) in enumerate(heads):
        end = heads[k + 1][0] if k + 1 < len(heads) else len(s)
        seg = s[pos:end]
        a = seg.find('## 本章心法')
        if a < 0:
            rows.append([cn, '缺节', '-', '-']); continue
        b = seg.find('\n## ', a + 3)
        block = seg[a:(b if b > 0 else len(seg))]
        n = block.count('> **心 法**')
        lines = len([l for l in block.splitlines() if l.startswith('>') and l.strip() != '>'])
        need = '缺1条' if n == 3 else ('已足' if n >= 4 else '待定')
        rows.append([cn, n, lines, need])
    with open(OUT, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t')
        w.writerow(['章', '心法组数', '引用行数', '需补'])
        w.writerows(rows)
    from collections import Counter
    c = Counter(r[1] for r in rows)
    print('写出', OUT, len(rows), '章；组数分布', dict(c))
    print('真缺第4条（组数=3）：', '、'.join(r[0] for r in rows if r[1] == 3))
    print('已足（≥4）：', len([r for r in rows if isinstance(r[1], int) and r[1] >= 4]), '章')


if __name__ == '__main__':
    main()
