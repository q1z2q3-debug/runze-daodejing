#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""基线固化：v2.13.1→v3.0 增量流程的第 1 步。

产出（全部落仓库，勿放 /tmp）：
  data/baseline.json          每章字符/心法/节名/篇幅分布 + 禅卡不变量
  data/baseline-jinju.tsv     81 行：章号 / 章题 / 本章金句首句
  data/baseline-fig-jinju.tsv 254 行：图 stem / 题 / 总目金句 / 是否出现在本章正文
用法：python3 tools/baseline_audit.py
"""
import json
import os
import re
import statistics

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MD = os.path.join(ROOT, 'book', '道可道·道德经心法读本（全本）.md')
INV = os.path.join(ROOT, 'book', '义理图-总目.md')
OUT = os.path.join(ROOT, 'data')

CN = '零一二三四五六七八九'
STD = ['本章章指', '本章定宗', '核心词', '儒道校准', '避坑要点', '本章心法', '本章结语', '本章金句', '本章闭环']


def cn2int(s):
    s = s.replace('第', '').replace('章', '').strip()
    m = re.search(r'[零一二三四五六七八九十百]+', s)
    s = m.group(0) if m else ''
    if not s:
        return 0
    if '百' in s:
        return 100
    if '十' in s:
        a, _, b = s.partition('十')
        return (CN.index(a) if a else 1) * 10 + (CN.index(b) if b else 0)
    return CN.index(s)


PUNC = '，。；：、！？「」『』‘’“”（）()《》〈〉—…·,.;:!?"\' '


def norm(s):
    return ''.join(c for c in s if c not in PUNC)


def main():
    md = open(MD, encoding='utf-8').read()
    heads = [(m.start(), m.group(1)) for m in re.finditer(r'(?m)^# (第[^\n]*?章)｜([^\n]*)', md)]
    allh = [m.start() for m in re.finditer(r'(?m)^# ', md)]
    chapters = []
    for pos, name in heads:
        n = cn2int(name)
        end = min([p for p in allh if p > pos] or [len(md)])
        seg = md[pos:end]
        secs = re.findall(r'(?m)^## ([^\n]+)', seg)
        title = re.sub(r'^#\s*第[^\n]*?章｜', '', seg.splitlines()[0]).strip()
        chars = len(re.sub(r'\s', '', seg))
        chars_raw = len(seg)
        # 心法：行数与「条」数（条＝连续 > 行被单个 > 分隔的块）
        xm = re.search(r'(?m)^## 本章心法\n(.*?)(?=\n## )', seg, re.S)
        xl = xi = 0
        if xm:
            blk = xm.group(1)
            xl = len([l for l in blk.splitlines() if l.startswith('>') and l.strip('> ').strip()])
            xi = len(re.findall(r'(?m)^>\s*\*\*心\s*法\*\*', blk)) or len(
                [b for b in re.split(r'(?m)^>\s*$', blk) if re.search(r'(?m)^>', b)])
        jj = re.search(r'(?m)^## 本章金句\n(.*?)(?=\n## |\Z)', seg, re.S)
        first_j = ''
        if jj:
            for l in jj.group(1).splitlines():
                if l.startswith('> ') and l.strip('> ').strip():
                    first_j = l.strip('> ').strip()
                    break
        chapters.append({'n': n, 'title': title, 'chars': chars, 'chars_raw': chars_raw, 'sections': secs,
                         'xinfa_lines': xl, 'xinfa_items': xi,
                         'std_missing': [x for x in STD if not any(x in s for s in secs)],
                         'jinju': first_j})

    chapters.sort(key=lambda c: c['n'])
    assert len(chapters) == 81, '章数 %d' % len(chapters)

    # 总目：254 幅
    inv = open(INV, encoding='utf-8').read()
    figs = []
    for l in inv.splitlines():
        m = re.match(r'\| (第[^|]+章) \| `([^`]+)` \| ([^|]+) \| (.+) \|$', l.strip())
        if m:
            figs.append({'ch': cn2int(m.group(1)), 'stem': m.group(2).replace('.svg', ''),
                         'title': m.group(3).strip(), 'gold': m.group(4).strip()})
    miss = []
    other_ch = []
    for m2 in re.finditer(r'(?m)^# (第[^\n]*?章)｜', md):
        nxt = min([p for p in allh if p > m2.start()] or [len(md)])
        other_ch.append(md[m2.start():nxt])
    for f in figs:
        ch = next((c for c in chapters if c['n'] == f['ch']), None)
        body = norm(''.join([c for c in md if True])) if False else None
        seg = md[[m.start() for m in re.finditer(r'(?m)^# (第[^\n]*?章)｜', md)][f['ch'] - 1]:
                 min([m.start() for m in re.finditer(r'(?m)^# ', md) if m.start() >
                      [m.start() for m in re.finditer(r'(?m)^# (第[^\n]*?章)｜', md)][f['ch'] - 1]] or [len(md)])]
        ng = norm(f['gold'])
        f['in_ch'] = ng in norm(seg)
        f['in_other'] = (not f['in_ch']) and any(ng in norm(o) for o in other_ch)
        f['nowhere'] = (not f['in_ch']) and (not f['in_other'])
        if not f['in_ch']:
            miss.append(f['stem'])

    # 禅卡：156 张
    cm = re.search(r'(?m)^# 附录十三.*?(?=^# )', md, re.S)
    cards = []
    if cm:
        lines = cm.group(0).splitlines()
        i = 0
        while i < len(lines):
            l = lines[i].strip()
            if re.match(r'\| [0-9]{3}·', l):
                buf = l
                while not buf.endswith('|') and i + 1 < len(lines):
                    i += 1
                    buf += ' ' + lines[i].strip()
                m = re.match(r'\| ([0-9]{3})·([^|]+) \| ([^|]+) \| ([^|]+) \|', buf)
                if m:
                    cards.append({'no': m.group(1), 'ch': cn2int(m.group(2)),
                                  'front': m.group(3).strip(),
                                  'cols': buf.count('|') - 1})
            i += 1
    def card_norm(x):
        x = re.sub(r'」\s*[「]?\s*(两本同|一本作|底本作)[^」]*$', '', x)
        return norm(x)

    dup = {}
    for c in cards:
        dup.setdefault((c['ch'], card_norm(c['front'])), []).append(c['no'])
    dup_list = [v for v in dup.values() if len(v) > 1]

    chars_list = [c['chars'] for c in chapters]
    base = {
        'version': open(os.path.join(ROOT, 'VERSION')).read().strip(),
        'chapters': len(chapters),
        'chars_total': sum(chars_list),
        'chars_raw_total': sum(c['chars_raw'] for c in chapters),
        'chars_median': int(statistics.median(chars_list)),
        'chars_min': min(chars_list), 'chars_max': max(chars_list),
        'chars_min_ch': min(chapters, key=lambda c: c['chars'])['n'],
        'chars_max_ch': max(chapters, key=lambda c: c['chars'])['n'],
        'under_8000': [c['n'] for c in chapters if c['chars'] < 8000],
        'over_25000': [c['n'] for c in chapters if c['chars'] > 25000],
        'xinfa_lines_hist': {str(k): sum(1 for c in chapters if c['xinfa_lines'] == k) for k in
                             sorted({c['xinfa_lines'] for c in chapters})},
        'xinfa_items_hist': {str(k): sum(1 for c in chapters if c['xinfa_items'] == k) for k in
                             sorted({c['xinfa_items'] for c in chapters})},
        'std_missing': {str(c['n']): c['std_missing'] for c in chapters if c['std_missing']},
        'per_chapter': [{k: c[k] for k in ('n', 'title', 'chars', 'chars_raw', 'xinfa_lines', 'xinfa_items')}
                        for c in chapters],
        'figs': len(figs),
        'fig_gold_not_in_chapter': miss,
        'fig_gold_not_in_chapter_n': len(miss),
        'fig_gold_other_chapter': [f['stem'] for f in figs if f.get('in_other')],
        'fig_gold_nowhere': [f['stem'] for f in figs if f.get('nowhere')],
        'xinfa_three_ch': [c['n'] for c in chapters if c['xinfa_items'] == 3],
        'cards': len(cards),
        'card_dup_front': dup_list,
        'card_numbers_ok': [c['no'] for c in cards] == ['%03d' % i for i in range(1, 157)],
    }
    os.makedirs(OUT, exist_ok=True)
    json.dump(base, open(os.path.join(OUT, 'baseline.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    with open(os.path.join(OUT, 'baseline-jinju.tsv'), 'w', encoding='utf-8') as f:
        f.write('章\t章题\t金句首句\n')
        for c in chapters:
            f.write('%d\t%s\t%s\n' % (c['n'], c['title'], c['jinju']))
    with open(os.path.join(OUT, 'baseline-fig-jinju.tsv'), 'w', encoding='utf-8') as f:
        f.write('stem\t章\t题\t总目金句\t在本章正文\n')
        for g in figs:
            f.write('%s\t%d\t%s\t%s\t%s\n' % (g['stem'], g['ch'], g['title'], g['gold'],
                                              'Y' if g['in_ch'] else 'N'))

    print('章 %d ｜ 字符 %d ｜ 中位 %d ｜ 最短 第%d章 %d ｜ 最长 第%d章 %d'
          % (base['chapters'], base['chars_total'], base['chars_median'],
             base['chars_min_ch'], base['chars_min'], base['chars_max_ch'], base['chars_max']))
    print('不足 8000：', base['under_8000'])
    print('心法 行数分布', base['xinfa_lines_hist'], '｜条数分布', base['xinfa_items_hist'])
    print('标准节缺失章节数', len(base['std_missing']), list(base['std_missing'].items())[:4])
    print('图 %d ｜ 金句不在本章 %d（引别章 %d / 全书无 %d）'
          % (len(figs), len(miss), len(base['fig_gold_other_chapter']), len(base['fig_gold_nowhere'])))
    print('禅卡 %d ｜ 编号连续 %s ｜ 同章正面重复 %d 组 %s'
          % (len(cards), base['card_numbers_ok'], len(dup_list), dup_list[:3]))


if __name__ == '__main__':
    main()
