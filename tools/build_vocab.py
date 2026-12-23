#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把 source/vocab/ 下的《当代大学德语1》词库 txt 解析成 js/data/words.js。

txt 每行格式：德语（原样整体） 中文意思 性/数标注
例如：der Tag, -e 白天 阳性

以后新增单元（Lektion 1-10）只需把同样格式的 txt 丢进 source/vocab/，
再运行：python tools/build_vocab.py
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "source", "vocab")
OUT = os.path.join(ROOT, "js", "data", "words.js")

UNIT_NUM = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6,
            "七": 7, "八": 8, "九": 9, "十": 10, "十一": 11, "十二": 12}
GENDER_ARTICLE = {"阳性": "der", "阴性": "die", "中性": "das", "复数": "die"}
CJK_RE = re.compile(r"[㐀-鿿＀-￯　-〿]")

NUM_WORDS = {"null", "eins", "zwei", "drei", "vier", "fünf", "sechs", "sieben",
             "acht", "neun", "zehn", "elf", "zwölf", "hundert"}
QUESTION_WORDS = {"wer", "was", "wo", "woher", "wie", "wie alt", "wie viel", "wann", "warum", "wohin"}
PRONOUNS = {"ich", "du", "er", "sie", "es", "wir", "ihr", "Sie", "man"}
POSSESSIVES = {"mein", "meine", "dein", "deine", "sein", "seine", "ihr", "ihre", "Ihr", "Ihre", "unser", "euer"}
PREPOSITIONS = {"in", "aus", "auf", "mit", "nach", "von", "zu", "für", "bei", "seit", "ohne", "durch", "gegen", "um"}
VERB_HINTS = {"heißen", "sein", "haben", "kommen", "fragen", "sagen", "entschuldigen", "wissen",
              "buchstabieren", "zeigen", "arbeiten", "leben", "studieren", "lernen", "wohnen",
              "nehmen", "gehen", "fahren", "lesen", "sprechen", "essen", "trinken", "machen"}
IRREGULAR_VERBS = {"sein", "haben", "nehmen", "wissen", "heißen"}
TIME_NOUNS = {"Morgen", "Abend", "Jahr", "Uhr", "Zahl", "Nummer", "Hausnummer", "Telefonnummer",
              "Handynummer", "Stadt", "Land"}


def split_line(line):
    """返回 (de_raw, zh, gender) 或 None"""
    line = line.strip()
    if not line or line.startswith("德语（") or line.startswith("本单元合计"):
        return None
    m = re.search(r"\s+(阳性|阴性|中性|复数|—)$", line)
    if not m:
        return None
    gender = m.group(1)
    rest = line[: m.start()].rstrip()
    # 去掉德语栏里的括号补充，如 "das Telefon (或: Telefon), -e"
    rest = re.sub(r"\(或[:：][^)]*\)", "", rest)
    m2 = CJK_RE.search(rest)
    if not m2:
        return None
    de_raw = rest[: m2.start()].strip()
    zh = rest[m2.start():].strip()
    return de_raw, zh, gender


