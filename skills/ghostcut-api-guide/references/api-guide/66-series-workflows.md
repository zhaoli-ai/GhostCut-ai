# 译制出海工作流

> 本文整理 GhostCut 译制出海工作流接口，覆盖创建剧集、准备视频与字幕、创建工作流、查询运行状态和获取最终作品的完整链路。

## 适用边界

译制出海工作流适用于短剧、AI 剧等剧集的批量译制。如果只需翻译、配音、擦除或压制普通视频字幕，请使用[视频 AI 处理接口](./00-api-overview.md)。

工作流和原子能力的关系：

- 本文负责端到端编排，以及 `flowId`、`flowRunId`、`context` 和 `node_overrides`。
- [译制出海项目与视频素材](./60-series-project-and-video-materials.md)负责创建剧集、导入/上传视频和等待视频素材可用。
- [译制出海字幕素材管理](./61-series-subtitle-materials.md)负责上传、创建和查询字幕素材。
- [视频任务状态查询](./11-work-status-query.md)负责使用最终作品 ID 查询 `videoUrl` 等视频结果。
- 网关请求签名见[API 凭证与签名](./02-auth-and-sign.md)，回调验签和重试见[异步任务、轮询和回调机制](./15-async-and-callbacks.md)。

## 名词和模板

| 名词 | 含义 |
| --- | --- |
| `idSeries` | 剧集/项目 ID。由剧集创建或剧集列表接口返回。 |
| `ve_material_video_id` | 单集视频素材 ID，即 `idMaterialVideo`。每个 `episodes[]` 元素对应一集。 |
| `flowId` | 工作流模板 ID。字幕剧固定为 `44`，配音剧固定为 `47`。 |
| `flowRunId` | 一次工作流运行实例的 ID。创建工作流后保存，用于查询生产详情。 |
| `bizKey` | 工作流幂等键。同一任务重试时复用原值。 |
| `source_srt` | 单集已有源字幕资源引用。 |
| `target_srts` | 单集已有目标语言字幕资源引用，以语言代码为键。 |
| `video_input` | 单集已有作品引用。`ref_type` 通常为 `VE_WORK`，`ref_id` 是作品 ID。 |

两个模板的输出不同：

| 模板 | `flowId` | 输出 |
| --- | ---: | --- |
| 字幕剧 | `44` | 目标语言字幕成片，保留原语对白。 |
| 配音剧 | `47` | 目标语言配音成片，可配置是否压制目标语言字幕。 |

## 完整流程

```text
创建/查询剧集
  -> 上传或导入每集视频
  -> 等待视频素材 downloadStatus=1 且 processStatus=1
  -> 按需上传或创建源字幕/目标字幕
  -> 组装 context 和 node_overrides
  -> POST /gateway/ve/flow/templates/{flowId}/runs
  -> 保存 flowRunId 和 bizKey
  -> POST /gateway/ve/flow/production/detail
  -> overallStatus=SUCCEEDED
  -> 读取 video_translation 节点中成功的 VE_WORK 条目的 itemId
  -> 按需调用 /gateway/ve/work/status 读取 videoUrl
```

请先按[项目与视频素材](./60-series-project-and-video-materials.md)和[字幕素材管理](./61-series-subtitle-materials.md)准备素材。提交工作流前请确认：

1. 外层 `idSeries` 与 `context.series_id` 相同。
2. 每个 `episodes[].ve_material_video_id` 属于当前剧集，且视频素材已经可用。
3. `episode_no` 从 `1` 开始并按集数递增。
4. 所有模板节点都保留在 `node_overrides` 中；跳过节点使用 `enabled: false`，不要直接删除节点。
5. 开启的节点传入它所需的 `params`。
6. 新任务使用新的 `bizKey`；同一任务因超时或网络错误重试时复用原 `bizKey`。

## 签名和公共请求

工作流接口使用与其他 GhostCut 网关接口相同的 `AppKey`、`AppSign` 和业务成功码规则：HTTP 请求成功后仍必须检查响应体 `code == 1000`。签名正文必须与实际发送的 UTF-8 字节完全一致。

基础地址为 `https://api.zhaoli.com/v-w-c`，因此工作流创建接口的完整路径为：

```text
POST https://api.zhaoli.com/v-w-c/gateway/ve/flow/templates/{flowId}/runs
```

查询接口为：

