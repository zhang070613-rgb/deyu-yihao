# 德语一号 · Deutsch Eins

面向《当代大学德语 1》预备单元（Vorkurs 1–6，246 词）+ 正式单元（Lektion 1–8，855 词，共 1101 词）的个人德语学习站。
纯静态 HTML / CSS / JS，无后端、无构建、可离线使用，设计走极简 Apple / Duolingo 路线。

在线访问：

- **国内直连（推荐，不用梯子）：https://deyu-yihao.netlify.app/**
- GitHub Pages：https://zhang070613-rgb.github.io/deyu-yihao/

> 两边都直接发布整站（同一套静态文件）；学习进度靠站内邮箱登录 + 云同步打通（后端在东京 VPS，CORS 白名单同时放行这两个域名）。
> 更新时：`git push origin main` → GitHub Pages 由 `.github/workflows/pages.yml`（Actions）自动发布；Netlify 跑 `python tools/deploy_netlify.py`。
> Netlify site：`deyu-yihao`，site_id `337edbc6-a177-4a58-ad42-6760ea126b3e`，已设 Public、已关 Netlify 角标。

## 功能

| 模块 | 说明 |
|---|---|
| 首页 | 今日计划、连续打卡、预备 6 单元 + 正式 8 单元进度、专项练习入口、13 章语法速览 |
| 墨墨背词 | 卡片正面**只显示德语单词**（eg. `der Tag, -e` 只显示 `Tag`），点开才显示完整形式、复数、词性、中文；**墨墨式四档反馈**：认识(Good) / 模糊(Hard) / 忘记(Again) / 熟知(永久不再复习)；**FSRS 自适应算法**（随机库 ts-fsrs 6.x，源自墨墨 DHP 模型，与 Anki 现用算法同源）：每词独立难度/稳定性/可提取性，目标记忆率 90%，最长 1 年；当天第一次反馈决定长期间隔，当天重复反馈只影响当天出现；**每日学习量 = 到期复习 + 新词（可自己输入 0–500）**，复习多时新词自动减少；**欠账弥补**：忘记欠 2 次「认识」、模糊欠 1 次「认识」，每次认识还 1 笔，欠账清零才完成/进度 +1（可累加，如忘记 2 次=欠 4 次认识）；**进度条只在欠账清零时前进**，欠账未清排到队尾 |
| 听写练习 | 听音写词 · 听音写中文 · 看中文写德语 · 混合模式；ä/ö/ü/ß 快捷键；ae/oe/ue/ss 等价；名词只写单词也算对但提醒带冠词；不会的可以看答案，错词自动进错题本 |
| 模拟考试 | 约 60% 词汇听写 + 40% 语法题；计时、答题卡、可跳题，交卷出分（百分制）、逐题解析，错题自动入错题本 |
| 语法 13 章 | 人称 → 动词变位 → 冠词 → 句式 → 疑问词 → 数字时间命令式 → 情态动词 → 可分动词 → 现在完成时 → 介词 → 方位动词 → 过去时 → 代副词；每章含讲解、变格/变位表、例句（可听发音）和 6–11 道语法专项题 |
| 错题本 | 词汇错题 / 语法错题分开；重练答对即移出 |
| 统计与设置 | 累计答题、正确率、连续天数、14 天答题图、单元/语法进度、模拟考试记录；每日新词/题量/语速设置；导出/导入备份、重置进度 |

所有进度存在浏览器 `localStorage`（键 `deyu1_state_v1`），不上传服务器；换设备前在「统计 → 数据备份」导出 JSON。

### 学习日与打卡
- **每天凌晨 4 点刷新学习日**（00:00–03:59 仍算前一天，对齐墨墨）；页面会轮询/定时到 4:00 自动刷新当天状态，跨天自动清掉未完成标记。
- **打卡**：当天学习量内背完后，**结算页和「墨墨背词」页都直接显示打卡卡片**（大号「打卡（叮～）」按钮）；点击播放 Web Audio 合成的「叮」铃声并**自动跳转到打卡日历**；打卡完成后「墨墨背词」页才出现「自由复习（可选）」（纯练习，不改 FSRS、不占学习量）。完成进度用 `state.dayDone[学习日]` 账本直接记录已完成的词 id（不依赖日期推算），并支持多标签页 `storage` 同步。
- **打卡日历**：`#/calendar` 展示今年 12 个月，绿块 = 已打卡、浅绿 = 有学习记录、绿框 = 今天；点任意日期查看当天打卡/学习记录。

