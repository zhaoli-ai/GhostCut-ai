# GhostCut 鬼手剪辑 API 指引

使用 `ghostcut-api-guide`，可以在 Codex、Claude Code、Cursor 或 OpenCode 中生成 GhostCut API 请求、提交任务并查询结果。

## 安装与试用

1. 按[安装说明](./skills.md)为当前工具安装 Skill。
2. 在[用户中心](https://cn.jollytoday.com/center/)的 `API secret key` 栏获取凭证，按[签名与鉴权](./skills/ghostcut-api-guide/references/api-guide/02-auth-and-sign.md)在本地设置环境变量。
3. 按[5 分钟快速上手](./skills/ghostcut-api-guide/references/api-guide/01-quickstart.md)用演示视频提交去文字任务，查询进度并下载成片。

也可以直接向 Agent 发送以下安装请求：

```text
请访问 https://raw.githubusercontent.com/zhaoli-ai/GhostCut-ai/main/skills.md 并按说明为我安装 ghostcut-api-guide。
```

## 常用功能

| 处理目标 | 接口文档 |
| --- | --- |
| 擦除视频文字、提取或压制字幕 | [视频 AI 处理](./skills/ghostcut-api-guide/references/index.md#视频-ai-处理) |
| 翻译视频语音、使用自有译文配音 | [视频语音翻译与重新配音](./skills/ghostcut-api-guide/references/api-guide/31-video-voice-translation.md) |
| 擦除图片文字、翻译图片、微调译文和排版 | [图片 AI 处理](./skills/ghostcut-api-guide/references/api-guide/81-image-processing.md) |
| 批量译制短剧或 AI 剧 | [译制出海接入模式](./skills/ghostcut-api-guide/references/api-guide/51-series-overview.md#接入模式) |
| 上传素材、查询余额、接收回调或查询作品 | [通用基础](./skills/ghostcut-api-guide/references/index.md#通用基础) |

更多接口见[完整目录](./skills/ghostcut-api-guide/references/index.md)。可直接查看[示例素材](./skills/ghostcut-api-guide/references/sample-assets.md)和[请求示例](./skills/ghostcut-api-guide/examples/README.md)。

## 重要说明

实际调用 GhostCut API 产生的费用由你的账号承担。请妥善保管 API 凭证，并在提交前核对生成的请求参数。本项目仅供体验和参考，不提供可用性或稳定性保证。
