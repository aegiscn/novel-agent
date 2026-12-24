# Cline 配置（仅此目录）

- **MCP**：[`cline_mcp_settings.json`](cline_mcp_settings.json) → `engine/novel_mcp_server.py`（`PYTHONUTF8=1`）
- **流水线入口**：仓库根目录 [`AGENTS.md`](../AGENTS.md)
- **写章 Skill**：[`skills/chapter-writer/`](../skills/chapter-writer/SKILL.md)（勿再使用已删除的 `.cline/skills`）
- **质检 / 导出**：`python3 engine/qc_check.py`、`python3 engine/publish_export.py`