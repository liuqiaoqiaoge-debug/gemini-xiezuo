# gemini-collab-project

用于 **网页版 Gemini（GitHub 官方 MCP）** 与 **Antigravity（本地 Git）** 双端接力协作的独立代码仓库（与线上网站项目 `zjzy-home` 完全隔离）。

## 协作规范
1. **网页版 Gemini** 通过 GitHub 官方远程 MCP（`https://api.githubcopilot.com/mcp/`）读写本仓库。
2. **保护主分支习惯**：网页版 Gemini 做较大改动时建议新建分支或提 PR；切回 Antigravity 后执行 `git pull` 核对并继续本地开发测试。
3. **交接记录**：跨端切换时，将当前进度、待办和约定更新到 `HANDOFF.md`。
