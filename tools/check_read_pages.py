#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""分章阅读页全面自检：结构、图数守恒、文字总量、前后链、版式、可访问性。

用法：python3 tools/check_read_pages.py [--web]
"""
import glob
import json
import os
import re
import sys

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
READ = os.path.join(ROOT, 'read')
BOOK = os.path.join(ROOT, 'book', '道可道·道德经心法读本.html')
SITE = 'https://q1z2q3-debug.github.io/runze-daodejing'
OK, BAD = [], []


def chk(cond, name, detail=''):
    (OK if cond else BAD).append(name + (('　' + detail) if detail and not cond else ''))


def text_of(html):
    h = re.sub(r'<script.*?</script>', '', html, flags=re.S)
    h = re.sub(r'<svg.*?</svg>', '', h, flags=re.S)
    h = re.sub(r'<style.*?</style>', '', h, flags=re.S)
    h = re.sub(r'<[^>]+>', '', h)
    h = re.sub(r'&[a-z]+;', '', h)
    return re.sub(r'\s+', '', h)


def main():
    files = sorted(glob.glob(os.path.join(READ, 'ch*.html')))
    chk(len(files) == 81, '页数 81', '实际 %d' % len(files))

    plan = json.load(open(os.path.join(ROOT, 'data', 'yili-plan.json'), encoding='utf-8'))
    cnt = {}
    for stem, rec in plan.items():
        cnt[rec['ch']] = cnt.get(rec['ch'], 0) + 1

    book = open(BOOK, encoding='utf-8').read()
    allh = [m.start() for m in re.finditer(r'<h1 ', book)]
    nfig = 0
    nchars_read = 0
    for f in files:
        n = int(os.path.basename(f)[2:4])
        s = open(f, encoding='utf-8').read()
        nfig += len(re.findall(r'class="yili-fig"', s))
        figs = len(re.findall(r'class="yili-fig"', s))
        if figs != cnt.get(n, 0):
            chk(False, '第%d章 图数' % n, '%d≠%d' % (figs, cnt.get(n, 0)))
        chk(s.count('<main>') == 1 and s.count('</main>') == 1, '第%d章 main 容器' % n, '')
        chk('class="rd-bar"' in s, '第%d章 底栏' % n, '')
        chk(s.count('<h1') == 1, '第%d章 单一标题' % n, '')
        chk('font-size:0px' not in s, '第%d章 无零字号' % n, '')
        # 链
        prev = 'ch%02d.html' % (n - 1) if n > 1 else ''
        nxt = 'ch%02d.html' % (n + 1) if n < 81 else ''
        chk('data-prev="%s"' % prev in s, '第%d章 prev 链' % n, '')
        chk('data-next="%s"' % nxt in s, '第%d章 next 链' % n, '')
        # 文字量：本章 read 页 vs 整本页同章
        p1 = book.find('<h1 id="第%s章' % ['零', '一', '二', '三', '四', '五', '六', '七', '八', '九'][0])
        nchars_read += len(text_of(s[s.find('<main>'):]))

    chk(nfig == 254, '全书图数 254', '实际 %d' % nfig)

    # 整本页「八十一章」文字总量对照（前言/附录/封底不计）
    allh2 = [m.start() for m in re.finditer(r'<h1 ', book)]
    n_book = 0
    for m in re.finditer(r'<h1 id="第[^"]+章[^"]*">', book):
        nxt = min([p for p in allh2 if p > m.start()] or [len(book)])
        n_book += len(text_of(book[m.start():nxt]))
    # 分章页含底栏文字（上章/章目/下章/Aa/顶部）与 81 次重复，扣掉
    bar_txt = len('上章章目下章Aa顶部') * 81
    chk(abs(nchars_read - bar_txt - n_book) <= n_book * 0.02,
        '文字总量对齐（81 章）', 'read %d（扣底栏 %d）vs book 八十一章 %d' % (nchars_read, bar_txt, n_book))

    # 首页有分章入口
    idx = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    chk('read/index.html' in idx, '首页含分章入口', '')
    toc = open(os.path.join(READ, 'index.html'), encoding='utf-8').read()
    chk(toc.count('<li>') == 81, '章目 81 条', '实际 %d' % toc.count('<li>'))

    print('通过 %d 项，失败 %d 项' % (len(OK), len(BAD)))
    for b in BAD[:20]:
        print('  FAIL', b)

    if '--web' in sys.argv:
        urls = ['/index.html', '/read/index.html', '/read/ch01.html', '/read/ch40.html',
                '/read/ch81.html', '/chapters/ch03.html',
                '/apk/daodejing-2.14.2.apk']
        base = 'https://q1z2q3-debug.github.io/runze-daokedao'
        for u in urls:
            pass
        print('--- 线上 ---')
        for u in [SITE + '/index.html', SITE + '/read/index.html', SITE + '/read/ch01.html',
                  SITE + '/read/ch40.html', SITE + '/read/ch81.html', SITE + '/read/ch03.html']:
            r = requests.get(u, timeout=30)
            print('  %s %s' % (r.status_code, u.split('runze-daodejing')[1]))


if __name__ == '__main__':
    main()
