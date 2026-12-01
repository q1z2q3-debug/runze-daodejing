#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""整本页图版统一：撤掉整本页不可靠的全屏放大层，图宽拉到 96vw，白天不压暗、只夜间压暗。
原因：① 整本页约 30 万像素高，Chromium 对超长文档的 absolute 覆盖层漏绘，
放大层实测「class 已加、rect 全屏、画面不出现」；② 夜间修复时把压暗规则误写成
`.yili-fig svg,[data-rzk-theme="night"] .yili-fig.zoom svg`，导致白天图也是灰的。
幂等：可反复跑。
用法：python3 tools/fix_yili_zoom.py [--dry]
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOOK = os.path.join(ROOT, 'book', '道可道·道德经心法读本.html')
DRY = '--dry' in sys.argv

FIG_BOX = '.yili-fig{width:min(96vw,760px);max-width:100%;margin:30px auto 36px;display:block}'
NIGHT = ('[data-rzk-theme="night"] .yili-fig svg{filter:brightness(.46) contrast(1.06)}')


def main():
    s = open(BOOK, encoding='utf-8').read()
    s = re.sub(r'\s*<script id="yiliZoom">.*?</script>', '', s, flags=re.S)
    s = re.sub(r'\.yili-fig\.zoom\{[^}]*\}', '', s)
    s = re.sub(r'\.yili figure\{[^}]*\}', '.yili figure{margin:0 0 30px}', s)
    s = re.sub(r'\.yili figure\.zoom( svg| figcaption)\{[^}]*\}', '', s)
    s = re.sub(r'\.yili-fig\.zoom( svg| figcaption)\{[^}]*\}', '', s)
    # 图框：去 calc 居中，改 auto
    s = re.sub(r'\.yili-fig\{[^}]*\}', FIG_BOX, s, count=1)
    # 压暗：只夜间
    s = re.sub(r'\.yili-fig svg,\[data-rzk-theme="night"\] \.yili-fig\.zoom svg\{[^}]*\}', NIGHT, s)
    # 白天 filter 残留
    s = s.replace('cursor:zoom-in', 'cursor:default')
    # 夜间压暗：缺则补在 .yili-fig svg 规则之后
    if 'brightness(.46)' not in s:
        m = re.search(r'\.yili-fig svg\{[^}]*\}', s)
        if m:
            s = s[:m.end()] + '\n' + NIGHT + s[m.end():]
    print('96vw:', s.count('96vw'), '｜night rule:', NIGHT in s, '｜yiliZoom:', 'yiliZoom' in s)
    if not DRY:
        open(BOOK, 'w', encoding='utf-8').write(s)


if __name__ == '__main__':
    main()