```text
POST https://api.zhaoli.com/v-w-c/gateway/ve/flow/production/detail
```

可复用[通用任务结构](./52-series-edit-common-task-structure.md)中的签名函数。工作流创建请求有一层特殊结构：`context` 必须先序列化为 JSON 字符串，再放入外层请求体。

```python
import hashlib
import os
import json
import requests


APP_KEY = os.environ["GHOSTCUT_APP_KEY"]
APP_SECRET = os.environ["GHOSTCUT_APP_SECRET"]
BASE_URL = "https://api.zhaoli.com/v-w-c"


def post_gateway(path: str, payload: dict) -> dict:
    body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    body_md5 = hashlib.md5(body).hexdigest()
    app_sign = hashlib.md5((body_md5 + APP_SECRET).encode("utf-8")).hexdigest()
    response = requests.post(
        BASE_URL + path,
        data=body,
        headers={
            "Content-Type": "application/json",
            "AppKey": APP_KEY,
            "AppSign": app_sign,
        },
        timeout=30,
    )
    response.raise_for_status()
    result = response.json()
    if result.get("code") != 1000:
        raise RuntimeError(f"请求失败：code={result.get('code')} trace={result.get('trace')}")
    return result


def make_workflow_body(context: dict, biz_key: str) -> dict:
    return {
        "idSeries": context["series_id"],
        "bizKey": biz_key,
        "context": json.dumps(context, ensure_ascii=False, separators=(",", ":")),
    }
```

## 公共 `context` 结构

字幕剧和配音剧都使用以下顶层字段：

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `series_id` | number | 是 | 与外层 `idSeries` 一致。 |
| `source_lang` | string | 是 | 原视频语言代码，例如 `zh`。语言代码见[语言支持](./13-language-support.md)。 |
| `target_langs` | array | 是 | 目标语言代码列表，例如 `["en"]`。 |
| `episodes` | array | 是 | 每集视频和字幕/作品输入。 |
| `node_overrides` | array | 是 | 模板节点配置。每个模板支持的节点都必须保留。 |

每集的基本结构如下：

```json
{
  "episode_no": 1,
  "ve_material_video_id": 42044716,
  "project_configs": {}
}
```

### `episodes[]` 的字幕和作品输入

```json
{
  "episode_no": 1,
  "ve_material_video_id": 42044716,
  "project_configs": {},
  "source_srt": {
    "id": 61001,
    "lang": "zh"
  },
  "target_srts": {
    "en": {
      "id": 39447008,
      "lang": "en"
    }
  },
  "video_input": {
    "ref_type": "VE_WORK",
    "ref_id": 627449689
  }
}
```

- 使用已有源字幕时传 `source_srt`，其 `id` 是字幕素材 ID。没有源字幕时删除该字段，并在 `source_subtitle_prepare` 中选择 `ocr` 或 `asr`。
- 使用已有目标字幕时，以语言代码为键传 `target_srts`。当所有集都已有目标字幕时，关闭术语提取和字幕翻译节点。
- 使用已经擦除字幕的成片时传 `video_input`。`ref_id` 是已完成作品 ID，不是视频素材 ID或视频 URL；使用 `VE_WORK` 时作品必须属于当前租户、处理成功且关联当前视频素材。
- `source_srt`、`target_srts` 和 `video_input` 按每集独立配置，不能因为一集有资源就省略其他集的对应配置。

## 字幕剧：`flowId=44`

字幕剧会生成目标语言字幕成片，保留原语对白。

### 节点配置

| `node_key` | 是否必须开启 | 作用 |
| --- | --- | --- |
| `source_subtitle_prepare` | 是 | 使用上传字幕、OCR 或 ASR 准备原文字幕。 |
| `video_inpaint` | 否 | 擦除原视频中的字幕或水印。 |
| `translation_glossary_prepare` | 否 | 翻译前提取人名、称谓和专有名词。Agent 翻译时开启。 |
| `free_subtitle_translate` | 否 | 生成目标语言字幕；复用已有目标字幕时关闭。 |
| `video_translation` | 是 | 压制目标语言字幕成片。 |

源字幕准备方式：

```json
{
  "node_key": "source_subtitle_prepare",
  "enabled": true,
  "params": {
    "method": "uploaded"
  }
}
```

`method` 可选：

