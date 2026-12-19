#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""为语法章节例句生成发音：audio/<chapterId>-ex<idx+1>.mp3（增量跳过）"""
import asyncio
import json
import os
import subprocess
import sys

import edge_tts

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDIO = os.path.join(ROOT, "audio")
VOICE = "de-DE-KatjaNeural"
RATE = "-5%"


def load_examples():
    js = os.path.join(ROOT, "js", "data", "grammar.js")
    code = (
        "global.window={};require(%r);"
        "const out=[];window.GRAMMAR_CHAPTERS.forEach(ch=>{"
        "ch.sections.forEach(s=>{if(s.type==='examples'){s.items.forEach((it,i)=>"
        "out.push({id:ch.id+'-ex'+(i+1),text:it.de}));}});});"
        "console.log(JSON.stringify(out));"
    ) % js
    r = subprocess.run(["node", "-e", code], capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        print(r.stderr)
        sys.exit(1)
    return json.loads(r.stdout)


async def gen(sem, text, path):
    if os.path.exists(path) and os.path.getsize(path) > 500:
        return "skip"
    async with sem:
        for attempt in range(3):
            try:
                tts = edge_tts.Communicate(text, VOICE, rate=RATE)
                await tts.save(path)
                if os.path.getsize(path) > 500:
                    return "ok"
            except Exception as e:
                if attempt == 2:
                    return "ERR %r: %s" % (text, e)
                await asyncio.sleep(1.2 * (attempt + 1))
    return "empty"


async def main():
    items = load_examples()
    os.makedirs(AUDIO, exist_ok=True)
    sem = asyncio.Semaphore(4)
    results = await asyncio.gather(*[gen(sem, it["text"], os.path.join(AUDIO, it["id"] + ".mp3")) for it in items])
    print("examples:", len(items), "ok:", results.count("ok"), "skip:", results.count("skip"), "err:", [r for r in results if r.startswith("ERR") or r == "empty"][:10])


if __name__ == "__main__":
    asyncio.run(main())
