#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把落位判定合并进 data/yili-plan.json。
用法: python3 tools/yili_plan_add.py <判定文件.json>
判定文件格式: {"stem": [章号, 节索引, "理由"], ...}（stem 为 ch03-shang-ji-guo-du 这类主干名）
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = {int(k): v for k, v in json.load(open(os.path.join(ROOT, 'data', 'yili-struct.json'), encoding='utf-8')).items()}
P = os.path.join(ROOT, 'data', 'yili-plan.json')
plan = json.load(open(P, encoding='utf-8')) if os.path.exists(P) else {}

add = json.load(open(sys.argv[1], encoding='utf-8'))
bad = []
for stem, v in add.items():
    no, idx, why = v
    figs = D[no]['figs']
    if not any(f['stem'] == stem for f in figs):
        bad.append('missing:' + stem); continue
    secs = D[no]['secs']
    if idx >= len(secs):
        bad.append('secidx:' + stem); continue
    plan[stem] = {'ch': no, 'sec': idx, 't': secs[idx]['t'], 'why': why}
json.dump(plan, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
chaps = sorted({v['ch'] for v in plan.values()})
print('已定 %d 幅 · 覆盖 %d 章（%d–%d）%s' % (len(plan), len(chaps), chaps[0], chaps[-1], (' 异常:' + ','.join(bad)) if bad else ''))
