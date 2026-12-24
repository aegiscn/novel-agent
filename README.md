# Novel-Agent Engine

网文创作 Agent 引擎（`engine/` + `skills/` + `tests/`）。**不含任何连载书目正文**。

**仓库**：https://github.com/aegiscn/novel-agent

- 入口：[AGENTS.md](AGENTS.md)
- 协作回灌：[CONTRIBUTING.md](CONTRIBUTING.md)
- 开新书：MCP `init_new_book` 或 `skills/book-architect`，从 [`books/_template/`](books/_template/) 克隆

## 快速开始

```bash
python3 engine/novel_mcp_server.py   # MCP（Cursor / Cline 见 .cursor/mcp.json、.cline/）
python3 engine/qc_check.py --book <你的书目目录名> --regress
```

在本地 `books/` 下自建 `02_我的书名/`（勿提交私密正文到公有 fork，见 CONTRIBUTING）。