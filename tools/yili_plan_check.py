#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""落位判定的分布体检：章内顺序是否单调、落点是否在正文节（非导读/章指/原稿辑要）、同节堆叠情况。"""
import json
import os
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = {int(k): v for k, v in json.load(open(os.path.join(ROOT, 'data', 'yili-struct.json'), encoding='utf-8')).items()}
P = json.load(open(os.path.join(ROOT, 'data', 'yili-plan.json'), encoding='utf-8'))

FRONT = ('本章导读', '本章章指', '本章原文', '本章定宗', '核心词', '附：')
print('图数 %d / 结构 %d' % (len(P), sum(len(v['figs']) for v in D.values())))
issues = []
stacked = []
order_bad = []
for no in sorted(D):
    figs = D[no]['figs']
    items = sorted([(P[f['stem']]['sec'], f['stem']) for f in figs if f['stem'] in P])
    if len(items) != len(figs):
        issues.append('第%d章 未定 %d 幅' % (no, len(figs) - len(items)))
    # 顺序：stem 的自然顺序应与节序一致（正文中图按 stem 顺序出现）
    nat = [s for s in [f['stem'] for f in figs] if s in P]
    plan_order = [s for _, s in items]
    if nat != plan_order:
        order_bad.append('第%d章 落位顺序与图序不一：%s' % (no, ' > '.join(plan_order)))
    c = Counter(s for s, _ in items)
    for s, n in c.items():
        if n > 1:
            stacked.append('第%d章 第%d节「%s」×%d' % (no, s, D[no]['secs'][s]['t'][:16], n))
    for f in figs:
        if f['stem'] not in P:
            continue
        t = D[no]['secs'][P[f['stem']]['sec']]['t']
        if t.startswith(FRONT):
            issues.append('第%d章 %s 落在前段节「%s」' % (no, f['stem'], t[:12]))
        if t.startswith(('本章心法', '本章结语', '本章金句', '本章闭环', '儒道校准', '避坑要点', '专题对位', '模型对位')):
            issues.append('第%d章 %s 落在收尾节「%s」' % (no, f['stem'], t[:12]))
print('顺序全部单调：', not order_bad)
for x in order_bad:
    print(' ', x)
print('同节并列 %d 处：' % len(stacked))
for x in stacked:
    print(' ', x)
print('落点异常 %d 处：' % len(issues))
for x in issues:
    print(' ', x)
