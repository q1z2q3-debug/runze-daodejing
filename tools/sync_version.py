#!/usr/bin/env python3
"""版本单源：以 VERSION 为唯一真源，同步 README 中的版本表述。

用法：python3 tools/sync_version.py [--write]
不带 --write 只打印将发生的改动（预演）。
"""
import re
import sys

VER = open("VERSION", encoding="utf-8").read().strip()
write = "--write" in sys.argv
rd = open("README.md", encoding="utf-8").read()
new = rd
new = re.sub(r"版本：v[\d.]+", "版本：v" + VER, new)
new = new.replace("十二附录", "十三附录")
# 「结构」行若写明附录数，一并按实际 13 对齐
new = re.sub(r"(附录\s*)\d+(?!\d)", lambda m: m.group(1) + "13", new) if "附录 12" in new else new
ix = open("index.html", encoding="utf-8").read()
ix2 = re.sub(r"《道可道 · 道德经心法读本》v[\d.]+", "《道可道 · 道德经心法读本》v" + VER, ix)
if ix2 != ix:
    print("- 页脚版本 v… → v%s" % VER)
    if write:
        open("index.html", "w", encoding="utf-8").write(ix2)

if new != rd:
    for a, b in zip(rd.split("\n"), new.split("\n")):
        if a != b:
            print("- " + a.strip()[:90])
            print("+ " + b.strip()[:90])
    if write:
        open("README.md", "w", encoding="utf-8").write(new)
        print("\n已写入 README.md（版本源：VERSION=%s）" % VER)
    else:
        print("\n预演模式：未写盘。加 --write 生效。")
else:
    print("README 已与 VERSION=%s 一致，无需改动。" % VER)
