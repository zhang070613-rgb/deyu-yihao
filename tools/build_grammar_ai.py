# -*- coding: utf-8 -*-
# 用 AI（DeepSeek）按每章知识点批量出语法练习题 → js/data/grammar_ai.js
# 用法: python tools/build_grammar_ai.py [--only g02] [--n 25] [--merges]
import io, json, os, re, subprocess, sys, time
import concurrent.futures as cf
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "js", "data", "grammar_ai.js")
API = "https://api.deepseek.com/chat/completions"
PROXY = {"http": "http://127.0.0.1:10808", "https": "http://127.0.0.1:10808"}
KEY = os.environ.get("DEEPSEEK_API_KEY", "").strip()
if not KEY:
    print("no DEEPSEEK_API_KEY"); sys.exit(1)


def dump_chapters():
    js = """
    const fs=require('fs');
    global.window={};
    require('vm').runInThisContext(fs.readFileSync(process.argv[2],'utf8'));
    const strip=s=>String(s||'').replace(/<[^>]+>/g,' ').replace(/\\s+/g,' ').trim();
    const out=(window.GRAMMAR_CHAPTERS||[]).map(c=>{
      const secs=(c.sections||[]).map(s=>{
        if(s.type==='p'||s.type==='tip') return strip(s.html);
        if(s.type==='list') return (s.items||[]).map(strip).join('; ');
        if(s.type==='table') return (s.title?strip(s.title)+': ':'')+(s.head||[]).join(' | ')+' || '+(s.rows||[]).map(r=>r.join(' | ')).join(' / ');
        if(s.type==='examples') return (s.items||[]).map(it=>it.de+' = '+it.zh).join('; ');
        return '';
      }).filter(Boolean);
      return { id:c.id, no:c.no, title:c.title, de:c.de, summary:c.summary, secs:secs,
               existing:(c.questions||[]).map(q=>q.q), existingCount:(c.questions||[]).length };
    });
    console.log(JSON.stringify(out));
    """
    tmp = os.path.join(os.environ.get("TEMP", "."), "_grammar_dump.js")
    io.open(tmp, "w", encoding="utf-8").write(js)
    r = subprocess.run(["node", tmp, os.path.join(ROOT, "js", "data", "grammar.js")], capture_output=True)
    s = r.stdout.decode("utf-8", "replace").strip()
    return json.loads(s)


def ask_ai(ch, n, avoid_qs):
    sysmsg = ("你是资深德语教师，熟悉《当代大学德语1》（A1 水平）教材。你只输出严格 JSON，不输出任何其它文字。")
    kp = "\n".join("- " + x for x in ch["secs"])
    existing = "\n".join("- " + q for q in (avoid_qs or [])[:60])
    user = f"""为《当代大学德语1》语法第 {ch['no']} 章「{ch['title']}」（{ch['de']}）出 {n} 道练习题。

【本章知识点】
{kp}

【本章已有题目（不要重复或只是换词重复）】
{existing}

【出题要求】
1. A1 零基础水平，句子用常见简单词；每题必须紧扣上面的知识点。
2. 约一半选择题（type=choice），一半填空题（type=fill）。
3. 选择题：options 恰好 4 个互不相同的德语选项，answer 必须是 options 里某一个的原文（完全一致）；干扰项要是学生真会犯的错。
4. 填空题：题干中用 ___ 表示唯一要填的空（只有一个空），括号给中文/原形提示，如 "Er ___ (gehen) heute ins Kino."；a 是可接受答案数组（给 1~3 个正确写法，答案必须唯一确定，不要出开放答案）。
5. exp 用中文一句话讲清为什么（不超过 40 字）。
6. 不要出现 "以上都对/以上都不对" 之类选项。

只输出这种 JSON：
{{"questions":[
 {{"type":"choice","q":"...","options":["...","...","...","..."],"answer":"...","exp":"..."}},
 {{"type":"fill","q":"... ___ ...","a":["..."],"exp":"..."}}
]}}"""
    body = {
        "model": "deepseek-chat",
        "messages": [{"role": "system", "content": sysmsg}, {"role": "user", "content": user}],
        "response_format": {"type": "json_object"},
        "temperature": 0.8,
        "max_tokens": 8192,
    }
    for attempt in range(3):
        try:
            r = requests.post(API, headers={"Authorization": "Bearer " + KEY, "Content-Type": "application/json"},
                              json=body, proxies=PROXY, timeout=240)
            if r.status_code != 200:
                print("  HTTP", r.status_code, r.text[:200]); time.sleep(4); continue
            data = r.json()
            txt = data["choices"][0]["message"]["content"]
            obj = json.loads(txt)
            return obj.get("questions", []), data["choices"][0].get("finish_reason")
        except Exception as e:
            print("  retry", attempt + 1, repr(e)[:120]); time.sleep(4)
    return [], "error"


