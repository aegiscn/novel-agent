# Novel-Agent Engine

面向 **长篇小说连载** 的 Agent 工作流引擎：写前规划卡、声线/关系门禁、章节质检（QC）、MCP 工具链、人工改稿蒸馏与协作回灌。**本仓库只发布引擎与模板，不含任何作者私有连载正文。**

> **怎么用**：`git clone` 本仓 → 在 `books/` 下复制 `_template` 开自己的书 → 用 MCP/终端写章。**不需要**维护第二套「引擎目录 + 连载目录」；书目名自定（如 `02_我的玄幻`），与维护者本地路径无关。

**GitHub**：https://github.com/aegiscn/novel-agent

---

## 本仓库有什么 / 没有什么

| ✅ 包含 | ❌ 不包含（请留在本地 `books/<你的书>/`） |
|--------|------------------------------------------|
| `engine/`：MCP 服务、质检、发布导出、AG 进化 | 已连载章节正文、人物小传、伏笔与财务面板真值 |
| `skills/`：写章 / 审稿 / 开书 Skill + 规划卡 | 未脱敏剧情、平台账号、私密台账 |
| `tests/`：QC 负向样本 + 黄金章回归 | 整本 `01_xxx` 示例书（维护者私有） |
| `books/_template/`：开书克隆骨架 | |

---

## 环境要求

- **Python 3.10+**（命令统一用 `python3`；Windows 可装 `python` 或 `python3`）
- 编辑器任选：**Cursor**、**VS Code + Cline**、或其它支持 MCP 的客户端
- 可选：本机 **Git**（蒸馏 `distill --from-git`、协作 PR）

---

## 克隆与第一次运行

```bash
git clone https://github.com/aegiscn/novel-agent.git
cd novel-agent
PYTHONUTF8=1 python3 engine/qc_check.py --regress   # 自检引擎是否正常
```

在 `books/` 下 **新建你的书目目录**（不要只依赖 `_template` 空壳不写书）：

- 复制 `books/_template/` → `books/02_我的书名/`（目录名建议 `NN_简短中文名`）
- 改 `00_核心设定/book_config.yaml`、`voice_anchors.md`、人物档案等

**不要把私密正文 push 到公开 fork**；`.gitignore` 已约定只跟踪 `_template`，自建书若需保密请用私有仓或本地-only（见 [CONTRIBUTING.md](CONTRIBUTING.md)）。

---

## 目录结构（引擎仓）

```text
novel-agent/
├── AGENTS.md              # 统一流水线入口（Agent 必读）
├── GEMINI.md              # 本书类项目的红线与目录约定
├── CONTRIBUTING.md        # 共享引擎、他人 PR 回灌规则
├── INDEX.md               # 极简导航
├── engine/
│   ├── novel_mcp_server.py # MCP：prepare / qc / commit / 进化工具
│   ├── qc_check.py         # 章节质检（book_config 驱动）
│   ├── ag_evolution.py       # 蒸馏 / 黄金章 / 痛点扫描 / 回传提醒
│   └── publish_export.py     # 导出纯净 .txt
├── skills/
│   ├── chapter-writer/       # 写章铁律与篇幅
│   ├── chapter-reviewer/     # 人味八项
│   ├── book-architect/       # 开书
│   ├── prewrite_plan_card.md # ⓪关系 + 八栏规划门禁
│   └── ag_evolution.yaml     # 进化与协作配置
├── tests/                    # 回归样本
├── books/
│   ├── _template/            # 开书模板
│   └── README.md
├── .cursor/mcp.json          # Cursor MCP
└── .cline/                   # Cline MCP
```

单书标准布局（在你自建的 `books/<书名>/` 下）：

```text
books/<书名>/
├── 00_核心设定/    # book_config、声线、日历、面板、伏笔…
├── 01_大纲与细纲/
├── 02_正文/        # 第XXX章 标题.md
└── 03_发布导出/
```

---

## 配置 MCP（Cursor / Cline）

**Cursor**：已带 [`.cursor/mcp.json`](.cursor/mcp.json)，打开本仓库根目录即可；服务名为 `novel`，入口 `engine/novel_mcp_server.py`。