- `uploaded`：每集必须提供 `episodes[].source_srt`。
- `ocr`：从画面识别字幕，可在 `params.video_inpaint_masks` 中指定 OCR 区域；OCR 框的 `type` 固定为 `trans_only_ocr`。
- `asr`：从原视频音频识别台词。

字幕剧的压制节点固定使用 `wy_task_type: "NO_TTS"`。当 `wy_need_text=1` 时，按目标语言配置 `wy_voice_param_by_lang`：

```json
{
  "node_key": "video_translation",
  "enabled": true,
  "params": {
    "wy_task_type": "NO_TTS",
    "wy_need_text": 1,
    "remove_bg_audio": 2,
    "wy_voice_param_by_lang": {
      "en": {
        "font_param": {
          "subtitleLang": "en"
        }
      }
    }
  }
}
```

字幕样式字段见[字幕样式和字体配置](./26-subtitle-style-and-fonts.md)。

### 字幕剧最小创建示例

下面示例假设每集已经上传源字幕，且视频素材和字幕素材都属于 `series_id=338572`。替换示例 ID 和 `bizKey` 后再调用。

```python
import json


context = {
    "series_id": 338572,
    "source_lang": "zh",
    "target_langs": ["en"],
    "episodes": [
        {
            "episode_no": 1,
            "ve_material_video_id": 42044716,
            "project_configs": {},
            "source_srt": {"id": 61001, "lang": "zh"},
        },
        {
            "episode_no": 2,
            "ve_material_video_id": 42044717,
            "project_configs": {},
            "source_srt": {"id": 61002, "lang": "zh"},
        },
    ],
    "node_overrides": [
        {"node_key": "source_subtitle_prepare", "enabled": True, "params": {"method": "uploaded"}},
        {"node_key": "video_inpaint", "enabled": False},
        {"node_key": "translation_glossary_prepare", "enabled": True, "params": {"agent_target_lang_priority": ["en"]}},
        {"node_key": "free_subtitle_translate", "enabled": True, "params": {"task_type": "agent"}},
        {
            "node_key": "video_translation",
            "enabled": True,
            "params": {
                "wy_task_type": "NO_TTS",
                "wy_need_text": 1,
                "remove_bg_audio": 2,
                "wy_voice_param_by_lang": {"en": {"font_param": {"subtitleLang": "en"}}},
            },
        },
    ],
}

body = make_workflow_body(context, "subtitle-338572-en-v1")
result = post_gateway("/gateway/ve/flow/templates/44/runs", body)
flow_run_id = result["body"].get("flowRunId") or result["body"].get("id")
print({"flowRunId": flow_run_id, "reused": result["body"].get("reused", False)})
```

### 字幕剧场景选择

| 场景 | `source_subtitle_prepare` | 翻译节点 | 擦除节点 |
| --- | --- | --- | --- |
| 已有源字幕，系统翻译并压制 | `uploaded` + `source_srt` | `translation_glossary_prepare`、`free_subtitle_translate` 开启 | 按需开启 |
| 无字幕，OCR 后翻译 | `ocr`，可传 OCR 框 | 翻译节点开启 | 仅当要擦除原硬字幕时开启 |
| 无字幕，ASR 后翻译 | `asr` | 翻译节点开启 | 按需开启 |
| 已有目标字幕，直接压制 | `uploaded` + `source_srt` + `target_srts` | 术语和翻译节点关闭 | 按需开启 |

## 配音剧：`flowId=47`

配音剧会生成目标语言配音成片，并按 `wy_need_text` 决定是否把目标字幕压入画面。

### 节点配置

| `node_key` | 何时开启 | 作用 |
| --- | --- | --- |
| `source_subtitle_prepare` | 始终开启 | 使用上传字幕、OCR 或 ASR 准备源字幕。 |
| `character_recognition` | 经典角色配音时开启 | 根据源字幕和画面识别角色。真人可用 `ai_real`，动漫可用 `cartoon_face`。 |
| `video_inpaint` | 需要擦除原字幕/水印时开启 | 生成去文字视频。 |
| `translation_glossary_prepare` | Agent 翻译时开启 | 提取翻译术语。已有译文时关闭。 |
| `free_subtitle_translate` | 需要系统生成译文时开启 | 翻译源字幕。已有目标字幕时关闭。 |
| `voice_recommendation` | 经典角色配音时开启 | 自动为识别出的角色推荐音色；情感克隆时保留但设为 `false`。 |
| `video_translation` | 生成配音成片时开启 | 控制配音模式、字幕压制和背景音。 |