def strip_pron(raw):
    """去掉音标 [..] 和 (或: ...)"""
    s = re.sub(r"\[[^\]]*\]", "", raw)
    s = re.sub(r"\(或[:：][^)]*\)", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    s = s.replace("CD -ROM", "CD-ROM")
    return s


def umlaut(s):
    s = re.sub(r"([aou])", lambda m: {"a": "ä", "o": "ö", "u": "ü"}[m.group(1)], s)
    return s.replace("au", "äu")


def make_plural(noun, raw):
    if not raw:
        return None
    raw = raw.strip()
    if raw.startswith("¨-"):
        tail = raw[2:]
        stem = umlaut(noun)
        return stem + tail
    if raw.startswith("-"):
        tail = raw[1:]
        return noun + tail
    if raw.startswith("..."):
        tail = raw[3:].strip()
        if "leute" in tail and noun.endswith("mann"):
            return noun[: -len("mann")] + "leute"
        return noun + tail
    if raw in ("Firmen",):
        return raw
    return noun + raw if not raw[0].isupper() else raw


def parse_plural_spec(rest):
    """rest = ', -e' / ', ¨-er' / ', -/ -s' ... 返回 (noun, pluralRaw)"""
    rest = rest.strip()
    if not rest:
        return None, None
    if rest.startswith(","):
        return None, rest[1:].strip()
    return None, None


def zh_alts(zh):
    """把中文释义拆成可接受答案：按标点拆，并去掉括号"""
    s = zh.strip()
    alts = set()
    alts.add(s)
    no_bracket = re.sub(r"[（(][^）)]*[）)]", "", s).strip()
    if no_bracket:
        alts.add(no_bracket)
    for part in re.split(r"[，,；;、/！!？?。]", s):
        p = part.strip()
        if p:
            alts.add(p)
    return [a for a in alts if a]


def classify(entry, surface, gender, raw, zh):
    """返回 (kind, pos, tags)"""
    kind = "other"
    pos = "其他"
    tags = []
    s = surface.strip()

    if gender in ("阳性", "阴性", "中性", "复数"):
        kind = "noun"
        pos = "名词"
        tags.append("g03")
        if entry.get("article") == "das" or s.rstrip("en") in ("Deutsch", "Chinesisch", "Englisch"):
            pass
    elif re.search(r"\+|\(", raw) and s.split(" ")[0].lower() in VERB_HINTS:
        kind = "verb"
        pos = "动词"
        tags.append("g02")
    elif s in NUM_WORDS:
        kind = "number"
        pos = "数词"
        tags.append("g06")
    elif s in QUESTION_WORDS:
        kind = "question"
        pos = "疑问词"
        tags.append("g05")
    elif s in PRONOUNS:
        kind = "pronoun"
        pos = "人称代词"
        tags.append("g01")
    elif s.split(",")[0].strip() in POSSESSIVES:
        kind = "possessive"
        pos = "物主冠词"
        tags.append("g03")
    elif s in PREPOSITIONS:
        kind = "preposition"
        pos = "介词"
        tags.append("g10")
    elif s.split(" ")[0].lower() in VERB_HINTS and len(s.split(" ")) <= 2:
        kind = "verb"
        pos = "动词"
        tags.append("g02")
    elif "!" in s or "?" in s or len(s.split(" ")) >= 2:
        kind = "phrase"
        pos = "句型"
        if s.endswith("?") or s.startswith(("Wer", "Was", "Wo", "Wie", "Woher", "Wohin", "Wann", "Warum")):
            tags.append("g04")
            if s.startswith(("Wer", "Was", "Wo", "Wie", "Woher")):
                tags.append("g05")
        elif s.startswith(("Nehmen", "Lauter", "Noch", "Bitte", "Entschuldigung")):
            tags.append("g06")
            tags.append("g04")
        else:
            tags.append("g04")
    else:
        kind = "other"
        pos = "其他"

    # 额外语法标签
    if kind == "verb":
        base = s.split(" ")[0]
        if base in IRREGULAR_VERBS:
            tags.append("g09")
            tags.append("g12")
        if base.endswith("ieren"):
            tags.append("g08")
            tags.append("g09")
    if kind == "noun" and entry.get("noun") in TIME_NOUNS:
        tags.append("g06")
    if "nicht" in s:
        tags.append("g04")
    # 去重保持顺序
    tags = list(dict.fromkeys(tags))
    return kind, pos, tags


def parse_entry(idx, unit, unit_name, line):
    parsed = split_line(line)
    if not parsed:
        return None
    de_raw, zh, gender = parsed
    clean = strip_pron(de_raw)
    notes = []
    placeholder = bool(re.search(r"(^|\s)X(\s|$|\?)", clean)) or "..." in clean
    article = None
    noun = None
    plural_raw = None
    plural_disp = None
    plural = None
    optional_article = False
    display = clean
    answer = None
    alts = []
    speak = None

    is_noun_line = gender in ("阳性", "阴性", "中性", "复数")

    if is_noun_line:
        # 处理 (das) Deutsch 形式
        m_opt = re.match(r"^\((der|die|das)\)\s+(.+)$", clean)
        m_art = re.match(r"^(der|die|das)\s+(.+)$", clean)
        if m_opt:
            article = m_opt.group(1)
            optional_article = True
            body = m_opt.group(2)
            display = clean
        elif m_art:
            article = m_art.group(1)
            body = m_art.group(2)
        else:
            article = GENDER_ARTICLE.get(gender)
            body = clean
        # 去掉括号注释 (Pl.)
        plural_only = "(Pl.)" in body or gender == "复数"
        body = re.sub(r"\s*\(Pl\.\)", "", body).strip()
        if "," in body:
            noun_part, rest = body.split(",", 1)
            noun = noun_part.strip()
            plural_raw = rest.strip()
        else:
            noun = body.strip()
            plural_raw = None
        if plural_raw:
            plural_raw = plural_raw.replace(" ", "")
        # 特殊：CD-ROM 的 plural 写成 -/-s
        if plural_raw and "/" in plural_raw:
            parts = [p for p in plural_raw.split("/") if p]
            plural_raw = parts[-1] if parts else None
        plural = make_plural(noun, plural_raw)
        if plural_only:
            plural = noun
        # 显示时把 ¨- 写成「两点在横杠上方」：-̈；保留原词库的 ...leute 标注（如 der Geschäftsmann, ...leute → 复数 die Geschäftsleute），只去掉 (nur Pl.) 这类占位写法
        if plural_only:
            plural_disp = None
        else:
            plural_disp = plural_raw.replace("¨-", "-\u0308") if plural_raw else plural_raw
        # 构造显示文本（语言名不加括号里的 das；只写单词本身）
        if optional_article:
            display = noun
        else:
            if plural_disp:
                display = f"{article} {noun}, {plural_disp}"
            else:
                display = f"{article} {noun}"
        answer = f"{article} {noun}" if article else noun
        alts = [noun]
        speak = f"{article} {noun}" if article else noun
        if optional_article:
            display = noun
            answer = noun
            alts = [f"{article} {noun}"]
            speak = noun
        if plural_only:
            answer = f"die {noun}"
            alts = [noun]
            speak = f"die {noun}"
            display = f"{article} {noun}"
    else:
        # 处理多形式，如 "mein, meine" / "o. k., O. K. = okay" / 斜杠变体
        if clean == "o. k., O. K. = okay":
            display = "okay"
            answer = "okay"
            alts = ["o. k.", "o.k.", "OK", "O.K."]
            speak = "okay"
            clean = "okay"
        elif "/" in clean:
            variants = [v.strip() for v in clean.split("/") if v.strip()]
            answer = variants[0]
            alts = variants[1:]
            speak = variants[0]
            display = " / ".join(variants)
        elif re.match(r"^[A-Za-zÄÖÜäöüß]+,\s+[A-Za-zÄÖÜäöüß]+$", clean) and not re.search(r"[+(\[]", clean):
            # mein, meine 这类词形并列
            variants = [v.strip() for v in clean.split(",")]
            answer = variants[0]
            alts = variants[1:]
            speak = ", ".join(variants)
            display = clean
        else:
            # 去掉 +A / (+D) 等语法标注
            surface = re.sub(r"\(?\+[A-Za-z]+\)?", "", clean).strip()
            surface = re.sub(r"\s+", " ", surface)
            answer = surface
            speak = surface
            display = surface if re.search(r"\+[A-Za-z]", clean) else clean
        placeholder = bool(re.search(r"(^|\s)X(\s|$|\?)", answer)) or "..." in answer
    # 清理
    answer = answer.strip()
    alts = [a.strip() for a in alts if a.strip() and a.strip() != answer]
    # 占位符只看最终要写/要读的答案本身（复数的 ...leute 标注不算占位符）
    placeholder = bool(re.search(r"(^|\s)X(\s|$|\?)", answer)) or "..." in answer
    # 是否适合拼写/听写：短词/短语，无占位符
    words = [w for w in re.split(r"\s+", re.sub(r"[.,!?;:]", "", speak or answer)) if w]
    # 名词的冠词不算长度
    wc = len(words)
    if is_noun_line and words and words[0].lower() in ("der", "die", "das"):
        wc -= 1
    short = (wc <= 3) and not placeholder and "..." not in (speak or "")
    if placeholder:
        short = False

    if is_noun_line:
        bare = noun
    elif "/" in display:
        bare = display.split("/")[0].strip()
    elif display == "o. k., O. K. = okay":
        bare = "okay"
    else:
        bare = answer
    plural_full = ("die " + plural) if plural else None
    entry = {
        "id": f"u{unit}-{idx:02d}",
        "bare": bare,
        "pluralFull": plural_full,
        "unit": unit,
        "unitName": unit_name,
        "de": display,
        "answer": answer,
        "alts": alts,
        "speak": speak or answer,
        "zh": zh,
        "zhAlts": zh_alts(zh),
        "gender": None if gender == "—" else gender,
        "article": article,
        "noun": noun,
        "plural": plural,
        "pluralRaw": plural_disp,
        "optionalArticle": optional_article,
        "placeholder": placeholder,
        "short": short,
        "audio": f"audio/u{unit}-{idx:02d}.mp3",
    }
    kind, pos, tags = classify(entry, speak or answer, gender, de_raw, zh)
    entry["kind"] = kind
    entry["pos"] = pos
    entry["tags"] = tags
    return entry


def main():
    files = sorted(glob.glob(os.path.join(SRC, "*.txt")))
    if not files:
        print("no txt files in", SRC)
        sys.exit(1)
    units = []
    all_words = []
    for path in files:
        name = os.path.splitext(os.path.basename(path))[0]
        m = re.search(r"预备单元(.+)$", name)
        if not m:
            # 以后加 Lektion 可以在这里扩展；暂时跳过
            print("skip (unsupported name):", name)
            continue
        unit = UNIT_NUM.get(m.group(1), 0)
        if not unit:
            print("skip (unknown unit):", name)
            continue
        lines = open(path, encoding="utf-8-sig").read().splitlines()
        words = []
        for i, line in enumerate(lines, 1):
            if i == 1:
                continue
            e = parse_entry(len(words) + 1, unit, name, line)
            if e:
                words.append(e)
        units.append({
            "unit": unit,
            "name": name,
            "de": f"Vorkurs {unit}",
            "count": len(words),
            "words": words,
        })
        all_words.extend(words)
        print(f"{name}: {len(words)} entries")
    units.sort(key=lambda u: u["unit"])
    # 生成 JS（不用 fetch，file:// 也能打开）
    payload = {"units": [{"unit": u["unit"], "name": u["name"], "de": u["de"], "count": u["count"]} for u in units],
               "total": len(all_words)}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("/* generated by tools/build_vocab.py — 不要手改，改 source/vocab/*.txt 后重跑脚本 */\n")
        f.write("window.DEYU_META = " + json.dumps(payload, ensure_ascii=False) + ";\n")
        f.write("window.DEYU_UNITS = " + json.dumps(units, ensure_ascii=False, indent=1) + ";\n")
    # 同时输出一份纯 JSON 方便检查
    with open(os.path.join(ROOT, "source", "vocab_parsed.json"), "w", encoding="utf-8") as f:
        json.dump({"meta": payload, "units": units}, f, ensure_ascii=False, indent=1)
    print("TOTAL:", len(all_words), "->", OUT)
    # 简短报告
    missing_short = [w for w in all_words if not w["short"]]
    print(f"not short (excluded from typing): {len(missing_short)}")
    for w in missing_short[:40]:
        print("  ", w["id"], w["de"], "| ans:", w["answer"], "| placeholder:", w["placeholder"])


if __name__ == "__main__":
    main()
