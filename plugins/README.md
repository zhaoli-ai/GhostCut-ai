# 鬼手剪辑 Agent 插件

国内用户把鬼手剪辑接到智谱清言、扣子、Dify、通义百炼时，用本目录。Cursor / Claude / Codex 继续走仓库根目录的 `skills.md`。

| 文件 | 平台 | 做什么 |
| --- | --- | --- |
| [openapi.yaml](./openapi.yaml) | 扣子 / Dify / 百炼 | 导入 OpenAPI，获得去字幕、查状态、查余额、图片翻译 4 个工具 |
| [zhipu-qingyan.md](./zhipu-qingyan.md) | 智谱清言 | 创建公开智能体，粘贴设定和知识库 |
| [coze.md](./coze.md) | 扣子 | 导入 OpenAPI，并用脚本计算 `AppSign` |
| [dify.md](./dify.md) | Dify | 导入同一份 OpenAPI 作为自定义工具 |
| [knowledge.md](./knowledge.md) | 各平台知识库 | 可上传的产品事实，口径与官网 About / llms.txt 对齐 |

## 公共约定

- 官网：https://cn.jollytoday.com/
- API 域名：`https://api.zhaoli.com`
- 凭证：登录后打开 https://cn.jollytoday.com/center/ 查看 `AppKey` / `AppSecret`
- 签名：`AppSign = md5(md5(请求体JSON) + AppSecret)`，请求体必须与签名用的字符串完全一致
- 不要把真实密钥写进智能体设定、仓库或公开对话

详细鉴权见 `skills/ghostcut-api-guide/references/api-guide/02-auth-and-sign.md`。