### 配音参数

```json
{
  "node_key": "character_recognition",
  "enabled": true,
  "params": {
    "face_detector_type": "ai_real"
  }
}
```

经典配音：

```json
{
  "node_key": "voice_recommendation",
  "enabled": true,
  "params": {"voice_type": 1}
}
```

```json
{
  "node_key": "video_translation",
  "enabled": true,
  "params": {
    "wy_task_type": "FULL",
    "wy_need_text": 1,
    "remove_bg_audio": 0,
    "wy_voice_param_by_lang": {
      "en": {"font_param": {"subtitleLang": "en"}}
    }
  }
}
```

情感克隆：

```json
{
  "node_key": "voice_recommendation",
  "enabled": false
}
```

```json
{
  "node_key": "video_translation",
  "enabled": true,
  "params": {
    "wy_task_type": "VOICE_CLONE_PRO",
    "audio_lang": "zh",
    "wy_need_text": 0,
    "remove_bg_audio": 0
  }
}
```

`wy_task_type` 使用大写值 `FULL` 或 `VOICE_CLONE_PRO`。`wy_need_text=1` 时还要为每个目标语言传 `wy_voice_param_by_lang.<语言>.font_param`；样式字段见[字幕样式和字体配置](./26-subtitle-style-and-fonts.md)。

### 配音剧最小创建示例

```python
context = {
    "series_id": 338572,
    "source_lang": "zh",
    "target_langs": ["en"],
    "episodes": [
        {
            "episode_no": 1,
            "ve_material_video_id": 42044716,
            "project_configs": {},
            "source_srt": {"id": 61001, "lang": "zh"},
        },
    ],
    "node_overrides": [
        {"node_key": "source_subtitle_prepare", "enabled": True, "params": {"method": "uploaded"}},
        {"node_key": "character_recognition", "enabled": True, "params": {"face_detector_type": "ai_real"}},
        {"node_key": "video_inpaint", "enabled": False},
        {"node_key": "translation_glossary_prepare", "enabled": True, "params": {"agent_target_lang_priority": ["en"]}},
        {"node_key": "free_subtitle_translate", "enabled": True, "params": {"task_type": "agent"}},
        {"node_key": "voice_recommendation", "enabled": True, "params": {"voice_type": 1}},
        {
            "node_key": "video_translation",
            "enabled": True,
            "params": {
                "wy_task_type": "FULL",
                "wy_need_text": 1,
                "remove_bg_audio": 0,
                "wy_voice_param_by_lang": {"en": {"font_param": {"subtitleLang": "en"}}},
            },
        },
    ],
}

body = make_workflow_body(context, "dubbing-338572-en-v1")
result = post_gateway("/gateway/ve/flow/templates/47/runs", body)
flow_run_id = result["body"].get("flowRunId") or result["body"].get("id")
print({"flowRunId": flow_run_id, "reused": result["body"].get("reused", False)})
```

## 查询工作流运行状态

创建响应中的 `code == 1000` 只表示工作流已受理，不代表视频已生成。保存 `flowRunId`；如果响应没有该字段，可兼容读取 `body.id`。

### 请求

```json
{
  "flowRunId": 539690,
  "recursive": true,
  "includeItems": true,
  "includeArtifacts": true
}
```

接口：

```text
POST /v-w-c/gateway/ve/flow/production/detail
```

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `flowRunId` | number | 创建工作流返回的运行实例 ID，必填。 |
| `recursive` | boolean | 建议传 `true`，返回子流程详情。 |
| `includeItems` | boolean | 建议传 `true`，返回节点产生的作品条目。 |
| `includeArtifacts` | boolean | 建议传 `true`，返回节点产物信息。 |

### 响应和状态

| 字段/状态 | 说明 |
| --- | --- |
| `body.overallStatus=SUCCEEDED` | 工作流完成。按下列条件筛选成片，避免下载擦除等步骤的中间作品。 |
| `body.overallStatus=FAILED` | 工作流失败，停止查询并检查失败节点及 `trace`。 |
| `body.overallStatus=CANCELED` | 工作流取消，确认是否需要用新的 `bizKey` 重新创建。 |
| 其他 `overallStatus` | 仍在处理，继续查询。 |
| `body.nodes[].nodeKey` | 字幕剧和配音剧的成片节点为 `video_translation`。 |
| `body.nodes[].items[].itemType` | 最终视频作品的类型为 `VE_WORK`。 |
| `body.nodes[].items[].itemId` | 作品或产物 ID。`itemType=VE_WORK` 且 `finalStatus=SUCCEEDED` 时可作为作品 ID。 |
| `body.nodes[].items[].finalStatus` | 节点产物状态。只有 `SUCCEEDED` 的条目可继续使用。 |
| `body.children[]` | `recursive=true` 时的子流程，需递归检查。 |

