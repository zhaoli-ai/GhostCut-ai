# Dify / 通义百炼：导入鬼手剪辑工具

## Dify

1. 工作室 → 工具 → 自定义 → OpenAPI / Swagger 导入。
2. 粘贴或上传 `openapi.yaml`。
3. 鉴权类型选 API Key，Header 名 `AppKey`。`AppSign` 必须按请求体计算，建议在工作流里加一个代码节点，用 `coze.md` 中的签名函数后再 HTTP 请求。
4. 若平台不能动态算签名，改用本仓库 `skills/ghostcut-api-guide/scripts/ghostcut_api.py` 做本地网关，再让 Dify 只打网关。

## 通义百炼

百炼「应用 / 插件」同样可导入 OpenAPI。公开发现较弱，适合内部 Agent 或钉钉机器人。产品问答优先用 `knowledge.md` 做知识库，不必每问都打 API。

## 安全

- `AppSecret` 放平台密钥库，不进提示词。
- 演示可用文档里的公开视频 URL，不要上传客户成片到第三方工作区。
