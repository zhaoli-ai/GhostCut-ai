# 安装和更新 GhostCut API 指引

安装 `ghostcut-api-guide` 后，可以直接描述视频、图片或剧集的处理需求，让 Agent 生成请求示例、提交任务或查询结果。已完成安装可从[快速上手](./skills/ghostcut-api-guide/references/api-guide/01-quickstart.md)开始。

## 命令行安装

需要 Node.js 18+。

```bash
npx skills add zhaoli-ai/GhostCut-ai --skill ghostcut-api-guide
```

如需安装到 Codex 的全局目录，运行：

```bash
npx skills add zhaoli-ai/GhostCut-ai --skill ghostcut-api-guide --agent codex --global
```

使用其他工具时，从下方选择一条对应的命令：

```bash
npx skills add zhaoli-ai/GhostCut-ai --skill ghostcut-api-guide --agent claude-code --global
npx skills add zhaoli-ai/GhostCut-ai --skill ghostcut-api-guide --agent cursor --global
npx skills add zhaoli-ai/GhostCut-ai --skill ghostcut-api-guide --agent opencode --global
```

查看仓库中的可安装 skill：

```bash
npx skills add zhaoli-ai/GhostCut-ai --list
```

## 更新已安装的 Skill

Skill 不会自动更新。重新安装即可获取 GitHub `main` 分支上的版本。

如果你是用 `npx skills` 安装的，可以重新执行对应 Agent 的安装命令：

```bash
npx skills add zhaoli-ai/GhostCut-ai --skill ghostcut-api-guide --agent codex --global
```

如果提示已安装，请先核实当前 Agent 的安装位置，备份本地修改，再按安装工具提示更新。

更新后请重启 Codex、Claude Code、Cursor 或 OpenCode，让 Agent 重新加载 skill。

## 手动安装

在支持 Agent Skills 的环境中，将下面目录复制到对应 Agent 的 skills 目录：

```text
skills/ghostcut-api-guide
```

Codex 常见安装位置：

```text
~/.codex/skills/ghostcut-api-guide
```

不同 Agent 的本地目录可能不同；使用 `npx skills add ... --agent <name>` 时，CLI 会自动放到对应位置。

## 让 Agent 来安装

把下面这段话发给你的 AI Agent：

```text
请帮我安装 GhostCut AI Skills：
1. 先检查本机是否安装 Node.js 18+；如果没有，请指导我安装 Node.js。
2. 运行或指导我运行：npx skills add zhaoli-ai/GhostCut-ai --skill ghostcut-api-guide
3. 如果需要选择安装目标，请优先选择我当前正在使用的 Agent；如果不确定，请询问我。
4. 如果我使用 Codex，请安装到 Codex 全局 skills 目录。
5. 安装后请报告实际安装路径。如果需要重启才能加载，请提醒我，并给出一个最小示例。
```

如果 Agent 已经能执行命令，并且你明确使用 Codex，也可以使用更直接的版本：

```text
请帮我安装 GhostCut AI Skills：
1. 检查 Node.js 18+。
2. 执行：npx skills add zhaoli-ai/GhostCut-ai --skill ghostcut-api-guide --agent codex --global
3. 安装完成后，读取 ghostcut-api-guide 的 SKILL.md，告诉我这个 skill 能做什么。
```

## 使用示例

安装后，可以这样对 Agent 说：

- 请用 `$ghostcut-api-guide` 生成视频字幕压制的请求体和 Python 示例。
- 请用 `$ghostcut-api-guide` 把本地视频上传到鬼手剪辑，并用高擦 Lite 擦除画面文字。
- 请用 `$ghostcut-api-guide` 查询译制出海任务进度，列出已完成作品的下载地址。

## API 凭证

在[用户中心](https://cn.jollytoday.com/center/)的 `API secret key` 栏查看 `AppKey` 和 `AppSecret`。按[API 凭证与签名](./skills/ghostcut-api-guide/references/api-guide/02-auth-and-sign.md)设置本地环境变量。不要将真实密钥写入仓库、文档或聊天记录。

## 第一次调用

按[5 分钟快速上手](./skills/ghostcut-api-guide/references/api-guide/01-quickstart.md)提交视频去文字任务，用 `work-status` 查询处理结果。没有素材时，可以使用[演示视频或图片](./skills/ghostcut-api-guide/references/sample-assets.md)。

- [素材 URL 与格式要求](./skills/ghostcut-api-guide/references/api-guide/03-media-requirements.md)
- [请求示例和常用命令](./skills/ghostcut-api-guide/examples/README.md)
- [按功能查找接口](./skills/ghostcut-api-guide/references/index.md)
- [反馈问题](https://github.com/zhaoli-ai/GhostCut-ai/issues)

## 重要说明

实际调用 GhostCut API 产生的费用由你的账号承担。提交任务前请核对素材、参数和输出要求。