def norm_q(s):
    return re.sub(r"[\s\W_]+", "", str(s).lower())


def clean_questions(raw, ch, seen):
    out = []
    for it in raw:
        if not isinstance(it, dict):
            continue
        typ = it.get("type")
        q = str(it.get("q") or "").strip()
        exp = str(it.get("exp") or "").strip() or "见本章知识点。"
        if not q or len(q) > 160:
            continue
        key = norm_q(q)
        if key in seen:
            continue
        if typ == "choice":
            opts = [str(o).strip() for o in (it.get("options") or []) if str(o).strip()]
            ans = str(it.get("answer") or "").strip()
            if len(opts) != 4 or len(set(opts)) != 4 or ans not in opts:
                # 容错：answer 用字母 A-D
                if ans in "ABCD" and len(opts) == 4:
                    ans = opts["ABCD".index(ans)]
                elif ans and len(opts) == 4:
                    hit = [o for o in opts if o.lower() == ans.lower()]
                    if hit:
                        ans = hit[0]
                    else:
                        continue
                else:
                    continue
            if any(len(o) > 60 for o in opts):
                continue
            out.append({"type": "choice", "q": q, "options": opts, "a": opts.index(ans), "exp": exp})
            seen.add(key)
        elif typ == "fill":
            if "___" not in q:
                continue
            arr = it.get("a")
            if isinstance(arr, str):
                arr = [arr]
            arr = [str(x).strip() for x in (arr or []) if str(x).strip()]
            if not arr or len(arr) > 4:
                continue
            out.append({"type": "fill", "q": q, "a": arr, "exp": exp})
            seen.add(key)
    return out


def build_one(ch, n_each=25, calls=2):
    existing_keys = {norm_q(q) for q in ch["existing"]}
    seen = set(existing_keys)
    got = []
    for c in range(calls):
        avoid = ch["existing"] + [x["q"] for x in got]
        raw, fin = ask_ai(ch, n_each, avoid)
        clean = clean_questions(raw, ch, seen)
        got.extend(clean)
        print(f"  {ch['id']} call{c+1}: raw={len(raw)} clean={len(clean)} total={len(got)} finish={fin}", flush=True)
        time.sleep(1.5)
    # 统一 id
    for i, q in enumerate(got):
        q["id"] = f"{ch['id']}ai{i+1:02d}"
    return ch["id"], got


def main():
    args = sys.argv[1:]
    only = None
    n_each = 25
    calls = 2
    for i, a in enumerate(args):
        if a == "--only":
            only = args[i + 1]
        if a == "--n":
            n_each = int(args[i + 1])
        if a == "--calls":
            calls = int(args[i + 1])
    chapters = dump_chapters()
    if only:
        chapters = [c for c in chapters if c["id"] == only]
    existing_ai = {}
    if os.path.exists(OUT) and "--fresh" not in args:
        try:
            txt = io.open(OUT, encoding="utf-8").read()
            m = re.search(r"=\s*(\{.*\});?\s*$", txt, re.S)
            if m:
                existing_ai = json.loads(m.group(1))
        except Exception as e:
            print("load old fail", e)

    all_chs = dump_chapters()
    header = "/* generated by tools/build_grammar_ai.py - DeepSeek AI grammar practice questions by chapter; do not edit */" + chr(10)

    def save():
        out_obj = {c["id"]: existing_ai.get(c["id"], []) for c in all_chs}
        io.open(OUT, "w", encoding="utf-8", newline=chr(10)).write(header + "window.GRAMMAR_AI_QUESTIONS = " + json.dumps(out_obj, ensure_ascii=False) + ";" + chr(10))

    def work(ch):
        print("start", ch["id"], ch["title"], flush=True)
        cid, qs = build_one(ch, n_each, calls)
        return cid, qs

    with cf.ThreadPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(work, ch) for ch in chapters]
        for fut in cf.as_completed(futs):
            try:
                cid, qs = fut.result()
                existing_ai[cid] = qs
                save()
                print("saved", cid, len(qs), flush=True)
            except Exception as e:
                print("worker fail", repr(e)[:150], flush=True)

    save()
    tot = 0
    for c in all_chs:
        n = len(existing_ai.get(c["id"], []))
        tot += n
        print(f"{c['id']} {c['title']}: +{n} (orig {c['existingCount']} -> {c['existingCount'] + n})")
    print("TOTAL AI questions:", tot)


if __name__ == "__main__":
    main()
