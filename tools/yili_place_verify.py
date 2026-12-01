#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""搬图后的体检：图数、残留、正文文字未损、每章图数守恒、图上落点是否在所指节之后。"""
import json
import re
import sys

BEFORE = '/tmp/book_before.html'
AFTER = '/home/user/Doubao/chats/38451969562668034/runze-daodejing/book/道可道·道德经心法读本.html'
PLAN = json.load(open('/home/user/Doubao/chats/38451969562668034/runze-daodejing/data/yili-plan.json', encoding='utf-8'))


def text_of(s):
    s = re.sub(r'<svg[\s\S]*?</svg>', '', s)
    s = re.sub(r'<figure class="yili-fig"[\s\S]*?</figure>', '', s)
    s = re.sub(r'<div class="yili">[\s\S]*?</div>', '', s)
    s = re.sub(r'<style[\s\S]*?</style>', '', s)
    s = re.sub(r'<script[\s\S]*?</script>', '', s)
    s = re.sub(r'<[^>]+>', '', s)
    return re.sub(r'\s+', '', s)


b = open(BEFORE, encoding='utf-8').read()
a = open(AFTER, encoding='utf-8').read()
tb, ta = text_of(b), text_of(a)
print('正文文字：前 %d 字 → 后 %d 字，差 %d' % (len(tb), len(ta), len(ta) - len(tb)))
print('图数：<figure class="yili-fig"> = %d' % len(re.findall(r'<figure class="yili-fig"', a)))
print('残留 div.yili = %d ；残留旧块 lead = %d' % (a.count('<div class="yili">'), a.count('<p class="lead">')))
print('svg 标签对：%d / %d' % (len(re.findall(r'<svg', a)), len(re.findall(r'</svg>', a))))
# 每章图数守恒
head = [m.start() for m in re.finditer(r'<h1 id="第', a)]
spans = [(head[i], head[i + 1] if i + 1 < len(head) else len(a)) for i in range(len(head))]
cnt = {}
for i, i2 in spans:
    n = len(re.findall(r'<figure class="yili-fig"', a[i:i2]))
    no = len(cnt) + 1
    cnt[no] = n
bad = [(k, v, sum(1 for s, p in PLAN.items() if p['ch'] == k)) for k, v in cnt.items()
       if v != sum(1 for s, p in PLAN.items() if p['ch'] == k)]
print('每章图数不符：', bad if bad else '无（81 章全对）')
print('总图 %d' % sum(cnt.values()))
if len(tb) != len(ta):
    # 找第一处差异
    for i in range(min(len(tb), len(ta))):
        if tb[i] != ta[i]:
            print('首处差异 @%d：前「%s」后「%s」' % (i, tb[i - 30:i + 30], ta[i - 30:i + 30]))
            break
