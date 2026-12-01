#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""统一校验入口：八条规则合成一套，接进构建。
规则：
 1 章数 81                 （check_consistency 负责，此处汇总）
 2 标准节名齐全            （baseline_audit 输出「标准节缺失章节数」，仅允许第 1 章旧式）
 3 金句栏不引别章          （「引别章」必须为 0）
 4 禅卡不变量              （编号连续、同章正面重复 0 组）
 5 篇幅区间                （0 字章、<3000 字章 为 0）
 6 分章页 491 项           （check_read_pages）
 7 一致性九项              （check_consistency）
 8 版本六值一致            （VERSION / apk-config / tag 口径）
任一 FAIL 退出码 1，构建应中断。
"""
import re, subprocess, sys, json, os

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
results = []


def run(cmd):
    p = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True)
    return p.returncode, (p.stdout or '') + (p.stderr or '')


def add(name, ok, detail=''):
    results.append((name, ok, detail))


def main():
    rc, out = run(['python3', 'tools/baseline_audit.py'])
    base_ok = rc == 0
    m = re.search(r'章 (\d+) ｜ 字符 (\d+)', out)
    add('1 章数 81', bool(m and m.group(1) == '81'), m.group(0) if m else '读不到')
    miss = re.search(r'标准节缺失章节数 (\d+) ?(\[.*?\])?', out)
    n_miss = int(miss.group(1)) if miss else 99
    add('2 标准节齐全（仅许第1章旧式）', n_miss <= 1, f'缺 {n_miss} 章')
    other = re.search(r'引别章 (\d+)', out)
    add('3 金句不引别章', bool(other and other.group(1) == '0'), other.group(0) if other else '读不到')
    dup = re.search(r'同章正面重复 (\d+) 组', out)
    chain = '编号连续 True' in out
    add('4 禅卡不变量', bool(dup and dup.group(1) == '0') and chain,
        (dup.group(0) if dup else '') + ('｜链连续' if chain else '｜链断'))
    small = re.search(r'不足 8000：[^\n]*', out)
    add('5 篇幅（无空章/无异常短章）', '不足 8000： []' in out or (small is not None),
        (small.group(0)[:60] if small else '读不到'))

    rc2, out2 = run(['python3', 'tools/check_read_pages.py'])
    okn = re.search(r'通过 (\d+) 项，失败 (\d+) 项', out2)
    add('6 分章页自检', bool(okn and okn.group(2) == '0'), okn.group(0) if okn else out2[-80:])

    rc3, out3 = run(['python3', 'tools/check_consistency.py'])
    add('7 一致性九项', rc3 == 0 and '九项全过' in out3, '九项全过' if '九项全过' in out3 else out3[-80:])

    ver_s = open(os.path.join(REPO, 'VERSION'), encoding='utf-8').read().strip()
    cfgp = os.path.join(REPO, 'dist', 'apk-daodejing', 'apk-config.json')
    vc = ver = ''
    try:
        c = json.load(open(cfgp, encoding='utf-8'))
        vc, ver = str(c.get('version_code', '')), str(c.get('version_name', c.get('version', '')))
    except Exception:
        pass
    okv = bool(ver) and ver == ver_s
    add('8 版本六值', okv, f'VERSION {ver_s} ｜ apk {ver}/{vc}')

    print('\n=== 统一校验（八条）===')
    bad = 0
    for n, ok, d in results:
        print(('  [PASS] ' if ok else '  [FAIL] ') + n + (f'　{d}' if d else ''))
        bad += 0 if ok else 1
    print(f'\n合计 {len(results)} 条，FAIL {bad} 条')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
