# 泰深词库（taishen-dict）

[![Version](https://img.shields.io/badge/dict-2026.12.02.1-blue.svg)](https://github.com/EricXu20266/taishen-dict/releases)
[![License](https://img.shields.io/badge/code-MIT-green.svg)](LICENSE)

[泰深输入法（taishenIME）](https://github.com/EricXu20266/taishenIME) 的独立词库工程与自动化构建管线。

词库与输入法客户端完全解耦迭代：通过一条可复现管线将多源开源词表与人工精修规则编译为 `system_dict.db`（系统词库）、`domains.db`（40 领域词库）、`common.db`（常用词与高频口语优先级表）、`bigram.db`（38.6 万组上下文搭配表）及 `polyphone_misread.txt`（多音字易错读音映射表），经双向 SHA256 对账后单向同步至输入法消费。

---

## 核心设计原则

- **词库与客户端职责分离**：输入法主仓库只读消费构建产物；一切补词、调频、纠音、去碎片均在本仓库 `curate/` 源层完成，杜绝双端分叉。
- **重质不唯量（生僻与碎片沉底）**：词库不是越大越好。对 1,100+ 罕用古字与 6,600+ 跨词残片执行「降权沉底而非物理删除」——翻到末页仍可查，但绝不污染日常输入前几页。
- **口语优先纠偏**：针对传统开源词典偏新闻书面语（如「向」压过「想」、「推进」排前列而日常口语缺失）的通病，专项补充近万条日常口语表达、主谓短语与现代科技/职场/游戏词汇。
- **全链路音节边界与多音字校准**：词条统一采用音节分隔标注（如 `zhong'guo`、`san'ge'zi`）消除切分歧义；独立维护多音字补读音与 2 万条常见误读映射。
- **构建可校验、同步必对账**：内置自动化校验阀门（简繁分流、表完整性、序号连续、搭配表自洽），构建生成 `VERSION.json` 清单，同步前后双向校验 SHA256。
- **许可清晰合规**：数据源均为 MIT / ODC-BY / CC BY-SA 4.0；维基派生部分需署名并相同方式共享，代码与产物的许可分区见文末。

---

## 当前产物规模（`2026.12.02.1`）

| 产物文件 | 内容与表结构 | 当前规模 | 输入法消费点 |
|---|---|---|---|
| `output/system_dict.db` | `system_dict`（简体）+ `system_dict_trad`（原生繁体） | **371,902** 简体词 + **18,669** 繁体词 | 基础系统词库查询与音节切分 |
| `output/domains/domains.db` | `domain_words` + `domain_words_trad`（合并 **40 个领域**） | **176,620** 简体词 + **19,872** 繁体词 | 专业学科、日常口语、现代新词、游戏与专名分级召回 |
| `output/common.db` | `common_words(rank, pinyin, word)`（行序即优先级） | **2,619** 条核心常用字词与口语短语 | 第一屏常用字保护与口语先验打分 |
| `output/bigram.db` | `context_prior(prev, next, count)`（1–6 档位） | **385,992** 组精选相邻词搭配 | 前文智能联想与长串拆组消歧 |
| `output/polyphone_misread.txt` | 易错多音字读音映射表（精确键匹配） | **20,000** 条映射 | 单字、词组与整句常见读音偏差温和纠偏 |
| `output/VERSION.json` | 版本号 + Git Commit + 各产物 SHA256 与表行数 | — | 打包前置校验与跨仓同步对账指针 |

---

## 目录结构

```
taishen-dict/
├── pipeline.py                     # 主构建管线：采集 → 清洗 → 音节注音 → 调频 → 简繁分集 → 输出 → 校验
├── domains.yaml                    # 21 个维基百科分类领域定义（增删自动采集领域改此处）
├── curate/                         # 人工精修源数据（入版本库，唯一手工维护入口）
│   ├── common_dict.txt             # 常用词与高频口语优先级表（pinyin<TAB>word，行序即优先级）
│   ├── boost.yaml                  # 日常打字高频词加成倍数表
│   ├── demote.yaml                 # 新闻/书面虚高词降权除数表
│   ├── fragments.txt               # 跨词碎片降权清单（频次压至 1 沉底，保留可查性）
│   ├── longwords.txt               # 被分词切碎的高频长词还原补入表
│   ├── extra_words.txt             # 高频缺词补充与生僻单字频次校准表
│   ├── extra_readings.txt          # 多音字补充读音表（353+ 条人工逐条审核，输出阶段独立追加）
│   ├── pinyin_fix.txt              # 历史注音勘误覆盖表（如银行类、会计法、去哪儿等）
│   └── domains/                    # 19 个精选领域源 txt（口语/现代/网语/游戏/专名/科学补充 + THUOCL 11 域）
├── sources/                        # 基础数据源采集器
│   ├── jieba.py                    # jieba 基础词典解析（MIT）
│   └── wiki.py                     # 中文维基百科分类词条提取（CC BY-SA 4.0）
├── output/                         # 构建输出代码与产物目录（db 产物均 gitignore）
│   ├── sqlite.py                   # 生成 system_dict.db（简繁双表）
│   ├── domains.py / domains_db.py  # 合并 40 领域 txt 并编译 domains.db
│   └── polyphone_misread.txt       # 多音字误读映射表产物
├── tools/                          # 专项构建、清洗、校验与同步工具链
│   ├── verify_build.py             # 构建校验阀门（双表完整/简繁不串/common 连续/bigram 自洽）
│   ├── sync_to_ime.py              # 双向 SHA256 对账并单向同步至 taishenIME/resources/
│   ├── versioning.py               # 与 IME 共享当日递增版本号空间
│   ├── update_version.py           # 局部重建后幂等刷新 VERSION.json
│   ├── build_common_db.py          # curate/common_dict.txt → output/common.db
│   ├── build_bigram.py             # 语料提取与相邻词搭配表构建
│   ├── merge_context_prior.py      # 多源搭配表四道闸门清洗与合并
│   ├── gen_polyphone_misread.py    # 生成常见多音字误读映射表
│   ├── reannotate_pinyin.py        # 词库音节分隔符重注工具
│   ├── analyze_fragments.py        # 跨词残片识别与还原分析工具
│   └── collect/                    # 增量新词采集通道（维基 dumps 离线 / 19 源中文 RSS 新闻）
└── docs/                           # 采集方法论、碎片治理与搭配表验收记录
```

---

## 快速使用

### 1. 安装依赖

```bash
pip install pypinyin pyyaml zhconv
```

### 2. 构建词库

```bash
# 完整构建（含维基分类采集 → 注音 → 调频 → 简繁分流 → 导出 db → 校验阀门 → VERSION.json）
python pipeline.py

# 日常调校快速重建（复用已有维基领域缓存，约 30 秒跑完）
python pipeline.py --reuse-wiki
```

仅修改 `curate/common_dict.txt` 时，也可走轻量局部重建：

```bash
python tools/build_common_db.py
python tools/update_version.py
```

### 3. 同步至泰深输入法

```bash
# 默认同步至同级目录 ../taishenIME/resources/（亦可传入自定义路径）
python tools/sync_to_ime.py
```

同步流程包含严格的双重防呆：
1. **同步前对账**：核验 `output/` 下各 `.db` 的实时 SHA256 是否与 `output/VERSION.json` 完全一致（防止手动改脏产物或漏刷清单）；
2. **文件同步**：复制 `system_dict.db`、`domains/domains.db`、`common.db`、`bigram.db`、`VERSION.json`、`common_dict.txt`、40 个 `domains/*.txt` 及 `polyphone_misread.txt`；
3. **同步后对账**：再次核验 `taishenIME/resources/` 落地文件的 SHA256，确保跨仓复制零损坏。

---

## 人工精修体系（`curate/` 维护指南）

无需修改 Python 代码，直接编辑 `curate/` 下对应文件并重跑构建即可精调候选体验：

| 场景需求 | 修改文件 | 格式与生效逻辑 |
|---|---|---|
| 调整首屏常用字/高频口语顺位 | `curate/common_dict.txt` | `拼音<TAB>词`，行号越靠前优先级越高 |
| 抬升日常词 / 压低新闻套话 | `curate/boost.yaml` / `demote.yaml` | `词: 倍数` 或 `词: 除数` |
| 压制跨词残片（不删词） | `curate/fragments.txt` | 每行一词，构建时频次统一压为 `1` |
| 还原被切碎的高频长词 | `curate/longwords.txt` | `词<TAB>音节分隔拼音<TAB>频次` |
| 补充缺失词条或校准单字词频 | `curate/extra_words.txt` | `词<TAB>音节分隔拼音<TAB>频次` |
| 为多音字/词增加合法读音 | `curate/extra_readings.txt` | `词<TAB>音节分隔拼音<TAB>频次`（独立追加，支持一词多音） |
| 修正自动注音错误 | `curate/pinyin_fix.txt` | `词<TAB>正确音节分隔拼音`（覆盖默认注音） |

> **注音格式约定**：多字词手写拼音统一使用单引号分隔音节（如 `zhong'guo`、`qu'na'er`），单字不带分隔符。

---

## 40 个专业与场景领域词库

构建产物 `output/domains/` 共合并 **40 个领域**，并按场景区分优先级（热域默认赋予 `domain_heat=1` 参与常规优先召回；专名域赋予 `domain_heat=0` 避免生僻人名地名抢占日常同音词，但完整输入时依然精准可达）：

- **21 个维基自动采集领域（`domains.yaml`）**：计算机、数学、物理、化学化工、生物、地理地质、天文、气象、成语、医学、法律、经济金融、哲学、历史、文学、体育、军事、农业、艺术、饮食、心理学
- **11 个清华开放中文词库领域（`thuocl_*.txt`）**：IT、财经、医学、法律、成语、地名、历史名人、古诗词、汽车、饮食、动物
- **8 个专项精修与增量采集领域**：
  - `conversation`：日常高频口语对话与短语组合
  - `modern`：现代科技、AI 大模型、数字化办公与新兴概念
  - `forum_slang` / `network_slang`：社区热词与网络流行表达
  - `game`：主流网游与游戏交流常用词（含魔兽世界等 860+ 高频词）
  - `computer_extra` / `sci_extra`：离线语料筛选补充的计算机与自然科学术语
  - `proper_noun`：公众人物、地名、机构与事件专名（`domain_heat=0` 非热域隔离）

> **维护注意**：`pipeline.py` 会将 `curate/domains/*.txt` 复制合并至 `output/domains/`。若需给维基自动采集域（如 `computer`）手工补词，请写入独立命名的 `computer_extra.txt`，切勿在 `curate/domains/` 下创建与 `domains.yaml` 同名的文件，以免覆盖自动采集结果。

---

## 上下文搭配表（`bigram.db`）与增量采集

### 1. 相邻词搭配表（`bigram.db`）
单靠词频无法解决同音拆组歧义（例如 `dianjishiyong` 中「电机」单看词频高于「点击」，但真实表达是「点击使用」）。搭配表经多源语料统计与**四道清洗闸门**（剔除双单字噪声、单字后词污染、低频偶然共现及简繁混杂），保留 **38.6 万组**高置信度相邻词搭配（归一化为 1–6 档）：

```bash
# 从语料构建搭配表
python tools/build_bigram.py --limit 50000
```

### 2. 三通道外部新词采集与三档分流
除基础词源外，`tools/collect/` 提供维基分类 API、离线维基 Dumps 与 19 个中文新闻 RSS 源三条增量采集通道，采集候选统一按三档分流入库：**A 档领域术语**进对应热域、**B 档专有名词**进 `proper_noun` 非热域、**C 档跨词碎片**直接丢弃。详见 [docs/COLLECTION.md](docs/COLLECTION.md)。

---

## 自动化校验阀门

`tools/verify_build.py` 在每次 `pipeline.py` 末尾强制执行（任一检查不通过即返回非零退出码并阻断发布）：

1. **双表结构完备**：验证 `system_dict.db` 与 `domains.db` 简繁双表均存在且非空；
2. **简繁纯净度门禁**：断言简体表未发生大规模繁体字混入污染；
3. **常用词序对账**：断言 `common.db` 的 `rank` 从 `0..N-1` 严格连续且与 `curate/common_dict.txt` 逐行一致；
4. **搭配表自洽性**：校验 `bigram.db` 档位区间与词条合法性。

---

## 数据源致谢与开源许可（License）

| 数据源 / 工具 | 用途 | 许可证 | 商用合规 |
|---|---|---|---|
| [jieba](https://github.com/fxsjy/jieba) | 基础词条与初始词频 | MIT | ✅ |
| [pypinyin](https://github.com/mozillazg/python-pinyin) | 汉字拼音注音 | MIT | ✅ |
| [THUOCL](https://github.com/thunlp/THUOCL) | 11 领域开放中文词库 | MIT | ✅ |
| [中文维基百科](https://zh.wikipedia.org) | 领域分类词条与基础共现统计 | CC BY-SA 4.0 | ✅（需署名 + 相同方式共享） |
| [rime-ice 雾凇拼音](https://github.com/iDvel/rime-ice) | 候选验证参考（未复制其词典） | GPL-3.0 | 仅参考引用 |

**许可分区**

- `pipeline.py`、`sources/`、`tools/`、`output/` 代码：MIT License（见 [LICENSE](LICENSE)）
- `curate/` 手写精修内容：MIT
- 词库数据产物 `system_dict.db` / `domains.db` / `common.db` / `bigram.db`：
  - 来自 jieba、THUOCL、pypinyin 的条目：MIT
  - 来自中文维基百科的派生条目：CC BY-SA 4.0，再分发须保留维基署名、注明经清洗与繁简归一修改，并以相同许可共享该部分
- 二次分发词库产物时请一并保留本段与上游致谢
