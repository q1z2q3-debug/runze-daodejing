#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""义理图金句栏候选抽取：按 plan 的 ch/sec 定位节，从该节正文抽「本章原话」候选句。
输出 data/fig-jinju-candidates.tsv（stem/章/题/现金句/候选1..3），不改总目。
"""
import json, re, csv, sys

MD = 'book/道可道·道德经心法读本（全本）.md'
PLAN = 'data/yili-plan.json'
FIG = 'data/baseline-fig-jinju.tsv'
OUT = 'data/fig-jinju-candidates.tsv'

BAD = ('字源', '从「', '＝', '者，', '《', '》', '【', '】', '通行本', '帛书', '避', '讳', '校', '|', '本义', '读去声', '**')


def load_chapters():
    s = open(MD, encoding='utf-8').read()
    chs = {}
    for i, m in enumerate(re.finditer(r'^# 第[一二三四五六七八九十百]+章｜', s, re.M), 1):
        end = s.find('\n# 第', m.end())
        chs[i] = s[m.end(): end if end > 0 else len(s)]
    return chs


def section_text(chapter_text, title):
    # 节标题可能带 ** 包裹或 ## 前缀；用去符号后的文本定位
    key = re.sub(r'[\*#]', '', title).strip()
    idx = chapter_text.find(key)
    if idx < 0:
        # 退化：取标题主词（冒号前）
        key2 = key.split('：')[0].split('，')[0]
        idx = chapter_text.find(key2)
        if idx < 0:
            return ''
    start = chapter_text.find('\n', idx) + 1
    rest = chapter_text[start:]
    m = re.search(r'\n(?=\*\*[\u4e00-\u9fa5]+[、：])', rest)
    end = m.start() if m else len(rest)
    return rest[:end]


def sentences(text):
    out = []
    for raw in re.split(r'[。！？\n]', text):
        t = raw.strip().lstrip('>*- ').strip()
        if not t:
            continue
        if any(b in t for b in BAD):
            continue
        han = len(re.findall(r'[\u4e00-\u9fa5]', t))
        if han < 8 or han > 42:
            continue
        if t.startswith(('本章', '这一', '这里', '所以', '因此', '可见', '很多人', '有人说', '注意', '另外')):
            continue
        if t.endswith(('作', '也')) or '作「' in t:
            continue
        out.append(t + '。')
    return out


def main():
    plan = json.load(open(PLAN, encoding='utf-8'))
    fig = list(csv.reader(open(FIG, encoding='utf-8'), delimiter='\t'))[1:]
    chs = load_chapters()
    rows = []
    for r in fig:
        stem, ch, t, jin, inn = r[0], r[1], r[2], r[3], r[4]
        if inn == 'Y':
            continue
        p = plan.get(stem, {})
        sec_text = section_text(chs.get(int(ch), ''), p.get('t', ''))
        cands = sentences(sec_text)[:3]
        rows.append(([stem, ch, t, jin] + cands)[:7] + [''] * max(0, 7 - 4 - len(cands)))
    with open(OUT, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t')
        w.writerow(['stem', '章', '题', '现金句', '候选1', '候选2', '候选3'])
        w.writerows(rows)
    print('写出', OUT, len(rows), '条；无候选', sum(1 for r in rows if not r[4]))


if __name__ == '__main__':
    main()