### 最小查询和结果提取

接着上面的创建示例运行，使用创建接口返回的 `flow_run_id`。单独运行时，请先定义 `post_gateway` 并将 `flow_run_id` 设为已保存的工作流运行 ID。

```python
import time


def collect_successful_works(run: dict, output: list[dict]) -> None:
    for node in run.get("nodes", []) or []:
        if node.get("nodeKey") != "video_translation":
            continue
        for item in node.get("items", []) or []:
            if (item.get("itemType") == "VE_WORK" and item.get("finalStatus") == "SUCCEEDED"
                    and item.get("itemId") is not None):
                output.append({
                    "episodeNo": node.get("episodeNo"),
                    "language": node.get("language"),
                    "nodeKey": node.get("nodeKey"),
                    "workId": item.get("itemId"),
                })
    for child in run.get("children", []) or []:
        collect_successful_works(child, output)


if not flow_run_id:
    raise ValueError("缺少工作流运行 ID，请检查创建响应")
deadline = time.monotonic() + 30 * 60

while time.monotonic() < deadline:
    result = post_gateway("/gateway/ve/flow/production/detail", {
        "flowRunId": flow_run_id,
        "recursive": True,
        "includeItems": True,
        "includeArtifacts": True,
    })
    detail = result.get("body", {})
    status = detail.get("overallStatus")
    if status == "SUCCEEDED":
        works = []
        collect_successful_works(detail, works)
        if not works:
            raise RuntimeError("工作流已结束，未找到成片，请检查成片节点及子流程的产物")
        print(works)
        break
    if status in {"FAILED", "CANCELED"}:
        raise RuntimeError(f"workflow stopped: {status}; trace={result.get('trace')}")
    time.sleep(300)
else:
    raise TimeoutError(f"workflow polling timed out; keep querying flowRunId={flow_run_id}")
```

提取到的 `workId` 是作品 ID。需要最终视频下载地址时，按[视频任务状态查询](./11-work-status-query.md)调用 `/v-w-c/gateway/ve/work/status`，把作品 ID 传入 `idWorks`，再读取返回项的 `videoUrl`。不要把 `flowRunId` 或 `task/list.body[].id` 传入 `idWorks`。

## 接入注意事项

- 工作流创建前先准备 `idSeries`、每集 `ve_material_video_id`，并等待视频素材状态可用。
- `flowId=44` 只负责字幕成片；`flowId=47` 才负责配音成片。
- `context` 必须是序列化后的 JSON 字符串；`idSeries` 必须和 `context.series_id` 一致。
- `node_overrides` 中的模板节点不能删除；跳过节点传 `enabled: false`。
- 已有源字幕用 `source_srt`；已有目标字幕用 `target_srts`；已有擦除作品用 `video_input`。
- 已有目标字幕时关闭术语提取和字幕翻译；使用系统翻译时不要填写目标字幕资源来替代翻译节点。
- 经典配音使用 `FULL` 并开启 `voice_recommendation`；情感克隆使用 `VOICE_CLONE_PRO`、`audio_lang`，并关闭音色推荐。
- 受理工作流后，用 `flowRunId` 查询详情。仅将 `video_translation` 节点中 `itemType=VE_WORK` 且 `finalStatus=SUCCEEDED` 的 `itemId` 作为成片作品 ID 传给 `idWorks`。

## 相关文档

- [译制出海剪辑 API 总览](./51-series-overview.md)
- [译制出海通用任务结构](./52-series-edit-common-task-structure.md)
- [译制出海项目与视频素材](./60-series-project-and-video-materials.md)
- [译制出海字幕素材管理](./61-series-subtitle-materials.md)
- [视频任务状态查询](./11-work-status-query.md)
- [异步任务、轮询和回调机制](./15-async-and-callbacks.md)
- [字幕样式和字体配置](./26-subtitle-style-and-fonts.md)
