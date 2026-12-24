# 发布到 GitHub（仅本引擎仓）

本地目录：`/media/zhiyong/DA/novel-agent`（与 `xiaoshuo` 连载项目**分离**，未包含 `books/01_*` 正文）。

## 一次性：登录 GitHub CLI

```bash
gh auth login -h github.com
```

## 创建远程并推送

```bash
cd /media/zhiyong/DA/novel-agent
gh repo create novel-agent --public --source=. --remote=origin --push
```

仓库名可改，例如 `novel-agent-engine`。若要私有：把 `--public` 换成 `--private`。

## 之后从 `xiaoshuo` 同步引擎改动

在 `xiaoshuo` 里改完 `engine/`、`skills/` 等后，再跑一次父目录的同步脚本（见 `xiaoshuo/ENGINE_EXPORT.md`）或手动 rsync 后 `git commit && git push`。