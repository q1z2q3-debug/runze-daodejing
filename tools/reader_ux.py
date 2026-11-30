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
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HEAD = ('<!-- reader-ux -->\n<link rel="stylesheet" href="../reader.css">\n'
        '<script src="../reader-toc.js" defer></script>\n')
TAIL = '<script src="../reader.js" defer></script>\n<!-- /reader-ux -->\n'


def build_toc():
    """从 data/daodejing-81.jsonl 生成章目（单源，供单章页 81 格用）。"""
    src = os.path.join(ROOT, 'data', 'daodejing-81.jsonl')
    rows = [json.loads(l) for l in open(src, encoding='utf-8') if l.strip()]
    items = [{'n': int(r['id']), 't': r['title'], 'v': r.get('volume', '')} for r in rows]
    js = ('/* 自动生成，勿手改：tools/reader_ux.py 读 data/daodejing-81.jsonl */\n'
          'window.__RZK_TOC=' + json.dumps(items, ensure_ascii=False, separators=(',', ':')) + ';\n')
    open(os.path.join(ROOT, 'reader-toc.js'), 'w', encoding='utf-8').write(js)
    return len(items)


def inject(path):
    s = open(path, encoding='utf-8').read()
    if 'reader-ux' in s:
        return False
    if '</body>' not in s:
        return False
    # 单章页常省略 </head>，此时把样式/章目脚本插到 <body 之前即可（仍是 head 语义）
    if '</head>' in s:
        s = s.replace('</head>', HEAD + '</head>', 1)
    elif '</style>' in s:
        s = s.replace('</style>', '</style>\n' + HEAD, 1)
    elif '<body' in s:
        s = s.replace('<body', HEAD + '<body', 1)
    else:
        return False
    s = s.replace('</body>', TAIL + '</body>', 1)
    open(path, 'w', encoding='utf-8').write(s)
    return True


def main():
    n_toc = build_toc()
    targets = glob.glob(os.path.join(ROOT, 'book', '*.html')) + \
              glob.glob(os.path.join(ROOT, 'chapters', '*.html'))
    n = sum(1 for p in targets if inject(p))
    print('章目 %d 条 → reader-toc.js；注入 %d / %d 页（%d 页已有，跳过）'
          % (n_toc, n, len(targets), len(targets) - n))


if __name__ == '__main__':
    main()
