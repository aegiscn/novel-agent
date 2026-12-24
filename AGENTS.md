# Novel-Agent（网文创作 AG）统一入口

> Cursor / Cline / Magpie 共用本文件。细则 Skills 见 `skills/`；引擎见 `engine/`；书目见 `books/`。

## 启动自检与书架路由

**首次对话且用户未指定写章/审稿/开书动作时**：

1. 调用 MCP `list_books` 或扫描 `books/`（跳过 `_template`）。
2. 汇报每书：目录名、已写章数（`02_正文/第*章*.md`）、最新章号。
3. 询问用户：**继续连载**（指定书目+章号）或 **开新书**（走 `skills/book-architect` + `init_new_book`）。

上书：你本地的 `books/<书目目录名>/`（`list_books` 扫描，跳过 `_template`）；仅一本书时可省略 `book_name`。

## 工具降级自愈（UB/WIN 双端）

1. **优先**：客户端原生编辑、MCP `novel` 服务（`engine/novel_mcp_server.py`）。
2. **无 editor / 无 MCP**：终端 **单行** `python -c`（Windows/Linux 通用；仅当 `python` 缺失时再试 `python3`），`encoding="utf-8"`、`newline="\n"`，路径用 `pathlib.Path`；可 `import` `engine` 模块函数。
3. **严禁**：调用 `editor` 工具；在项目内留存临时 `.py` 脚本。

## 单章流水线

1. `prepare_chapter(chapter_num, book_name?)` → 内化 `task_card_top` + **`voice_anchors.md`**
2. **【写前硬规划卡 · ⓪关系 + 八栏门禁（未完整输出禁止写正文）】** — 细则见 [`skills/prewrite_plan_card.md`](skills/prewrite_plan_card.md)。**先理顺人物关系与称呼，再写戏；人味在规划锁死，不靠 QC 漂洗。**
   - **⓪ 人物关系**：读 `人物关系简图.md`，按场景列「关系场」（家人/朋友/长辈/商务等**称谓档位** + ✗禁）；非写死单一称呼（关系不清不动笔）。
   - ① **承接锚点**；② **主场景×≤2**（每场：具体阻碍 + **≥3 轮交锋意图** + 至少一处办事狼狈；禁分镜/SOP/菜单式谈判）；③ **博弈与算账**（含「本章是否报账」）；④ **道具与喻体**（单场景道具 ≤2，同一喻体全章 ≤2，标明只用一次处）；⑤ **角色声线**（有台词者 archetype；**林烨规划里写 ≥2 句带 voice_openers 的粗糙原话**）；⑥ **配角提问纪律**（列出禁止的读者采访题 + 改为此刻会说的具体一句）；⑦ **技术/信息投放**（口头承诺须规划两次打断、留纸；心理只写一句具体怕露馅，禁脑内名词串）；⑧ **章末钩子与拆章**（具体危机/电话/物件，禁章末讲评口号）。
   - **场景集中**：单章最多 **2 个核心主场景**；转场 1~2 句；**严禁**多地点打卡流水账。
   - **阶梯拆章**（写完再切）：
     - 总字数 `3200~5000` 字：单章成篇；
     - 总字数 `5001~7500` 字：在预留转折点拆为 **2 章**（每章 ≥2500 字）；
     - 总字数 `>7500` 字：在预留转折点拆为 **3 章**（每章 ≥2500 字）；
     - 拆分后的每一章都必须补全独立章名与章末钩子，禁写结尾升华拔高。
3. 依规划卡一气呵成写正文：**执笔 3200 字打底**（skills 全开、主场景写透），上不封顶；完稿后按第 2 步「阶梯拆章」在预留刀口切分。  
   **写中字数门禁**：每完成一个主场景、以及宣称「初稿完成」前，必须自测字数（`qc_check --footer-only <章号>` 或等价计字）；**<3000 视为未写完、继续写**；禁止先交一千来字再机械扩写。  
   **双层口径**：成稿目标 **≥3200**；正式质检 **≥2500 即合格**（F13 WARN）；**<2200 硬伤 FAIL**。
4. `python engine/qc_check.py --book <书目> --file <章文件>` 或 MCP `qc_check_chapter`（拆章则**每章各检**）——**仅兜底硬伤与辅助 WARN；不可替代第 2 步规划。**
5. **硬伤熔断**：同一章 FAIL 最多修 **1** 次并复检；仍 FAIL → 写入该书 `00_核心设定/连载挂机日志.md` 后放行，禁止死循环。**若人味/采访体/口号对白成群，视为规划失败，应回到第 2 步重规划再写，禁止连 patch 也别靠多跑 QC。**
6. **状态结算**：单章 → `commit_chapter_state`；若拆为 **2 章或 3 章**，必须逐章通过 `qc_check.py` 质检，并按章拆分资金与时间线（连续章号调用 `commit_split_chapter_run` / `commit_split_chapter_pair` 或依次 `commit_chapter_state`），**严禁跳号或漏账**；可选 `promote_golden:true` 在人审后晋升黄金回归章。  
   **正文用钱**：账目精确仅面板/commit；非缺钱/大额门槛/筹钱戏勿写成账本（见 `book_config` `money_in_prose` + `chapter-writer`）。

