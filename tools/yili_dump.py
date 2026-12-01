#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""打印某段章节的节名与图判据，供落位判定阅读。用法: python3 tools/yili_dump.py 21 30"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = {int(k): v for k, v in json.load(open(os.path.join(ROOT, 'data', 'yili-struct.json'), encoding='utf-8')).items()}
a = int(sys.argv[1]); b = int(sys.argv[2])
for no in range(a, b + 1):
    v = D[no]
    print('== 第%d章' % no)
    segs = []
    for i, s in enumerate(v['secs']):
        if s['t'].startswith(('附：', '本章闭环')):
            continue
        segs.append('%d%s' % (i, s['t'][:14]))
    print('  节: ' + ' | '.join(segs))
    for f in v['figs']:
        print('  *%s「%s」：%s' % (f['stem'], f['title'], f['head'][:60]))
