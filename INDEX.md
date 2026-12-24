# Novel-Agent 书架总览（引擎仓）

> 本仓库**仅引擎**。单书连载在本地 `books/<自建>/`，默认不提交。

| 说明 | 路径 |
|------|------|
| 流水线入口 | [AGENTS.md](AGENTS.md) |
| 协作回灌 | [CONTRIBUTING.md](CONTRIBUTING.md) |
| 开书模板 | [books/_template/](books/_template/) |

- 质检：`python3 engine/qc_check.py --book <书目目录名>`
- 回归：`python3 engine/qc_check.py --book <书目> --regress`
