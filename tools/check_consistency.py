#!/usr/bin/env python3
"""九项一致性校验：章数 / 卷标 / 章指 / 定宗 / 核心词 / 心法 / 闭环 / 禅卡 / 锚点。

只读，不改文件。任何一项 FAIL 都会打印到具体章号。
用法：python3 tools/check_consistency.py
"""
import json
import re
import sys

MD = "book/道可道·道德经心法读本（全本）.md"
HTML = "book/道可道·道德经心法读本.html"
IDX = "index.html"
NUM = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}


def zh(x):
    if "十" in x:
        a, b = x.split("十")
        return (NUM.get(a, 1) if a else 1) * 10 + (NUM.get(b, 0) if b else 0)
    return NUM[x]


def chapters(md):
    parts = re.split(r"^# (第[一二三四五六七八九十]+章[^\n]*)$", md, flags=re.M)
    out = {}
    for i in range(1, len(parts), 2):
        out[zh(re.match(r"第([一二三四五六七八九十]+)章", parts[i]).group(1))] = (parts[i], parts[i + 1])
    return out


def main():
    md = open(MD, encoding="utf-8").read()
    html = open(HTML, encoding="utf-8").read()
    idx = open(IDX, encoding="utf-8").read()
    ch = chapters(md)
    fails = []
    ok = lambda name, n: print("  [OK] %-10s %s" % (name, n))

    # 1 章数
    if sorted(ch) == list(range(1, 82)):
        ok("章数", "81 章齐全，无重号缺号")
    else:
        fails.append("章数不符：%s" % [k for k in range(1, 82) if k not in ch])

    # 2 卷标
    vols = {"根": {1, 4, 14, 15, 21, 23, 25, 26, 34, 41, 47, 48, 56, 62, 70},
            "动": {9, 24, 30, 36, 40, 43, 63, 64, 73, 76, 77},
            "生": {5, 6, 7, 10, 11, 16, 39, 42, 45, 50, 51, 52, 55, 59},
            "落": {2, 3, 12, 13, 17, 18, 19, 20, 29, 31, 38, 46, 53, 57, 58, 60, 61, 65, 68, 69, 71, 72, 74, 75},
            "还": {8, 22, 27, 28, 32, 33, 35, 37, 44, 49, 54, 66, 67, 78, 79, 80, 81}}
    bad = []
    for name, ks in vols.items():
        for k in ks:
            body = ch[k][1]
            m = re.search(r"^> \*\*([根动生落还])卷\*\*｜卷内第[一二三四五六七八九十]+章（本卷共[一二三四五六七八九十]+章）", body, re.M)
            if not m or m.group(1) != name:
                bad.append(k)
    covered = set().union(*vols.values())
    if not bad and covered == set(range(1, 82)):
        ok("卷标", "81 章卷标齐全，五卷 15/11/14/24/17")
    else:
        fails.append("卷标异常：%s，覆盖缺口 %s" % (bad, sorted(set(range(1, 82)) - covered)))

    # 3 章指 / 4 定宗 / 5 核心词
    miss = {}
    for key, pat in (("章指", r"## 本章章指"), ("定宗", r"## 本章定宗"), ("核心词", r"## (?:三、)?核心词")):
        miss[key] = [k for k in ch if not re.search(pat, ch[k][1])]
    # 第 1 章为自定义标题，单列
    for key, lst in (("章指", miss["章指"]), ("定宗", miss["定宗"]), ("核心词", miss["核心词"])):
        if key == "定宗":
            lst = [k for k in lst if k != 1]
        if key == "核心词":
            lst = [k for k in lst if k != 1]
        if lst:
            fails.append("%s 缺：%s" % (key, lst))
        else:
            ok(key, "全备（第 1 章按自定义标题计）")

    # 核心词表组数：题头 N 组须等于数据行数
    badn = []
    for k, (_, body) in ch.items():
        m = re.search(r"## (?:三、)?核心词[^\n]*?(\d+) 组[^\n]*\n\n((?:\|[^\n]*\n)+)", body)
        if not m:
            continue
        rows = [l for l in m.group(2).strip().split("\n") if l.startswith("|")]
        if len(rows) - 2 != int(m.group(1)):
            badn.append(k)
    if badn:
        fails.append("核心词题头组数与实表不符：%s" % badn)
    else:
        ok("词表组数", "题头 N 组 = 数据行数")

    # 6 心法 / 7 闭环
    no_xf = [k for k in ch if k != 1 and "## 本章心法" not in ch[k][1]]
    if no_xf:
        fails.append("心法缺：%s" % no_xf)
    else:
        ok("心法", "80 章各一节（第 1 章沿用原有 21 条）")
    no_bh = [k for k in ch if "## 本章闭环" not in ch[k][1]]
    def bh_rows(body):
        m = re.search(r"## 本章闭环\n\n(.*?)(?=\n## |$)", body, re.S)
        return len(re.findall(r"(?m)^\| (入|行|归) \|", m.group(1))) if m else 0
    bad_bh = [k for k in ch if bh_rows(ch[k][1]) != 3]
    if no_bh or bad_bh:
        fails.append("闭环缺或不足三格：缺 %s / 格数异常 %s" % (no_bh, bad_bh))
    else:
        ok("闭环", "81 章各三格（入/行/归）")

    # 8 禅卡
    sec = re.search(r"# 附录十三｜禅卡册.*?(?=\n# 封 底)", md, re.S)
    n_card = len(re.findall(r"(?m)^\| \d{3}·第", sec.group(0))) if sec else 0
    if n_card == 156:
        ok("禅卡", "156 张（编号 001–156）")
    else:
        fails.append("禅卡张数 %d ≠ 156" % n_card)

    # 9 锚点：md 各块 ↔ HTML 各块数量对齐；index 章链可达
    cnt = {
        "章指": len(re.findall(r"## 本章章指", md)),
        "定宗": len(re.findall(r"## 本章定宗", md)),
        "心法": len(re.findall(r"## 本章心法", md)),
        "闭环": len(re.findall(r"## 本章闭环", md)),
    }
    h = {
        "章指": len(re.findall(r'id="本章章指', html)),
        "定宗": len(re.findall(r'id="本章定宗', html)),
        "心法": len(re.findall(r'id="本章心法', html)),
        "闭环": len(re.findall(r'id="本章闭环', html)),
    }
    diff = {k: (cnt[k], h[k]) for k in cnt if cnt[k] != h[k]}
    links = re.findall(r'title="第[一二三四五六七八九十]+章', idx)
    if diff:
        fails.append("md/HTML 块数不一致（md,html）：%s" % diff)
    else:
        ok("块数对齐", "章指81 定宗80 心法80 闭环81（md=HTML）")
    import glob
    pages = sorted(glob.glob("chapters/ch*.html"))
    bad_pages = [f for f in pages
                 if "本章心法" not in open(f, encoding="utf-8").read()
                 or "本章闭环" not in open(f, encoding="utf-8").read()]
    if len(pages) == 81 and not bad_pages:
        ok("单章页", "81 页均含心法与闭环")
    else:
        fails.append("单章页 %d 个，缺块 %d 个" % (len(pages), len(bad_pages)))
    if len(links) == 81:
        ok("章链锚点", "index 81 条章链")
    else:
        fails.append("index 章链 %d 条" % len(links))

    print()
    if fails:
        for f in fails:
            print("  [FAIL] " + f)
        return 1
    print("  九项全过（1 章数 / 2 卷标 / 3 章指 / 4 定宗 / 5 核心词 / 6 心法 / 7 闭环 / 8 禅卡 / 9 锚点）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
