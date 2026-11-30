#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 APK assets 里的非 ASCII 文件名/目录名改成 ASCII，并同步改写站内引用。

背景：aapt2 打包时中文路径不会带 UTF-8 标记，Android 侧按 latin-1 解释，
WebView 打开 file:///android_asset/book/道可道……html 就报 ERR_FILE_NOT_FOUND。
因此 assets 内一律用 ASCII 名（book/read.html、book/img/…），书名只留在页面里。

用法：python3 scripts/ascii_assets.py <assets 目录>
幂等：已 ASCII 的文件不动；改名后再次运行不会重复改。
"""
import os
import re
import sys
from urllib.parse import quote

# 显式映射（其余非 ASCII 递归编号兜底）
FIXED = {
    'book/义理图': 'book/img',
    'book/义理图-总目.md': 'book/img-index.md',
}

TEXT_EXT = ('.html', '.md', '.txt', '.css', '.js', '.json')


def ascii_name(rel, taken):
    # 只换基名（父目录由目录改名处理）；同目录多份中文名按 read/raw/raw2 递推，避免互相覆盖
    base = os.path.basename(rel)
    ext = os.path.splitext(base)[1]
    stem = ('read' if ext == '.html' else 'raw') + ext
    n, cand = 1, stem
    while cand in taken:
        n += 1
        cand = '%s%d%s' % (os.path.splitext(stem)[0].rstrip('0123456789') or stem, n, ext)
    taken.add(cand)
    return os.path.join(os.path.dirname(rel), cand)


def main(assets):
    mapping = {}                       # 旧相对路径 -> 新相对路径
    for dirpath, dirnames, filenames in os.walk(assets):
        rel_dir = os.path.relpath(dirpath, assets)
        rel_dir = '' if rel_dir == '.' else rel_dir
        taken = set(os.listdir(dirpath))
        for d in dirnames:
            rel = os.path.join(rel_dir, d)
            if any(ord(c) > 127 for c in d):
                mapping[rel] = FIXED.get(rel, os.path.join(rel_dir, 'd%d' % len(mapping)))
        for f in filenames:
            rel = os.path.join(rel_dir, f)
            if any(ord(c) > 127 for c in f):   # 只看基名，父目录由目录映射负责
                mapping[rel] = FIXED.get(rel, ascii_name(rel, taken))

    if not mapping:
        print('assets 已全 ASCII，无需改名')
        return

    # 先改文本内容（用最长旧名优先，避免前缀互相吃掉）
    olds = sorted(mapping.keys(), key=len, reverse=True)
    for dirpath, _, filenames in os.walk(assets):
        for f in filenames:
            if not f.endswith(TEXT_EXT):
                continue
            p = os.path.join(dirpath, f)
            s = open(p, encoding='utf-8', errors='ignore').read()
            n = 0
            for old in olds:
                a, b = old.replace(os.sep, '/'), mapping[old].replace(os.sep, '/')
                base_a = os.path.basename(a)
                base_b = os.path.basename(b)
                # 页面里写法有三类：原样中文 / 整段百分号编码 / 相对前缀 + 中文基名
                for v, w in ((a, b), (quote(a), b),
                             (base_a, base_b), (quote(base_a), base_b),
                             (a.replace('/', '%2F'), b)):
                    if v in s:
                        s = s.replace(v, w)
                        n += 1
            if n:
                open(p, 'w', encoding='utf-8').write(s)

    # 再改文件名/目录名（自底向上，避免父目录改名后子路径失效）
    for old in olds:
        src, dst = os.path.join(assets, old), os.path.join(assets, mapping[old])
        if os.path.exists(src):
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            os.rename(src, dst)
    print('已 ASCII 化 %d 项（目录 %d）' % (
        len(mapping), sum(1 for k in mapping if os.path.isdir(os.path.join(assets, mapping[k])))))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else sys.exit('用法：ascii_assets.py <assets 目录>'))
