# 维护：推送到 GitHub

本文件面向**仓库维护者**。普通使用者只需 `git clone` 本仓，在本地 `books/<你的书名>/` 写书即可，**不必**另建第二套目录。

## 推送更新

```bash
cd /path/to/novel-agent   # 你的 clone 根目录
git add -A && git status
git commit -m "描述本次引擎改动"
git push origin main
```

首次需 `gh auth login` 或配置 HTTPS/SSH 凭据。

## 勿提交

- `books/` 下自建书目正文与设定（`.gitignore` 仅放行 `_template`）
- 未脱敏样章、平台账号、私密台账

协作规则见 [CONTRIBUTING.md](CONTRIBUTING.md)。