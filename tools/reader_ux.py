#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把手机阅读层（reader.css / reader.js）注入阅读页。

注入对象：
  book/*.html      —— 整本阅读页（页面在 book/ 下，引用 ../reader.*）
  chapters/*.html  —— 81 个单章页（同为子目录，../reader.*）

幂等：以 <!-- reader-ux --> 标记，重复运行不会叠加。正文与版式一律不动，
只在 head 末尾加一张样式表、body 末尾加一个 defer 脚本。
"""
import glob
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HEAD = '<!-- reader-ux -->\n<link rel="stylesheet" href="../reader.css">\n'
TAIL = '<script src="../reader.js" defer></script>\n<!-- /reader-ux -->\n'


def inject(path):
    s = open(path, encoding='utf-8').read()
    if 'reader-ux' in s:
        return False
    if '</head>' not in s or '</body>' not in s:
        return False
    s = s.replace('</head>', HEAD + '</head>', 1)
    s = s.replace('</body>', TAIL + '</body>', 1)
    open(path, 'w', encoding='utf-8').write(s)
    return True


def main():
    targets = glob.glob(os.path.join(ROOT, 'book', '*.html')) + \
              glob.glob(os.path.join(ROOT, 'chapters', '*.html'))
    n = sum(1 for p in targets if inject(p))
    print('注入 %d / %d 页（%d 页已有，跳过）' % (n, len(targets), len(targets) - n))


if __name__ == '__main__':
    main()
