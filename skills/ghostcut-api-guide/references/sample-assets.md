# 示例素材

以下公开素材仅供体验 GhostCut API。验证业务效果或正式提交任务时，请替换为自己的素材 URL。

## 视频 URL

```text
https://gc100.cdn.izhaoli.cn/demo/1691660164246.mp4
```

用途：

- 体验文件无需上传时的普通单视频接口流程。
- 测试签名、创建任务和 `/work/status` 查询链路。
- 演示 `videoUrl` / `urls` 这类字段如何填写。

限制：

- 它不适合验证 ASR、配音、角色识别、字幕翻译等依赖语音或字幕质量的能力。
- 需要验证人声、字幕或剧集处理效果时，请使用符合要求的实际素材。

## 图片 URL

```text
https://gc100.cdn.izhaoli.cn/ve_material_image/A-00b4943646344cfc/e2d6dd82903f4059bd94c9b660f5f7b6/1782789120948.webp
```

用途：

- 体验图片文字擦除、图片翻译和图片合成接口流程。
- 测试图片任务创建、`/image/translate/query` 查询和结果读取链路。
- 演示 `downloadInfo` 中图片 URL 的填写方式。

限制：

- 验证商品图、海报或多语言排版时，请换成实际业务图片。

## 使用前检查

请先确认演示 URL 可访问。若链接失效，可替换为其他可直接访问的视频或图片 URL，也可[上传本地文件](./api-guide/10-file-upload.md)。
