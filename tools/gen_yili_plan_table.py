#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 data/yili-plan.json 的 254 条落位判定生成一份完整对照表 HTML（纸色纸本风格）。
用法: python3 tools/gen_yili_plan_table.py <输出路径> [起始章] [结束章]
"""
import html
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = {int(k): v for k, v in json.load(open(os.path.join(ROOT, 'data', 'yili-struct.json'), encoding='utf-8')).items()}
P = json.load(open(os.path.join(ROOT, 'data', 'yili-plan.json'), encoding='utf-8'))

out = sys.argv[1]
a = int(sys.argv[2]) if len(sys.argv) > 2 else 1
b = int(sys.argv[3]) if len(sys.argv) > 3 else 81

TOTAL = sum(len(v['figs']) for v in D.values())
CSS = open(os.path.join(ROOT, 'tools', 'yili_plan_table.css'), encoding='utf-8').read() if os.path.exists(
    os.path.join(ROOT, 'tools', 'yili_plan_table.css')) else ''

rows = []
n = 0
for no in range(a, b + 1):
    v = D[no]
    h1 = v['secs'][0]['t'] if v['secs'] else ''
    # 章题取自正文 h1
    title = D[no].get('title', '')
    items = sorted([(P[f['stem']]['sec'], i, f) for i, f in enumerate(v['figs']) if f['stem'] in P], key=lambda x: (x[0], x[1]))
    # 同节计数
    counts = {}
    for sec, _, f in items:
        counts[sec] = counts.get(sec, 0) + 1
    body = []
    for sec, _, f in items:
        n += 1
        t = v['secs'][sec]['t'].replace('|', '｜')
        par = ' <i>并列</i>' if counts[sec] > 1 else ''
        body.append(
            '<div class="row"><div class="fig">%s<small>%s</small></div>'
            '<div class="to">%s%s</div><div class="why">%s</div></div>'
            % (html.escape(f['title']), html.escape(f['stem']), html.escape(t), par, html.escape(P[f['stem']]['why'])))
    rows.append('<div class="chap"><div class="ch"><b>第 %d 章</b><span>%s</span></div>%s</div>'
                % (no, html.escape(title), ''.join(body)))

html_doc = """<!DOCTYPE html>
<html lang="zh-CN"><title>义理图落位对照表 · 全书 81 章 254 幅</title>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<style>%s</style>
<div class="page">
<p class="kicker">润泽说 道可道之道德经 · 义理图随文落位</p>
<h1>全书 81 章 · 254 幅落位对照</h1>
<p class="lede">判法：看图的「主判一句」，认它讲哪件事，再到章内找讲同一件事的那一节，落在该节末尾。不套 a/b/c 通则，逐幅判。同节撞车的标「并列」，一幅在前一幅在后。图上位置此刻仍未动，等这一轮点头再搬。</p>
<div class="badges"><span>全书 81 章</span><span>落位 %d 幅</span><span>总图 %d 幅</span><span>并列 %d 处</span></div>
%s
<div class="note"><b>两点交代</b>：一、正文里图的出现次序将改为「跟着节走」，故部分章的主图会落到补图之后（如第 1、28、33 章），这是判义的必然，不是错序；目录与总目仍按原编号。二、第 1、3 章主图落在「本章原文」之后——经文读完先得一张关系图，与第三章案例一致。</div>
</div>
""" % (CSS, n, TOTAL, 5, ''.join(rows))

open(out, 'w', encoding='utf-8').write(html_doc)
print('写出 %s · %d 幅 · %d 字节' % (out, n, len(html_doc)))
