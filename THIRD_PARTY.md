# 第三方参考与致谢

本项目在动工前调研了 GitHub 上的德语学习开源项目，界面与代码为本项目重写，交互设计与实现思路借鉴了以下项目：

| 项目 | 链接 | 借鉴内容 |
|---|---|---|
| `winghofeng/german-vocab-app`（MIT） | https://github.com/winghofeng/german-vocab-app | 中文→德语输入练习、词库 JSON、变音符号归一（ae/oe/ue/ss）、随机/顺序模式；本项目 `gradeGerman` 的归一化与连错给答案思路源自该项目 |
| `zmx-felix/german-a1-site` | https://github.com/zmx-felix/german-a1-site | 纯静态无构建架构、`<script>` 全局数据免 fetch、点击发音、闪卡与遮中文自测、按课/语法组织内容 |
| `messerliang/DeutscheWoeter` | https://github.com/messerliang/DeutscheWoeter | 看中文拼写德语、名词需冠词+复数、ä/ö/ü/ß 快捷输入、易错词本地记录 |
| `wenkaiqu014-hue/deutsch-woerter` | https://github.com/wenkaiqu014-hue/deutsch-woerter | 选义/选词/拼写/自检的题型组合、离线 PWA 与预生成发音包的思路 |
| `xiejinkun0625/german-word-cards` | https://github.com/xiejinkun0625/german-word-cards | 进度分级、测验与统计面板的交互参考 |

| `open-spaced-repetition/ts-fsrs`（MIT） | https://github.com/open-spaced-repetition/ts-fsrs | **墨墨背词板块的调度算法**：FSRS-6（Free Spaced Repetition Scheduler，源自墨墨背单词 DHP 记忆模型 / KDD'22 SSM-MMC 论文）；本项目内嵌压缩版 `js/vendor/fsrs.min.js`（ts-fsrs 6.0.1，MIT），许可证见 `js/vendor/ts-fsrs.LICENSE` |

### MIT License（winghofeng/german-vocab-app）

```
MIT License

Copyright (c) winghofeng

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

词库内容由用户提供（来自《当代大学德语 1》预备单元词表整理）；发音由 Edge-TTS（`de-DE-KatjaNeural`）生成，仅供个人学习使用。