## AG 进化闭环（人工修改反向蒸馏 · 黄金样本 · 痛点聚类）

> 配置：`skills/ag_evolution.yaml`；本书台账：`books/<书>/00_核心设定/AG进化台账.md`；引擎：`engine/ag_evolution.py`（MCP 同名工具）。

| 环节 | 命令 / MCP | 说明 |
|------|------------|------|
| **反向蒸馏** | `ag_distill_human_edit` / `python engine/ag_evolution.py distill --book <书> --file <章> [--from-git]` | 基于 git diff 或 `--before` 改稿对比，**只提案**写入台账；人审后再改 `book_config` / `skills` / 原型库，并 `qc_check --regress` |
| **黄金晋升** | `ag_promote_golden` / `promote --force` 或 `commit_chapter_state(promote_golden:true)` | qc **零 FAIL** + 字数/WARN 门槛 → 复制到 `tests/golden/` + `promotion_registry.json` |
| **痛点聚类** | `ag_pain_cluster_scan` / `pain-scan` | 周期性扫全书 WARN 码频度 + 挂机日志关键词，报告写入台账第三节 |

**纪律**：模式性错误才蒸馏进规则；一次性笔误只改正文。黄金章人审认可后再晋升，避免把草稿锁进回归。

### 共享引擎 · 他人优化回灌

只分发 **`engine/` + `skills/` + `tests/` + 入口文档** 时，各人书稿留在本地 `books/<自建>/`，**不必**上传正文。别人改引擎/Skil 后通过 **PR/Issue** 合并回主仓，全员 `pull` 即升级 AG。流程与 PR 模板见 **[CONTRIBUTING.md](CONTRIBUTING.md)**（模式↑引擎、IP↓私有、`distill` → 人审 → `regress`）。  
每写完 **N 章**（默认 5）`commit_chapter_state` 会生成 **`AG回传提醒.md`** + 任务 **`AG 回传提醒`**（仍须对方主动 PR，**不**自动上传）。

## 质检权威

- 词表/阈值：`books/<书>/00_核心设定/book_config.yaml`
- 执行：`engine/qc_check.py --book <书目>`
- 写前读：`skills/chapter-writer/SKILL.md`（七大防幼稚铁律 + 顺势爆量与阶梯拆章）
- 写后读：`skills/chapter-reviewer/SKILL.md`（Humanizer-zh 八项）

## 目录约定

```
AGENTS.md                 # 本文件
engine/novel_mcp_server.py
engine/qc_check.py
engine/ag_evolution.py
skills/{book-architect,chapter-writer,chapter-reviewer}/SKILL.md
books/_template/          # 开书克隆源
books/<NN_书名>/          # 单书工作区根目录，标准子目录如下：
books/<书名>/00_核心设定   # book_config、voice_anchors、人物/面板/日历/账本等
books/<书名>/01_大纲与细纲 # 总纲与分卷细纲
books/<书名>/02_正文       # 第XXX章 标题.md
books/<书名>/03_发布导出   # 纯净 .txt 发布稿
INDEX.md                  # 书架总览（极简）；每书章表见 books/<书名>/INDEX.md
```

每本书目录统一为：`books/<书名>/{00_核心设定,01_大纲与细纲,02_正文,03_发布导出}`。

- `00_核心设定`：`book_config.yaml`、`voice_anchors.md`、人物/面板/日历/前情/伏笔/挂机日志等单书状态真相源
- **正文 A/B**（可选）：`book_config.yaml` → `variants`（如 `v0`=`02_正文_v0_*` 冻结对照，`v1`=`02_正文` 主轨）；`python engine/ag_evolution.py compare --book <书目>`；`qc_check --variant v0`；说明见 `00_核心设定/版本对比/README.md`
- `01_大纲与细纲`：全书总纲、分卷细纲（写前硬规划卡须对齐本章细纲节拍）
- `02_正文`：`第XXX章 标题.md`（仅收录已结算章节；拆章后连续章号文件各一份）
- `03_发布导出`：对外纯净 `.txt`（`python engine/publish_export.py --book <书目>`，**不含**章末 `【稿尾】字数·QC`）

本仓库为**引擎分发仓**：克隆后在 `books/` 自建书目即可，无固定目录名、无维护者私有示例书。

## MCP 配置

- Cursor：`.cursor/mcp.json` → `engine/novel_mcp_server.py`，`command`: **python3**，环境 `PYTHONUTF8=1`
- Cline：`.cline/cline_mcp_settings.json`（说明见 `.cline/README.md`）；**勿**使用已删除的 `.cline/skills`、`.cline/scripts`

## 编码锁

根目录 `.editorconfig` + `.gitattributes`：UTF-8、LF。
