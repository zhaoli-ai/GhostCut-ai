# 扣子：导入鬼手剪辑 HTTP 插件

1. 打开 https://www.coze.cn → 工作空间 → 插件 → 创建插件 → 导入 OpenAPI。
2. 上传本目录 `openapi.yaml`，服务地址填 `https://api.zhaoli.com`。
3. 鉴权选「自定义」，请求头增加：
   - `AppKey`：你的 AppKey
   - `AppSign`：每次请求用下面脚本现算，不要写死
4. 凭证在 https://cn.jollytoday.com/center/ 查看。

## 签名（扣子代码节点或本地）

```javascript
const crypto = require("crypto");

function ghostcutSign(bodyString, appSecret) {
  const bodyMd5 = crypto.createHash("md5").update(bodyString, "utf8").digest("hex");
  return crypto.createHash("md5").update(bodyMd5 + appSecret, "utf8").digest("hex");
}

// bodyString 必须与实际 POST 的 JSON 完全一致（建议 separators 紧凑、ensure_ascii 关闭）
```

Python 对照：

```python
import hashlib, json

def ghostcut_sign(payload: dict, app_secret: str) -> tuple[str, str]:
    body = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    sign = hashlib.md5((hashlib.md5(body.encode()).hexdigest() + app_secret).encode()).hexdigest()
    return body, sign
```

## 工具说明

导入后至少保留这 4 个操作给 Bot：

| 操作 | 用途 |
| --- | --- |
| `createVideoTask` | 去字幕 / 翻译配音等，走 `/work/free` |
| `queryVideoStatus` | 查 `processStatus` 和结果 URL |
| `queryPointBalance` | 查点卡余额 |
| `createImageTask` | 图片擦除或翻译 |

创建成功只表示任务已提交。`processStatus == 1` 才可下载 `videoUrl`。

## Bot 设定摘要

把 `zhipu-qingyan.md` 里的设定缩成一段，加一句：需要调 API 时先让用户提供 AppKey，AppSecret 只放在插件密钥里，不要出现在对话中。