## 本地预览

```bash
cd D:\AI\deyu-yihao
python -m http.server 8765
# 浏览器打开 http://127.0.0.1:8765/
```

也可以直接双击 `index.html`（数据用 `<script>` 全局变量，不依赖 `fetch`；发音 mp3 用相对路径同样可播）。

## 项目结构

```
deyu-yihao/
├─ index.html
├─ css/style.css
├─ js/
│  ├─ data/words.js      ← 由 tools/build_vocab.py 生成（不要手改）
│  ├─ data/grammar.js    ← 13 章语法讲解 + 118 道语法题（可手改）
│  ├─ core.js            ← 数据整理、localStorage、判分、SRS、队列生成
│  ├─ audio.js           ← 播放 mp3 / 语音回退
│  └─ app.js             ← 路由 + 全部页面
├─ audio/                ← 1101 个单词 mp3 + 62 个例句 mp3（Edge-TTS）
├─ source/
│  ├─ vocab/*.txt        ← 词库源文件（预备单元一~六 + 第一单元~第八单元 = Lektion 1–8）
│  └─ vocab_parsed.json  ← 解析结果（中间产物）
└─ tools/
   ├─ build_vocab.py     ← txt → js/data/words.js
   ├─ build_audio.py     ← 单词发音（增量）
   ├─ build_audio_examples.py ← 语法例句发音（增量）
   └─ test_*.py          ← Playwright 端到端测试脚本
```

## 更新词库 / 加新单元

1. 把新单元的 txt 丢进 `source/vocab/`，格式与现有文件一致（`德语原样  中文意思  性别标注`，末列 `阳性/阴性/中性/复数/—`，双冠词写 `阳性/中性` 等，可分动词写 `nach/gehen`）。
   - 文件名 `预备单元X.txt`（X = 一~十二）→ Vorkurs，unit 1–6，stage = vorkurs
   - 文件名 `第X单元.txt`（X = 一~十二）→ Lektion，unit 7–14（第一单元 = Lektion 1 = unit 7），stage = lektion
2. 重新生成数据与发音（Edge-TTS 不读系统代理变量，需要显式传 `HTTPS_PROXY`）：

```bash
python tools/build_vocab.py          # 重新生成 js/data/words.js
HTTPS_PROXY=http://127.0.0.1:10808 python tools/build_audio.py   # 只给新词补 mp3（已存在的自动跳过）
```

3. 发布更新：`python tools/deploy_netlify.py`（Netlify 整站）；再 `git add -A && git commit -m "..." && git push origin main`（GitHub Pages 由 Actions 工作流 `.github/workflows/pages.yml` 自动部署）。

## 更新语法 / 题库

改 `js/data/grammar.js`：
- 讲解在 `sections`（支持 `p / list / table / examples / tip`）
- 题目在 `questions`：`choice`（`options` + `a` 索引）或 `fill`（`a` 可接受答案数组），每题带 `exp` 解析
- 新增 or 修改例句后运行 `python tools/build_audio_examples.py` 补发音

## 判分规则

- **德语输入**：忽略大小写与标点；`ä/ö/ü/ß` 可写成 `ae/oe/ue/ss`；`answer` 与 `alts` 任一匹配即对；名词只写单词命中 `alts`，算对并提示完整形式要带冠词；差 1–2 个字母提示「就差一点点」。
- **中文输入**：按 `，；、！？` 拆分义项，命中任一项或完整包含即对（如「妇女」「太太」都算对）。
- **语法填空**：忽略大小写、标点、变音符号写法后与可接受答案比对。

## 致谢

详见 [THIRD_PARTY.md](THIRD_PARTY.md)。词库来自用户提供的《当代大学德语第一册词库》预备单元 1–6 + 正式单元 1–8 txt；发音由 Microsoft Edge-TTS（de-DE-KatjaNeural）生成，仅供个人学习使用。
