#!/usr/bin/env python3
"""把全本 md 里新写的固定块（章指 / 定宗 / 核心词 / 卷标）补进阅读版 HTML。

阅读版 HTML 是手工维护的，没有 md→html 生成器；此脚本只做「按块补丁」：
逐章比对，md 有、HTML 无的块，插到该章同一位置的锚点之前。可反复跑（幂等）。

用法： python3 tools/patch_blocks.py
"""
import html
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
MD = os.path.join(REPO, "book", "道可道·道德经心法读本（全本）.md")
HTML = os.path.join(REPO, "book", "道可道·道德经心法读本.html")

CN = "零一二三四五六七八九"


def zh(n):
    if n < 10:
        return CN[n]
    if n == 10:
        return "十"
    if n < 20:
        return "十" + CN[n % 10]
    t, o = divmod(n, 10)
    return CN[t] + "十" + (CN[o] if o else "")


NUM = {zh(i): i for i in range(1, 82)}


def md_chapters():
    """{章号: {"章指": md, "定宗": md, "核心词": md}}"""
    s = open(MD, encoding="utf-8").read()
    parts = re.split(r"^# (第[一二三四五六七八九十]+章[^\n]*)$", s, flags=re.M)
    out = {}
    for i in range(1, len(parts), 2):
        no = NUM[re.match(r"^第([一二三四五六七八九十]+)章", parts[i]).group(1)]
        body = parts[i + 1]
        blocks = {}
        m = re.search(r"## 本章章指\n\n(.*?)\n\n(?=## )", body, re.S)
        if m:
            blocks["章指"] = m.group(1).strip()
        m = re.search(r"## 本章定宗\n\n(.*?)\n\n(?=## )", body, re.S)
        if m:
            blocks["定宗"] = m.group(1).strip()
        m = re.search(r"## 本章闭环\n\n(.*?)\n\n(?=## |$)", body, re.S)
        if m:
            blocks["闭环"] = m.group(1).strip()
        m = re.search(r"## 本章心法\n\n(.*?)\n\n(?=## )", body, re.S)
        if m:
            blocks["心法"] = m.group(1).strip()
        m = re.search(r"## 核心词[^\n]*\n\n(.*?)\n\n(?=## )", body, re.S)
        if m:
            blocks["核心词"] = m.group(1).strip()
        out[no] = blocks
    return out


def inline(t):
    t = html.escape(t, quote=False)
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)


def render_xf(md):
    """本章心法：逐条渲染成引框，标签由版式统一给出，正文只放句子。"""
    out = []
    for blk in [b for b in md.split("\n\n") if b.strip()]:
        lines = [l[2:] if l.startswith("> ") else l.lstrip(">") for l in blk.split("\n")]
        lines = [l for l in lines if l.strip() not in ("**心 法**", "**心法**")]
        body = "<br />\n".join(inline(l.strip()) for l in lines if l.strip())
        out.append('<blockquote>\n<p><strong>心 法</strong><br />\n%s</p>\n</blockquote>' % body)
    return "\n".join(out)


def render(md):
    """只处理本脚本写的三种形状：段落、竖线表格、加粗。"""
    out = []
    lines = md.split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(lines[i])
                i += 1
            cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
            head = cells[0]
            widths = [round(100 / len(head), 1)] * len(head)
            out.append('<div class="tbl"><table><colgroup>' +
                       "".join('<col style="width:%.1f%%">' % w for w in widths) +
                       "</colgroup>\n<thead>\n<tr class=\"header\">" +
                       "".join("<th>%s</th>" % inline(c) for c in head) +
                       "</tr>\n</thead>\n<tbody>")
            for k, r in enumerate(cells[2:]):
                cls = "odd" if k % 2 == 0 else "even"
                out.append('<tr class="%s">' % cls +
                           "".join("<td>%s</td>" % inline(c) for c in r) + "</tr>")
            out.append("</tbody></table></div>")
            continue
        if line.strip():
            out.append("<p>%s</p>" % inline(line.strip()))
        i += 1
    return "\n".join(out)


