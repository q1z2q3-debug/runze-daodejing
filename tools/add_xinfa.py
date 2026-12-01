#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""逐章补第 4 条心法：单章处理 + 逐章校验 + 失败即回滚该章，绝不整批推。
用法：python3 tools/add_xinfa.py 十七 十八 ...
"""
import sys, os, json

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MD = os.path.join(REPO, 'book', '道可道·道德经心法读本（全本）.md')

LINES = {
    '十七': '最上一级不靠感念维系，靠的是从未失信：话说得少，事做成了，人只说「我自然」。',
    '十八': '标举什么，就暴露缺了什么；先看被举起的那块牌子，再看牌子背后的空。',
    '三十一': '兵器可以借，不可以住；打完还住在里面的人，是替那场仗记功。',
    '三十四': '不主，所以不必戒；衣养万物而不站到万物前面，大就自己长成。',
    '六十三': '把难先画出来，难就长不大；轻许的诺，往往先输在自己嘴里。',
    '六十四': '未兆时动手最省力，将成时松手最要紧；慎终如始，是这两件事同一句。',
}


def sect_bounds(s, ch):
    i = s.find('# 第%s章｜' % ch)
    if i < 0:
        return None
    nxt = s.find('\n# 第', i + 2)
    end_ch = nxt if nxt > 0 else len(s)
    a = s.find('## 本章心法', i, end_ch)
    if a < 0:
        return None
    b = s.find('\n## ', a + 3)
    b = end_ch if b < 0 or b > end_ch else b
    return a, b


def main(chs):
    s = open(MD, encoding='utf-8').read()
    origin = s
    log = []
    for ch in chs:
        line = LINES.get(ch)
        if not line:
            log.append((ch, 'SKIP', '无文案'))
            continue
        try:
            r = sect_bounds(s, ch)
        except Exception as e:
            log.append((ch, 'FAIL', '定位异常 %s' % e))
            continue
        if not r:
            log.append((ch, 'FAIL', '找不到 本章心法 节'))
            continue
        a, b = r
        seg = s[a:b]
        n_old = seg.count('> **心 法**')
        rows_old = len([l for l in seg.splitlines() if l.startswith('>')])
        last = seg.rstrip().split('\n')
        body = seg.rstrip('\n')
        new_seg = body + '\n>\n> **心 法**\n> ' + line + '\n\n'
        s = s[:a] + new_seg + s[b:]
        r2 = sect_bounds(s, ch)
        seg2 = s[r2[0]:r2[1]]
        n_new = seg2.count('> **心 法**')
        rows_new = len([l for l in seg2.splitlines() if l.startswith('>')])
        # 只给「3 条」的章补第 4 条；4 条以上不重复加
        ok = (n_old == 3) and (n_new == 4) and (s.count(line) >= 1)
        if not ok:
            s = s[:a] + seg + s[r2[0] + len(seg2):] if False else s
            # 单章回滚：用原始段替换回
            s = s[:a] + seg + s[a + len(new_seg):]
            log.append((ch, 'ROLLBACK', f'条 {n_old}→{n_new}'))
        else:
            log.append((ch, 'OK', f'条 {n_old}→{n_new}'))
    open(MD, 'w', encoding='utf-8').write(s)
    for ch, st, d in log:
        print(('  [OK] ' if st == 'OK' else '  [' + st + '] ') + ch + ' ' + d)


if __name__ == '__main__':
    main(sys.argv[1:] or list(LINES))