**Cline**：使用 [`.cline/cline_mcp_settings.json`](.cline/cline_mcp_settings.json)，说明见 [`.cline/README.md`](.cline/README.md)。

环境变量建议：`PYTHONUTF8=1`（已在 MCP 配置中）。

常用 MCP 工具（名称以客户端显示为准）：

| 工具 | 作用 |
|------|------|
| `list_books` | 扫描 `books/` 书目 |
| `prepare_chapter` | 写前任务卡 + 词表 + 声线 |
| `qc_check_chapter` | 单章质检 |
| `commit_chapter_state` | 日历 / 面板 / INDEX 结算 |
| `ag_distill_human_edit` | 人改稿 → 台账提案 |
| `ag_contribute_nudge` | 每 N 章生成「主动回传」说明 |

无 MCP 时：Agent 按 [AGENTS.md](AGENTS.md) 用终端调用 `engine/*.py`（禁止在项目里堆临时脚本）。

---

## 写一章（最小流程）

1. 读 [AGENTS.md](AGENTS.md) + 该书 `voice_anchors.md` + `人物关系简图.md`
2. **`prepare_chapter`**（或自行对齐任务卡）
3. 在对话中输出完整 **⓪ 人物关系 + 八栏规划卡**（见 [skills/prewrite_plan_card.md](skills/prewrite_plan_card.md)），**再**写 `02_正文/`
4. 执笔 **≥3200 字**打底，主场景 ≤2、写透；写中用 `qc_check --footer-only` 自测，**&lt;3000 视为未完**
5. `python3 engine/qc_check.py --book <书目> --file "第0XX章 标题.md"`
6. `commit_chapter_state` 更新日历与资金（勿跳号）
7. 可选：`python3 engine/publish_export.py --book <书目>`

**字数口径**：成稿目标 ≥3200；质检合格 ≥2500（WARN）；硬伤 &lt;2200 FAIL。

---

## 常用命令

```bash
# 单章质检
PYTHONUTF8=1 python3 engine/qc_check.py --book "02_我的书名" --file "第001章 标题.md"

# 全书区间 / 回归
python3 engine/qc_check.py --book "02_我的书名" 001 020
python3 engine/qc_check.py --book "02_我的书名" --regress

# 导出发布稿（无稿尾）
python3 engine/publish_export.py --book "02_我的书名"

# 人改稿蒸馏（需 git 或 --before）
python3 engine/ag_evolution.py distill --book "02_我的书名" --file "第001章 标题.md" --from-git

# 写完每 5 章：回传提醒（不自动上传，见 CONTRIBUTING）
python3 engine/ag_evolution.py contribute-nudge --book "02_我的书名" --action packet
```

VS Code 任务见 [`.vscode/tasks.json`](.vscode/tasks.json)（质检 / 回归 / 导出 / 回传提醒）。

---

## 规划与质检哲学（简）

- **人味在写前规划锁死**（关系称呼、交锋轮次、禁止采访体/口号对白），QC **只兜底硬伤**，不靠多跑 QC「洗」出小说感。
- **文学正文，不是短剧分镜**：对话 + 细节 + 具体心理，见 `skills/chapter-writer/SKILL.md`。
- **模式性错误**可蒸馏进 `skills/` / `book_config`；一次性笔误只改正文。流程见 [CONTRIBUTING.md](CONTRIBUTING.md) 与 `engine/ag_evolution.py`。

---

## 文档索引

| 文档 | 用途 |
|------|------|
| [AGENTS.md](AGENTS.md) | 单章流水线、熔断、进化闭环 |
| [GEMINI.md](GEMINI.md) | 红线（绝密/年代/财务等） |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Fork 引擎、PR 回灌、回传提醒 |
| [skills/chapter-writer/SKILL.md](skills/chapter-writer/SKILL.md) | 写章铁律与篇幅 |
| [skills/chapter-reviewer/SKILL.md](skills/chapter-reviewer/SKILL.md) | 审稿八项 |

---

## 协作与许可

- 欢迎对 **`engine/`、`skills/`、`tests/`** 提 PR；勿提交未脱敏正文。
- 许可证：仓库根目录暂未指定 License；使用与二次分发请先与维护者 `@aegiscn` 确认。

如有问题，可在 GitHub **Issues** 留言（附环境：OS、Python 版本、是否 MCP）。