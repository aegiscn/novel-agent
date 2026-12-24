---
name: book-architect
description: 用户要开新书、建书架、初始化书目目录时触发。
---

# book-architect — 一句话开新书

## 流程

1. 问清：**书名**、**题材**、**年代**（如 2006 / 修仙 / 近未来）。
2. MCP `init_new_book(title, era_year, book_slug?)` 或手动克隆 `books/_template/` → `books/NN_<书名>/`。
3. 填写 `00_核心设定/book_config.yaml`：
   - `era_year` + `book_meta.era`
   - `f07.anachronism`：按年代补跨时代禁词（可从题材反推）
   - **`character_archetypes_map`**：为主要角色从全局 `skills/character_archetypes.yaml` 匹配 `archetype`（如 `pragmatic_reborn` / `smiling_tiger`），并写本书专属 `book_quirks`（口癖、称谓、利益筹码）；无合适原型时先在 YAML 中扩展新 archetype 再绑定。
4. 生成/改写 `00_核心设定/voice_anchors.md`（四类角色口语标尺，与 archetype 不重复抄写，可引用原型名）。
5. 在 `01_大纲与细纲/全书总纲.md` 写 **三幕骨架**（卷目标 / 科技或力量水位 / 感情里程碑）。
6. 汇报目录树，引导用户进入 `chapter-writer` 写第 001 章。

## 年代禁词推导（示例）

- `era_year: 2006` → 默认禁：微信、扫码、网约车、智能手机、CUDA（配角台词）等；技术词仅用当年认知。
- 用户可追加书名剧透词（如「算力帝国」作旁白隐喻时也需列入 f07 若要求台词零出现）。

## 禁止

- 不得在根目录再造 `00_核心设定/`；一切书目内容只在 `books/<书>/` 下。
