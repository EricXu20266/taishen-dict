#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 system_dict 反推多音字误读表（polyphone_misread.txt）。

背景：用户把多音字读错（如 调教 tiao'jiao 打成 diao'jiao）时，
引擎需要一条「误读键 -> 正确词」的确定性映射才能纠错。
本脚本按 docs/bugs/BUG_2026-12-01_sentence_abbrev_correction_and_ime_state.md
第七节的约束生成该表：

1. 从词库反推「字 -> 读音集合」，仅保留读音数 >= 2 的高频字（默认前 300 字）。
2. 对每个词条，每词只替换 1 个字的读音。
3. 若替换后的拼音键已是其他词的精确键、且该词频更高，丢弃（避免与正常词冲突）。
4. 每个误读键最多 2 条候选，总量上限 20000 条。

输出：`词<TAB>误读拼音<TAB>正确拼音`（拼音为音节分隔格式，引擎侧会归一化）。

用法：
    python tools/gen_polyphone_misread.py [--max-chars 300] [--min-freq 300]
                                          [--out output/polyphone_misread.txt]
"""

import argparse
import os
import sqlite3
import sys

sys.stdout.reconfigure(encoding="utf-8")

DICT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 文档点名的首批高频多音字，优先进表
PRIORITY_CHARS = "都还长行重调得地着和差便似系朝数宿"

MAX_PER_KEY = 2
MAX_TOTAL = 20000


def split_syllables(pinyin: str):
    if not pinyin:
        return []
    return [s for s in pinyin.split("'") if s]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=os.path.join(DICT_ROOT, "output", "system_dict.db"))
    ap.add_argument("--max-chars", type=int, default=300)
    ap.add_argument("--min-freq", type=int, default=300)
    ap.add_argument("--max-per-char", type=int, default=400)
    ap.add_argument("--out",
                    default=os.path.join(DICT_ROOT, "output", "polyphone_misread.txt"))
    args = ap.parse_args()

    if not os.path.exists(args.db):
        print(f"[FAIL] 缺少词库 {args.db}")
        return 1
    con = sqlite3.connect(args.db)
    rows = con.execute(
        "select pinyin, word, frequency from system_dict where frequency > 0"
    ).fetchall()

    char_readings = {}
    char_freq = {}
    word_entries = []
    exact_freq = {}
    for pinyin, word, freq in rows:
        syls = split_syllables(pinyin)
        if not syls or not word:
            continue
        if len(word) == len(syls):
            if len(word) == 1:
                c = word
                if syls[0]:
                    char_readings.setdefault(c, set()).add(syls[0])
                    char_freq[c] = char_freq.get(c, 0) + int(freq)
            elif len(word) >= 2:
                word_entries.append((word, syls, int(freq)))
        key = "".join(syls)
        prev = exact_freq.get(key)
        if prev is None or int(freq) > prev:
            exact_freq[key] = int(freq)

    poly_chars = [c for c, rs in char_readings.items() if len(rs) >= 2]
    # 优先字置顶，其余按单字总频降序
    pri = {c: i for i, c in enumerate(PRIORITY_CHARS)}
    poly_chars.sort(key=lambda c: (0 if c in pri else 1,
                                   pri.get(c, 0) if c in pri else 0,
                                   -char_freq.get(c, 0)))
    poly_chars = poly_chars[: args.max_chars]
    print(f"多音字候选 {len(poly_chars)} 个（读音数 >=2），词条 {len(word_entries)} 条")

    per_char = {c: 0 for c in poly_chars}
    per_key = {}
    seen_pairs = set()
    out = []
    dropped_conflict = 0
    for word, syls, freq in word_entries:
        if len(out) >= MAX_TOTAL:
            break
        if freq < args.min_freq:
            continue
        hit = [i for i, ch in enumerate(word) if ch in per_char]
        if len(hit) != 1:
            continue
        i = hit[0]
        c = word[i]
        if per_char[c] >= args.max_per_char:
            continue
        correct = syls[i]
        alts = char_readings.get(c, set()) - {correct}
        for alt in alts:
            if len(out) >= MAX_TOTAL:
                break
            new_syls = list(syls)
            new_syls[i] = alt
            key = "".join(new_syls)
            if key == "".join(syls):
                continue
            existing = exact_freq.get(key)
            if existing is not None and existing > freq:
                dropped_conflict += 1
                continue
            if per_key.get(key, 0) >= MAX_PER_KEY:
                continue
            if (key, word) in seen_pairs:
                continue
            seen_pairs.add((key, word))
            out.append((word, "'".join(new_syls), "'".join(syls), freq))
            per_key[key] = per_key.get(key, 0) + 1
            per_char[c] += 1

    out.sort(key=lambda r: -r[3])
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8", newline="\n") as f:
        f.write("# polyphone_misread.txt — 多音字误读表（由 tools/gen_polyphone_misread.py 生成）\n")
        f.write("# 格式：词<TAB>误读拼音<TAB>正确拼音。引擎只做精确键查询，不进正常精确层。\n")
        f.write(f"# 生成参数：max_chars={args.max_chars} min_freq={args.min_freq} "
                f"max_per_char={args.max_per_char} total={len(out)}\n")
        for word, misread, correct, _freq in out:
            f.write(f"{word}\t{misread}\t{correct}\n")

    print(f"生成 {len(out)} 条 -> {args.out}")
    print(f"冲突丢弃 {dropped_conflict} 条")
    for probe in ("diaojiao", "tiaojiao"):
        sample = [r for r in out if r[1].replace("'", "") == probe][:5]
        print(f"样例 {probe}: {sample}")
    print("字覆盖：", {c: per_char[c] for c in list(per_char)[:12]})
    return 0


if __name__ == "__main__":
    sys.exit(main())