def chapter_regions(h):
    """[(起, 止, 章号)]，按 HTML 里 h1 的先后。"""
    hs = [(m.start(), m.group(0)) for m in re.finditer(r'<h1 id="[^"]*">第[一二三四五六七八九十]+章', h)]
    regs = []
    for k, (pos, txt) in enumerate(hs):
        end = hs[k + 1][0] if k + 1 < len(hs) else len(h)
        no = NUM[re.search(r">第([一二三四五六七八九十]+)章", txt).group(1)]
        regs.append((pos, end, no))
    return regs


def main():
    blocks = md_chapters()
    h = open(HTML, encoding="utf-8").read()
    added = {"章指": 0, "定宗": 0, "核心词": 0, "心法": 0, "闭环": 0}
    for start, end, no in reversed(chapter_regions(h)):
        b = blocks.get(no, {})
        seg = h[start:end]
        # 章指：插在该章「本章原文」h2 之前
        if "章指" in b and not re.search('id="本章章指', seg):
            m = re.search(r'<h2 id="本章原文[^"]*"', seg)
            if m:
                ins = '<h2 id="本章章指">本章章指</h2>\n' + render(b["章指"]) + "\n"
                seg = seg[:m.start()] + ins + seg[m.start():]
                added["章指"] += 1
        # 定宗 / 核心词：插在该章第一个「一、」小节之前
        if "定宗" in b and not re.search('id="本章定宗', seg):
            m = re.search(r'<h2 id="[^"]*">一、', seg)
            if m:
                ins = ('<h2 id="本章定宗">本章定宗</h2>\n' + render(b["定宗"]) + "\n")
                if "核心词" in b and not re.search(r'id="(三、)?核心词', seg):
                    n_row = len([l for l in b["核心词"].split("\n") if l.startswith("|")]) - 2
                    ins += ('<h2 id="核心词">核心词｜%d 组，一张表</h2>\n' % n_row) + render(b["核心词"]) + "\n"
                    added["核心词"] += 1
                seg = seg[:m.start()] + ins + seg[m.start():]
                added["定宗"] += 1
        # 本章心法：插在该章结语或金句之前
        if "心法" in b and not re.search('id="本章心法', seg):
            m = re.search(r'<h2 id="[^"]*">[^<]*本章(结语|金句)', seg) or re.search(r'<h2 id="本章金句', seg)
            if m:
                seg = seg[:m.start()] + '<h2 id="本章心法">本章心法</h2>\n' + render_xf(b["心法"]) + "\n" + seg[m.start():]
                added["心法"] += 1
        # 本章闭环：追加在章末「附：本章原稿辑要」之前
        if "闭环" in b and not re.search('id="本章闭环', seg):
            k = seg.find("附：本章原稿辑要")
            ins = '<h2 id="本章闭环">本章闭环</h2>\n' + render(b["闭环"]) + "\n"
            if k > 0:
                h2 = seg.rfind("<h2", 0, k)
                seg = seg[:h2] + ins + seg[h2:]
            else:
                seg = seg + ins
            added["闭环"] += 1
        # 只有核心词、没有定宗的章（第 15、40 章），单独插
        if "核心词" in b and not re.search(r'id="(三、)?核心词', seg):
            m = re.search(r'<h2 id="[^"]*">一、', seg)
            if m:
                n_row = len([l for l in b["核心词"].split("\n") if l.startswith("|")]) - 2
                ins = ('<h2 id="核心词">核心词｜%d 组，一张表</h2>\n' % n_row) + render(b["核心词"]) + "\n"
                seg = seg[:m.start()] + ins + seg[m.start():]
                added["核心词"] += 1
        h = h[:start] + seg + h[end:]
    open(HTML, "w", encoding="utf-8").write(h)
    print("补入：", added, "字节", len(h.encode()))


if __name__ == "__main__":
    main()
