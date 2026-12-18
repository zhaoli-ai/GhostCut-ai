#!/usr/bin/env python3
"""视频 + 双语 SRT + 情感克隆配音示例。"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from typing import Any

import requests


BASE_URL = "https://api.zhaoli.com"
WORK_FREE = "/v-w-c/gateway/ve/work/free"
WORK_STATUS = "/v-w-c/gateway/ve/work/status"


def dumps(value: Any) -> str:
    """签名和发送请求必须使用完全相同的 JSON 字符串。"""
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def app_sign(body: str, app_secret: str) -> str:
    """GhostCut 签名：md5(md5(body) + AppSecret)。"""
    body_md5 = hashlib.md5(body.encode("utf-8")).hexdigest()
    return hashlib.md5((body_md5 + app_secret).encode("utf-8")).hexdigest()


def redact_sensitive(value: Any, key: str | None = None) -> Any:
    """避免把凭证或临时授权信息写入错误输出。"""
    sensitive_keys = {
        "accessid",
        "appkey",
        "appsecret",
        "appsign",
        "authorization",
        "base64callbackbody",
        "callback",
        "password",
        "policy",
        "policybody",
        "secret",
        "signature",
        "token",
    }
    if key is not None:
        normalized = "".join(character for character in key.lower() if character.isalnum())
        if normalized in sensitive_keys or normalized.endswith("secret"):
            return "[REDACTED]"
    if isinstance(value, dict):
        return {item_key: redact_sensitive(item_value, item_key) for item_key, item_value in value.items()}
    if isinstance(value, list):
        return [redact_sensitive(item) for item in value]
    return value


def response_summary(value: dict[str, Any]) -> dict[str, Any]:
    return {
        "code": value.get("code"),
        "msg": value.get("msg"),
        "trace": value.get("trace"),
    }


def post(path: str, payload: dict[str, Any], app_key: str, app_secret: str) -> dict[str, Any]:
    body = dumps(payload)
    response = requests.post(
        f"{BASE_URL}{path}",
        headers={
            "Content-Type": "application/json",
            "AppKey": app_key,
            "AppSign": app_sign(body, app_secret),
        },
        data=body.encode("utf-8"),
        timeout=60,
        allow_redirects=False,
    )
    if 300 <= response.status_code < 400:
        raise RuntimeError("网关返回重定向，已停止请求")
    response.raise_for_status()
    result = response.json()
    if result.get("code") != 1000:
        raise RuntimeError(f"GhostCut API 返回错误：{redact_sensitive(response_summary(result))}")
    return result


def build_payload(args: argparse.Namespace) -> dict[str, Any]:
    for option, value in (
        ("--video-url", args.video_url),
        ("--source-srt-url", args.source_srt_url),
        ("--translation-srt-url", args.translation_srt_url),
    ):
        if not value.startswith(("http://", "https://")):
            raise ValueError(f"{option} 必须是公网 http(s) URL")
    if args.source_lang == args.target_lang:
        raise ValueError("--source-lang 和 --target-lang 不能相同")

    # 情感克隆模式会自动复刻源视频说话人的声线和情感，不需要 voice_id。
    voice_param = {
        "font_param": {
            "style": "tpl-31-1-T",
            "font_size": 32,
            "position": 0.727,
        }
    }
    if not args.burn_subtitles:
        voice_param.pop("font_param")

    # 同时传 source 和 translation 后，GhostCut 会跳过翻译，直接使用译文 SRT 配音。
    extra_options = {
        "subtitle_format": ".srt",
        "customer_input_srt": {
            "source": args.source_srt_url,
            "translation": args.translation_srt_url,
        },
    }
    return {
        "urls": [args.video_url],
        "needWanyin": 1,
        "sourceLang": args.source_lang,
        "lang": args.target_lang,
        "wyTaskType": "VOICE_CLONE_PRO",
        "wyNeedText": 1 if args.burn_subtitles else 0,
        "removeBgAudio": 0,  # 保留原视频背景音；去原声时改成 1。
        "wyVoiceParam": dumps(voice_param),
        "extraOptions": dumps(extra_options),
    }


def submit_and_wait(args: argparse.Namespace) -> None:
    app_key = os.getenv("GHOSTCUT_APP_KEY")
    app_secret = os.getenv("GHOSTCUT_APP_SECRET")
    if not app_key or not app_secret:
        raise RuntimeError("请先设置 GHOSTCUT_APP_KEY 和 GHOSTCUT_APP_SECRET")

    created = post(WORK_FREE, build_payload(args), app_key, app_secret)
    try:
        work_id = str(created["body"]["dataList"][0]["id"])
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError(f"创建任务响应格式异常：{response_summary(created)}") from exc
    print(f"任务已提交，Work ID：{work_id}")

    deadline = time.monotonic() + args.timeout
    while True:
        result = post(WORK_STATUS, {"idWorks": [work_id]}, app_key, app_secret)
        try:
            content = result["body"]["content"][0]
            status = int(content["processStatus"])
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise RuntimeError(f"状态响应格式异常：{response_summary(result)}") from exc

        if status == 1:
            print(f"处理成功，视频 URL：{content.get('videoUrl', '')}")
            return
        if status > 1:
            raise RuntimeError(f"任务失败：processStatus={status}，trace={result.get('trace')}")
        if time.monotonic() >= deadline:
            raise TimeoutError(f"等待任务超时：{work_id}")
        print(f"处理中（status={status}），{args.poll_interval} 秒后重试...")
        time.sleep(args.poll_interval)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video-url", required=True, help="源视频公网 URL")
    parser.add_argument("--source-srt-url", required=True, help="源语言 SRT 公网 URL")
    parser.add_argument("--translation-srt-url", required=True, help="译文 SRT 公网 URL")
    parser.add_argument("--source-lang", default="zh", help="源语言，例如 zh")
    parser.add_argument("--target-lang", default="en", help="目标语言，例如 en")
    parser.add_argument("--no-burn-subtitles", dest="burn_subtitles", action="store_false", help="只配音，不压制译文字幕")
    parser.add_argument("--poll-interval", type=int, default=300, help="轮询间隔秒数，默认 300")
    parser.add_argument("--timeout", type=int, default=24 * 60 * 60, help="总等待时间秒数，默认 86400")
    return parser.parse_args()


if __name__ == "__main__":
    try:
        submit_and_wait(parse_args())
    except (requests.RequestException, RuntimeError, TimeoutError, ValueError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        raise SystemExit(1) from exc
