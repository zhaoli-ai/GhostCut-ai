# GhostCut API 最小示例

这些文件用于让新用户快速跑通签名、创建任务和查询任务状态。

## 文件说明

| 文件 | 用途 |
| --- | --- |
| `.env.example` | `AppKey` 和 `AppSecret` 环境变量模板。 |
| `video-inpaint-advanced-lite-fullscreen.payload.json` | 创建视频去文字任务：高擦 Lite，1 个全屏大小的框选范围。 |
| `work-status.payload.json` | 查询普通视频处理任务状态的请求体模板。 |
| `image-translate.payload.json` | 创建图片中文翻英文并合成结果图的请求体模板，默认使用演示图片 URL。 |
| `video_voice_translation_clone.py` | 视频 + 源 SRT + 译文 SRT 的情感克隆配音示例，含签名、提交和状态轮询。 |

## 常用命令

请使用 Python 3.10 或更高版本，执行 `python -m pip install requests` 安装依赖。按[本地设置环境变量](../references/api-guide/02-auth-and-sign.md#本地设置环境变量)输入凭证。请保留 `.env.example` 的占位值。

`sign` 会在本地打印签名，请勿分享输出。`upload` 仅输出 URL、存储对象 key 及接口返回的素材 ID。查询结果可能包含业务链接，仅在受控终端使用 `--raw` 查看完整响应。

在 Skill 根目录按需选择下列命令。调用 `/work/free` 会实际创建任务，可能消耗点卡。查询和导出前请用自己的作品 ID 替换 `521461135`。

```bash
python scripts/ghostcut_api.py sign --payload examples/video-inpaint-advanced-lite-fullscreen.payload.json
python scripts/ghostcut_api.py post --path /v-w-c/gateway/ve/work/free --payload examples/video-inpaint-advanced-lite-fullscreen.payload.json
python scripts/ghostcut_api.py work-status 521461135
python scripts/ghostcut_api.py export-tts 521461135 --output ./tts_meta.xlsx
python scripts/ghostcut_api.py point-balance
```

`export-tts` 适用于含 `rawResult.tts_results[].tts_meta_result[]` 的配音作品，可将台词、时间轴、角色和音频 URL 写入 Excel。使用前请安装 `openpyxl`。去文字示例不会生成配音数据。

已有译制出海任务时，使用 `task/list` 返回的 `body[].id` 查询该任务下的作品：

```bash
python scripts/ghostcut_api.py work-status --project-ids 10001
```

`--project-ids` 对应请求体 `idProjects`；`--work-ids`（或原有位置参数）对应 `idWorks`。一次命令只选择一种 ID 输入方式。详细字段与结果读取见[视频任务状态查询](../references/api-guide/11-work-status-query.md)。

## 视频语音翻译 + 情感克隆

`video_voice_translation_clone.py` 使用 `wyTaskType=VOICE_CLONE_PRO`，
由系统自动复刻源视频说话人的声线和情感，不需要音色 ID：

```bash
python examples/video_voice_translation_clone.py \
  --video-url "https://example.com/input.mp4" \
  --source-srt-url "https://example.com/source.srt" \
  --translation-srt-url "https://example.com/translation.srt" \
  --source-lang zh --target-lang en
```

视频和两个 SRT 都必须是 GhostCut 服务端可直接访问的公网 URL；本地文件先按
`references/api-guide/10-file-upload.md` 上传。

说明：

- 视频示例默认使用演示视频 URL。真实业务接入时，替换为自己的公网视频 URL；本地视频需先上传。
- 普通视频提交成功后，从 `body.dataList[0].id` 读取首个作品 ID，用 `work-status` 查询。图片任务 ID 直接读取 `body`，通过[图片查询接口](../references/api-guide/81-image-processing.md)查询。
- 图片示例默认使用演示图片 URL。真实业务接入时，替换为自己的公网图片 URL；本地图片需先上传。
