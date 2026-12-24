# 共享引擎 · 回灌 AG（协作约定）

别人只拿 **Novel-Agent 引擎**写自己的书，把你这边优化过的规则、质检、Skill **合并回主仓**，从而让全员的 AG 一起变强。

## 仓库两层

| 层级 | 路径 | 是否建议公开共享 | 回灌主仓 |
|------|------|------------------|----------|
| **引擎与公共大脑** | `engine/`、`skills/`、`tests/`、`AGENTS.md`、`GEMINI.md`、`.cursor/`、`.cline/` | ✅ 共享 | ✅ 欢迎 PR |
| **单书私有** | `books/<你的书名>/`（除 `_template`） | ❌ 默认不公开 | ⚠️ 只上升**模式**，不上传正文/IP |

开新书：克隆引擎仓 → `skills/book-architect` 或 MCP `init_new_book` → 在 `books/` 下新建目录，**不要**改引擎里的默认上书路径 unless 你维护自己的 fork。

## 别人怎么用（只共享引擎）

1. **Fork / clone** 本仓库（或只同步 `engine` + `skills` + `tests` + 入口文档）。
2. 本地 **Python 3** + MCP：`engine/novel_mcp_server.py`（见 `AGENTS.md`）。
3. 用自己的书目录 `books/02_我的书名/` 连载；设定、正文、台账留在本书下。
4. **勿**把他人书名、角色、剧情段落打进 PR（涉 IP）；要贡献规则请用下面「回灌格式」。

可选：私有书放**第二个 git 仓库**，用 submodule 挂在 `books/02_xxx/`（主仓只 Submodule 指针，或完全不 submodule、各人本地-only）。

## 什么值得回灌（模式 ↑ 引擎）

| 类型 | 典型落点 | 说明 |
|------|----------|------|
| 重复犯的**台词/旁白病** | `skills/chapter-writer/SKILL.md`、`skills/prewrite_plan_card.md` | 写前能解决的不靠 qc 漂洗 |
| 可机器扫的**句式/词表** | `books/_template/00_核心设定/book_config.yaml` 片段 + `engine/qc_check.py` | 改 qc 必须附 `--regress` 结果 |
| **角色 archetype** | `skills/character_archetypes.yaml` | 泛化称呼/压力反应，不写具体人名 |
| **负向样本** | `tests/samples/Fxx_*.txt` | 脱敏一句/一段即可，能命中对应 F 码 |
| **黄金正向章** | `tests/golden/` + `promotion_registry.json` | 须人审 + `promote --force`；可用合成/匿名片段章 |
| **痛点统计** | PR 描述里贴 `pain-scan` 摘要 | 不必整本书 |

**不上游**：单章剧情、独有公司/地名、未脱敏正文、一次性笔误、仅适用于一本书的设定。

## 推荐闭环（协作者 → 维护者）

```text
人改正文 → qc_check → ag_distill / distill（git diff）
    → 本书 AG进化台账.md（提案，仅本地）
    → 提炼成「模式说明 + 最小改法 + 建议落点」
    → 开 PR 改 engine/skills/tests（或 Issue 先讨论）
维护者合并 → 全员拉取 → qc_check --regress
```

### 协作者本地命令

```bash
# 改稿后（需在 git 仓内）
PYTHONUTF8=1 python3 engine/ag_evolution.py distill --book "<你的书目>" --file "第0XX章 标题.md" --from-git

# 周期性看全书 WARN 聚类（可选，贴进 PR 说明）
PYTHONUTF8=1 python3 engine/ag_evolution.py pain-scan --book "<你的书目>"
```

### PR 里请写清（回灌模板）

```markdown
## 模式（一句话）
## 人审前 vs 后（各 1～3 句示例，可虚构/脱敏）
## 落点文件（勾选一或多个）
- [ ] skills/chapter-writer
- [ ] skills/prewrite_plan_card
- [ ] engine/qc_check.py
- [ ] skills/character_archetypes.yaml
- [ ] tests/samples/
## regress
python3 engine/qc_check.py --book 01_重生2006算力帝国 --regress
（或说明仅改了与本书无关的通用样本）
```

## 维护者合并纪律

与 `AGENTS.md`「AG 进化闭环」一致：

1. **只合并模式**，不合并他人全书 `books/`（除非对方明确开源该书）。
2. 动 `qc_check.py` → 必须 **regress 全绿** 或说明跳过项。
3. 动 `skills/` → 与 `prewrite_gate`（`ag_evolution.yaml`）不冲突：人味仍优先规划，qc 兜底。
4. 本书 `01_重生2006算力帝国` 的 `AG进化台账.md` 可作**参考案例**；他人台账不必并入主仓。

## 版本与冲突

- 引擎/skills 以 **主仓 main** 为准；各写各书的同学定期 `git pull --rebase` 引擎目录。
- 若你只私有 `books/`，拉主仓更新一般**不会**动你的正文，只更新规则与 qc。

## 写完 N 章的「回传提醒」（不是自动上传）

- 默认每 **5** 章（`skills/ag_evolution.yaml` → `contribute_nudge.every_n_chapters`）在 **章结算** 后提示一次。
- 引擎会生成：`books/<书>/00_核心设定/AG回传提醒.md`（步骤 + 命令，**需本人提 PR**）。
- VS Code：`终端 → 运行任务 → AG 回传提醒` / `AG 回传已处理（mark）`。
- CLI：`python3 engine/ag_evolution.py contribute-nudge --book <书目> --action packet|mark|dismiss`  
- MCP：`ag_contribute_nudge`

## 相关文件

- 入口：[AGENTS.md](AGENTS.md)（单章流水线 + 进化表）
- 配置：[skills/ag_evolution.yaml](skills/ag_evolution.yaml)（`distill_layers` 建议落点）
- 示例台账：`books/01_重生2006算力帝国/00_核心设定/AG进化台账.md`（固化案例，非强制同步）