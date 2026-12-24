# tests/ 回归测试集

> 用途：`PYTHONUTF8=1 python3 engine/qc_check.py --book 01_重生2006算力帝国 --regress` 跑全量回归。
> 每改一条 qc_check 规则后，必须跑一次：负向样本全拦 + 正向不误伤 + 全卷不误伤。

## samples/（负向违规样本库）
- 每个文件对应一条红线（F01~F25，除 F06/F22 外），应被 qc_check 拦截并命中对应 F 项。
- F06（已被 F22 替代）、F22（三章开头滑窗）、F29（跨章日期单调性）、F30（四幕分布报告型WARN）需多章联动或为报告型门禁，单样本无法覆盖，regress 中跳过，由全卷正文覆盖。
- F26/F27/F28：单章可拦（生活名词刷词/切入机房缺掩护/旁白破折号），已建负向样本。
- 注意：短样本（<500字）会同时命中 F19（结尾弱），regress 判定用 `any(expected in fails)`，显示的是 fails[0]，属正常现象。

## golden/（正向基准章）
- 人审认可的高质量章节，应 PASS 不被误伤。
- **自动晋升**：`python engine/ag_evolution.py promote --book <书目> --file <章文件> --force`（或 MCP `ag_promote_golden` / 结算 `promote_golden:true`）。
- 晋升记录：`tests/golden/promotion_registry.json`；提案与痛点报告：`books/<书>/00_核心设定/AG进化台账.md`。
