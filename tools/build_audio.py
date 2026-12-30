#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
为词库每个词条生成德语发音（Edge-TTS，de-DE-KatjaNeural），输出 audio/<id>.mp3。
增量：已存在的文件自动跳过。
用法：python tools/build_audio.py [--force]
"""
import asyncio
import json
import os
import sys

import edge_tts

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARSED = os.path.join(ROOT, "source", "vocab_parsed.json")
AUDIO = os.path.join(ROOT, "audio")
VOICE = "de-DE-KatjaNeural"
RATE = "-8%"
# Edge-TTS 不走系统环境代理变量，需要显式传：HTTPS_PROXY=http://127.0.0.1:10808 python tools/build_audio.py
PROXY = os.environ.get("HTTPS_PROXY") or os.environ.get("HTTP_PROXY") or None


async def gen_one(sem, text, path, force=False):
    if not force and os.path.exists(path) and os.path.getsize(path) > 500:
        return "skip"
    async with sem:
        for attempt in range(3):
            try:
                tts = edge_tts.Communicate(text, VOICE, rate=RATE, proxy=PROXY)
                await tts.save(path)
                if os.path.getsize(path) > 500:
                    return "ok"
            except Exception as e:
                if attempt == 2:
                    return f"ERR {text!r}: {e}"
                await asyncio.sleep(1.2 * (attempt + 1))
    return "empty"


async def main():
    force = "--force" in sys.argv
    data = json.load(open(PARSED, encoding="utf-8"))
    os.makedirs(AUDIO, exist_ok=True)
    jobs = []
    for u in data["units"]:
        for w in u["words"]:
            path = os.path.join(ROOT, w["audio"].replace("/", os.sep))
            jobs.append((w["speak"], path))
    sem = asyncio.Semaphore(6)
    results = await asyncio.gather(*[gen_one(sem, t, p, force) for t, p in jobs])
    ok = results.count("ok"); skip = results.count("skip")
    errs = [r for r in results if r.startswith("ERR") or r == "empty"]
    print(f"total={len(jobs)} ok={ok} skip={skip} err={len(errs)}")
    for e in errs[:20]:
        print(" ", e)


if __name__ == "__main__":
    asyncio.run(main())
