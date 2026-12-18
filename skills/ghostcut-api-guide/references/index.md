# GhostCut API 接口目录

首次接入请从[5 分钟快速上手](./api-guide/01-quickstart.md)开始。选择具体功能时，可先查阅[API 总览](./api-guide/00-api-overview.md)。

## 入口文档

- [API 总览](./api-guide/00-api-overview.md)：按处理目标选择接口。
- [5 分钟快速上手](./api-guide/01-quickstart.md)：提交视频去文字任务并查询处理结果。
- [示例素材](./sample-assets.md)：演示视频和图片 URL。
- [示例文件和常用命令](../examples/README.md)：签名、提交任务和查询作品。
- [请求体示例：视频去文字](../examples/video-inpaint-advanced-lite-fullscreen.payload.json) · [作品查询](../examples/work-status.payload.json) · [图片翻译](../examples/image-translate.payload.json)

## 通用基础

- [API 凭证与签名](./api-guide/02-auth-and-sign.md)：API 凭证获取、签名规则和常见鉴权错误。
- [素材 URL 与格式要求](./api-guide/03-media-requirements.md)：素材 URL、视频格式、图片格式、本地上传和批量数量要求。
- [文件上传](./api-guide/10-file-upload.md)：上传本地文件，查看视频素材状态枚举。
- [视频任务状态查询](./api-guide/11-work-status-query.md)：按作品 ID 或译制出海任务 ID 查询作品和结果 URL。
- [点卡余额查询](./api-guide/12-point-balance-query.md)：查询当前 `AppKey` 对应商户的有效点卡余额。
- [不同功能支持的语言列表](./api-guide/13-language-support.md)
- [视频处理状态枚举](./api-guide/14-video-process-status.md)：处理状态和错误码。
- [异步任务、轮询和回调机制](./api-guide/15-async-and-callbacks.md)：异步任务、轮询、回调、验签、重试和幂等规则。

## 视频 AI 处理

- [视频去字幕](./api-guide/21-erase-video-subtitle.md)：视频去字幕、去文字、去 logo 或固定区域擦除。
- [字幕擦除与遮罩框](./api-guide/22-inpaint-masks-supplement.md)：擦除模型版本、遮罩框类型、时间字段和相对坐标规则。
- [为视频压制字幕](./api-guide/23-burn-subtitles.md)：将已有 SRT 字幕文件硬压制到视频画面中。
- [OCR 提取视频字幕](./api-guide/24-ocr-subtitle-extraction.md)：通过图像 OCR 识别视频画面中的硬字幕，并输出 SRT 文件。
- [ASR 提取视频字幕](./api-guide/25-asr-subtitle-extraction.md)：通过音频语音识别提取台词，并输出 SRT 文件。
- [字幕样式和字体](./api-guide/26-subtitle-style-and-fonts.md)
- [视频基础处理](./api-guide/27-video-basic-processing.md)：视频基础剪辑、截取、分辨率、智能优化、滤镜、镜像、缩放和画面移动。
- [背景音乐去除/分离](./api-guide/30-background-music-separation.md)：去除原视频背景音中的音乐旋律，保留人声和环境效果音。
- [视频语音翻译与重新配音](./api-guide/31-video-voice-translation.md)：翻译视频并生成 AI 新配音。
- [公共音色查询接口](./api-guide/32-public-voice-characters.md)：按语言筛选和试听音色。

## 图片 AI 处理

- [AI 图片处理](./api-guide/81-image-processing.md)：图片文字擦除、图片翻译、翻译结果二次微调和重新合成。

## 译制出海

- [译制出海剪辑 API 模块](./api-guide/51-series-overview.md)：选择网页编辑配合 API 上传下载，或全流程 API 自动化。
- [译制出海通用任务结构](./api-guide/52-series-edit-common-task-structure.md)：查阅通用字段及 Python 提交示例。
- [译制出海任务查询](./api-guide/53-series-edit-task-list.md)：译制出海任务列表。
- [译制出海字幕提取](./api-guide/54-series-subtitle-extract.md)
- [译制出海字幕擦除](./api-guide/55-series-subtitle-inpaint.md)：译制出海字幕擦除和遮罩框规则。
- [译制出海 AI 配音](./api-guide/56-series-dubbing.md)
- [译制出海字幕压制](./api-guide/57-series-subtitle-burn.md)
- [译制出海音频分离](./api-guide/58-series-audio-separate.md)
- [译制出海错误与检查清单](./api-guide/59-series-edit-errors-and-checklist.md)：译制出海检查项和错误排查。
- [译制出海项目与视频素材](./api-guide/60-series-project-and-video-materials.md)
- [译制出海字幕素材管理](./api-guide/61-series-subtitle-materials.md)
- [译制出海字幕翻译任务](./api-guide/62-series-subtitle-translation.md)：提交翻译、审核术语并获取译文字幕。
- [译制出海翻译术语库](./api-guide/63-series-translation-glossary.md)
- [译制出海多作品合并](./api-guide/64-series-video-merge.md)：译制出海多作品合并和多语言外挂字幕合并。
- [译制出海剧集角色管理](./api-guide/65-series-character-management.md)：译制出海剧集角色创建、查询、更新、批量更新和跨剧集复制。
- [译制出海工作流](./api-guide/66-series-workflows.md)：创建字幕剧或配音剧工作流，查询进度并获取最终作品。

## 参考附录

[语言代码](./api-guide/13-language-support.md) · [视频处理状态和错误码](./api-guide/14-video-process-status.md) · [视频素材状态](./api-guide/10-file-upload.md#视频素材状态枚举)

## 维护资料

[安装与更新](https://github.com/zhaoli-ai/GhostCut-ai/blob/main/skills.md) · [反馈问题](https://github.com/zhaoli-ai/GhostCut-ai/issues)
