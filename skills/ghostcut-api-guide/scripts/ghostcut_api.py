#!/usr/bin/env python3
"""GhostCut API helper for signed JSON requests, uploads, status queries, and TTS exports."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import mimetypes
import os
import re
import sys
import uuid
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit


DEFAULT_BASE_URL = "https://api.zhaoli.com"
ALLOWED_BASE_HOST = "api.zhaoli.com"

SENSITIVE_OUTPUT_KEYS = {
    "accessid",
    "appkey",
    "appsecret",
    "appsign",
    "authcode",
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


def import_requests():
    try:
        import requests
    except ImportError as exc:  # pragma: no cover - depends on local environment
        raise SystemExit("Missing dependency: install requests before running this script.") from exc
    return requests


def import_openpyxl():
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font, PatternFill
    except ImportError as exc:  # pragma: no cover - depends on local environment
        raise SystemExit("Missing dependency: install openpyxl to export Excel files.") from exc
    return Workbook, Alignment, Font, PatternFill


def dumps_body(payload: dict[str, Any]) -> str:
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


def make_app_sign(body_str: str, app_secret: str) -> str:
    body_md5hex = hashlib.md5(body_str.encode("utf-8")).hexdigest()
    return hashlib.md5((body_md5hex + app_secret).encode("utf-8")).hexdigest()


def get_credentials(args: argparse.Namespace) -> tuple[str, str]:
    app_key = args.app_key or os.environ.get("GHOSTCUT_APP_KEY")
    app_secret = os.environ.get("GHOSTCUT_APP_SECRET")
    if not app_key or not app_secret:
        raise SystemExit(
            "Missing credentials. Set GHOSTCUT_APP_KEY and GHOSTCUT_APP_SECRET, "
            "or pass --app-key. AppSecret is read only from GHOSTCUT_APP_SECRET."
        )
    return app_key, app_secret


def get_app_secret(args: argparse.Namespace) -> str:
    app_secret = os.environ.get("GHOSTCUT_APP_SECRET")
    if not app_secret:
        raise SystemExit("Missing AppSecret. Set GHOSTCUT_APP_SECRET.")
    return app_secret


def load_payload(value: str | None) -> dict[str, Any]:
    if not value:
        return {}
    try:
        payload = json.loads(value)
    except json.JSONDecodeError:
        payload = json.loads(Path(value).expanduser().read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("Payload must be a JSON object.")
    return payload


def validate_base_url(base_url: str) -> str:
    try:
        parsed = urlsplit(base_url)
        has_invalid_port = parsed.port is not None and parsed.port != 443
    except ValueError as exc:
        raise ValueError(
            f"Base URL must be exactly {DEFAULT_BASE_URL}; refusing to send credentials elsewhere."
        ) from exc
    if (
        parsed.scheme != "https"
        or parsed.hostname != ALLOWED_BASE_HOST
        or parsed.username
        or parsed.password
        or has_invalid_port
        or parsed.path not in {"", "/"}
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError(
            f"Base URL must be exactly {DEFAULT_BASE_URL}; refusing to send credentials elsewhere."
        )
    return DEFAULT_BASE_URL


def validate_upload_host(upload_host: str) -> str:
    """Require the temporary OSS upload endpoint to use HTTPS without userinfo."""
    try:
        parsed = urlsplit(upload_host)
    except ValueError as exc:
        raise ValueError("OSS upload host is not a valid URL.") from exc
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("OSS upload host must be an HTTPS URL without embedded credentials.")
    return upload_host


def _is_sensitive_output_key(key: str) -> bool:
    normalized = re.sub(r"[^a-z0-9]", "", key.lower())
    return normalized in SENSITIVE_OUTPUT_KEYS or normalized.endswith("secret")


def redact_sensitive(value: Any, key: str | None = None) -> Any:
    """Remove credentials and temporary upload credentials before terminal output."""
    if key is not None and _is_sensitive_output_key(key):
        return "[REDACTED]"
    if isinstance(value, dict):
        return {item_key: redact_sensitive(item_value, item_key) for item_key, item_value in value.items()}
    if isinstance(value, list):
        return [redact_sensitive(item) for item in value]
    return value


def print_response(data: dict[str, Any], raw: bool = False) -> None:
    output = data if raw else redact_sensitive(data)
    print(json.dumps(output, ensure_ascii=False, indent=2))


def api_post(
    path: str,
    payload: dict[str, Any],
    app_key: str,
    app_secret: str,
    base_url: str = DEFAULT_BASE_URL,
    timeout: int = 30,
) -> dict[str, Any]:
    requests = import_requests()
    base_url = validate_base_url(base_url)
    if not path.startswith("/v-w-c/"):
        raise ValueError("Expected an API path starting with /v-w-c/.")
    body_str = dumps_body(payload)
    headers = {
        "Content-Type": "application/json",
        "AppKey": app_key,
        "AppSign": make_app_sign(body_str, app_secret),
    }
    response = requests.post(
        f"{base_url.rstrip('/')}{path}",
        headers=headers,
        data=body_str.encode("utf-8"),
        timeout=timeout,
        allow_redirects=False,
    )
    if 300 <= response.status_code < 400:
        raise RuntimeError("GhostCut API redirect refused.")
    response.raise_for_status()
    data = response.json()
    if data.get("code") != 1000:
        raise RuntimeError(f"GhostCut API failed: code={data.get('code')} trace={data.get('trace')}")
    return data


def file_base64_md5(local_file_path: Path) -> str:
    digest = hashlib.md5(local_file_path.read_bytes()).digest()
    return base64.b64encode(digest).decode("utf-8")


def infer_material_file_type(local_file_path: Path) -> str:
    suffix = local_file_path.suffix.lower()
    if suffix == ".srt":
        return "srt"
    if suffix in {".mp4", ".mov", ".m4v", ".avi", ".mkv", ".mpg", ".m3u8", ".webm"}:
        return "video"
    if suffix in {".png", ".jpg", ".jpeg", ".webp", ".gif"}:
        return "image"
    guessed, _ = mimetypes.guess_type(str(local_file_path))
    if guessed and guessed.startswith("video/"):
        return "video"
    if guessed and guessed.startswith("image/"):
        return "image"
    return "image"


def upload_with_policy(
    local_file_path: Path,
    policy_body: dict[str, Any],
    filename: str | None = None,
    timeout: int = 120,
) -> dict[str, str]:
    requests = import_requests()
    upload_name = filename if filename is not None else uuid.uuid4().hex + local_file_path.suffix.lower()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", upload_name):
        raise ValueError("Upload filename must start with an ASCII letter or digit and contain only letters, digits, '.', '_' or '-'.")
    key = f"{policy_body['dir']}{upload_name}"
    form_data = {
        "key": key,
        "OSSAccessKeyId": policy_body["accessid"],
        "policy": policy_body["policy"],
        "signature": policy_body["signature"],
        "callback": policy_body["base64CallbackBody"],
        "success_action_status": "200",
    }

    with local_file_path.open("rb") as file_obj:
        response = requests.post(
            validate_upload_host(policy_body["host"]),
            data=form_data,
            files={"file": (upload_name, file_obj)},
            timeout=timeout,
            allow_redirects=False,
        )
    if 300 <= response.status_code < 400:
        raise RuntimeError("OSS upload redirect refused.")
    response.raise_for_status()
    try:
        upload_status = response.json()
    except ValueError as exc:
        raise RuntimeError(
            f"OSS upload returned invalid JSON (HTTP {response.status_code})."
        ) from exc
    if not isinstance(upload_status, dict) or upload_status.get("Status") != "OK":
        raise RuntimeError(f"OSS upload failed (HTTP {response.status_code}).")

    server_md5 = response.headers.get("Content-MD5")
    if server_md5 and server_md5 != file_base64_md5(local_file_path):
        raise RuntimeError("OSS upload md5 mismatch")

    return {"url": f"{policy_body['urlPrefix']}{upload_name}", "key": key}


def command_sign(args: argparse.Namespace) -> None:
    app_secret = get_app_secret(args)
    payload = load_payload(args.payload)
    body_str = dumps_body(payload)
    print(make_app_sign(body_str, app_secret))


def command_post(args: argparse.Namespace) -> None:
    app_key, app_secret = get_credentials(args)
    data = api_post(
        path=args.path,
        payload=load_payload(args.payload),
        app_key=app_key,
        app_secret=app_secret,
        base_url=args.base_url,
        timeout=args.timeout,
    )
    # The editor authorization code is the entire response body, not a named field.
    if not args.raw and urlsplit(args.path).path.rstrip("/").endswith("/image/translate/auth/apply"):
        data = {**data, "body": "[REDACTED]"}
    print_response(data, raw=args.raw)


def command_upload(args: argparse.Namespace) -> None:
    app_key, app_secret = get_credentials(args)
    local_file_path = Path(args.file).expanduser().resolve()
    if not local_file_path.is_file():
        raise SystemExit(f"File not found: {local_file_path}")

    material_file_type = args.material_file_type or infer_material_file_type(local_file_path)
    payload: dict[str, Any] = {
        "nonce": uuid.uuid4().hex,
        "materialFileType": material_file_type,
    }
    if args.id_series is not None:
        payload["idSeries"] = args.id_series
    if args.id_material_video is not None:
        payload["idMaterialVideo"] = args.id_material_video
    if args.material_name:
        payload["materialName"] = args.material_name
    if args.file_name:
        payload["fileName"] = args.file_name
    if args.source_lang:
        payload["sourceLang"] = args.source_lang
    if args.expire_seconds is not None:
        payload["expireSeconds"] = args.expire_seconds

    policy = api_post(
        path="/v-w-c/gateway/ve/file/upload/policy/apply",
        payload=payload,
        app_key=app_key,
        app_secret=app_secret,
        base_url=args.base_url,
        timeout=args.timeout,
    )["body"]
    upload_result = upload_with_policy(
        local_file_path=local_file_path,
        policy_body=policy,
        filename=args.filename,
        timeout=args.upload_timeout,
    )
    material_ids = {
        key: policy[key]
        for key in ("idMaterialVideo", "idMaterialSrt")
        if policy.get(key) is not None
    }
    print_response({"upload": {**upload_result, **material_ids}})


def classify_status(process_status: Any) -> str:
    if process_status == 1:
        return "success"
    if isinstance(process_status, int) and process_status < 1:
        return "processing"
    return "failed"


def command_work_status(args: argparse.Namespace) -> None:
    if sum(bool(ids) for ids in (args.ids, args.work_ids, args.project_ids)) != 1:
        raise ValueError("Choose exactly one: positional work IDs, --work-ids, or --project-ids.")
    payload = {"idProjects": args.project_ids} if args.project_ids else {"idWorks": args.work_ids or args.ids}
    app_key, app_secret = get_credentials(args)
    data = api_post(
        path="/v-w-c/gateway/ve/work/status",
        payload=payload,
        app_key=app_key,
        app_secret=app_secret,
        base_url=args.base_url,
        timeout=args.timeout,
    )
    content = data.get("body", {}).get("content", [])
    summary = [
        {
            "id": item.get("id"),
            "state": classify_status(item.get("processStatus")),
            "processStatus": item.get("processStatus"),
            "videoUrl": item.get("videoUrl"),
            "srcSrtUrl": item.get("srcSrtUrl"),
            "tgtSrtUrl": item.get("tgtSrtUrl"),
            "errorDetail": item.get("errorDetail") or item.get("error_detail"),
        }
        for item in content
    ]
    output: dict[str, Any] = {"summary": summary}
    if args.raw:
        output["raw"] = data
    print_response(output, raw=args.raw)


TTS_META_HEADERS = [
    "开始时间",
    "结束时间",
    "角色",
    "台词内容",
    "时长",
    "show_mode",
    "原人声src_vocal_url",
    "TTS音频tgt_vocal_url",
]


def _parse_raw_result(content: dict[str, Any]) -> dict[str, Any]:
    raw_result = content.get("rawResult")
    if isinstance(raw_result, str):
        try:
            parsed = json.loads(raw_result)
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"作品 {content.get('id')} 的 rawResult 不是合法 JSON") from exc
    else:
        parsed = raw_result
    if not isinstance(parsed, dict):
        return {}
    return parsed


def extract_tts_meta(data: dict[str, Any]) -> list[dict[str, Any]]:
    """Extract one row per tts_meta_result item from a work/status response."""
    rows: list[dict[str, Any]] = []
    contents = data.get("body", {}).get("content", [])
    if not isinstance(contents, list):
        return rows

    for content in contents:
        if not isinstance(content, dict):
            continue
        raw_result = _parse_raw_result(content)
        tts_results = raw_result.get("tts_results") or raw_result.get("ttsResults") or []
        if not isinstance(tts_results, list):
            continue
        for tts_result in tts_results:
            if not isinstance(tts_result, dict):
                continue
            meta_items = (
                tts_result.get("tts_meta_result")
                or tts_result.get("ttsMetaResult")
                or []
            )
            if not isinstance(meta_items, list):
                continue
            for item in meta_items:
                if not isinstance(item, dict):
                    continue
                start = item.get("starting_time")
                duration = item.get("duration")
                end = item.get("ending_time") or item.get("end_time")
                if end is None and isinstance(start, (int, float)) and isinstance(duration, (int, float)):
                    end = start + duration
                rows.append(
                    {
                        "开始时间": start,
                        "结束时间": end,
                        "角色": item.get("character"),
                        "台词内容": item.get("text", item.get("src")),
                        "时长": duration,
                        "show_mode": item.get("show_mode"),
                        "原人声src_vocal_url": item.get("src_vocal_url"),
                        "TTS音频tgt_vocal_url": item.get("tgt_vocal_url"),
                    }
                )
    return rows


def export_tts_workbook(rows: list[dict[str, Any]], output_path: Path) -> None:
    Workbook, Alignment, Font, PatternFill = import_openpyxl()
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "TTS明细"
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = f"A1:H{max(1, len(rows) + 1)}"

    header_fill = PatternFill(fill_type="solid", fgColor="1F4E78")
    header_font = Font(color="FFFFFF", bold=True)
    for column, header in enumerate(TTS_META_HEADERS, start=1):
        cell = sheet.cell(row=1, column=column, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for row_number, row in enumerate(rows, start=2):
        for column, header in enumerate(TTS_META_HEADERS, start=1):
            cell = sheet.cell(row=row_number, column=column, value=row.get(header))
            if header in {"开始时间", "结束时间", "时长"}:
                cell.number_format = "0.000"
                cell.alignment = Alignment(horizontal="right")
            elif header.endswith("url"):
                cell.alignment = Alignment(horizontal="left")
                if isinstance(cell.value, str) and cell.value.startswith(("http://", "https://")):
                    cell.hyperlink = cell.value
                    cell.style = "Hyperlink"
            else:
                cell.alignment = Alignment(vertical="top", wrap_text=header == "台词内容")

    widths = [14, 14, 18, 34, 12, 12, 68, 68]
    for index, width in enumerate(widths, start=1):
        sheet.column_dimensions[chr(64 + index)].width = width
    sheet.row_dimensions[1].height = 24
    output_path.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(output_path)


def command_export_tts(args: argparse.Namespace) -> None:
    app_key, app_secret = get_credentials(args)
    data = api_post(
        path="/v-w-c/gateway/ve/work/status",
        payload={"idWorks": [args.work_id]},
        app_key=app_key,
        app_secret=app_secret,
        base_url=args.base_url,
        timeout=args.timeout,
    )
    rows = extract_tts_meta(data)
    if not rows:
        raise RuntimeError(f"作品 {args.work_id} 未找到 tts_meta_result 数据")
    output_path = Path(args.output or f"tts_meta_{args.work_id}.xlsx").expanduser().resolve()
    export_tts_workbook(rows, output_path)
    print(json.dumps({"workId": args.work_id, "rowCount": len(rows), "output": str(output_path)}, ensure_ascii=False, indent=2))


def command_point_balance(args: argparse.Namespace) -> None:
    app_key, app_secret = get_credentials(args)
    data = api_post(
        path="/v-w-c/gateway/ve/point/query",
        payload={"notZero": True, "isValid": True},
        app_key=app_key,
        app_secret=app_secret,
        base_url=args.base_url,
        timeout=args.timeout,
    )
    assets = data.get("body", {}).get("pointAssets", [])
    total_balance = sum(float(asset.get("pointBalance") or 0) for asset in assets)
    output: dict[str, Any] = {
        "summary": {
            "totalPointBalance": total_balance,
            "assetCount": len(assets),
        },
    }
    if args.raw:
        output["raw"] = data
    print_response(output, raw=args.raw)


def command_task_list(args: argparse.Namespace) -> None:
    app_key, app_secret = get_credentials(args)
    payload = load_payload(args.payload)
    if args.id_series is not None:
        payload["idSeries"] = args.id_series
    if args.ids:
        payload["ids"] = args.ids
    if args.task_type:
        payload["taskType"] = args.task_type
    if args.task_type_in:
        payload["taskTypeIn"] = args.task_type_in
    payload.setdefault("deleted", 0)
    payload.setdefault("pageNumber", 1)
    payload.setdefault("pageSize", 20)

    data = api_post(
        path="/v-w-c/gateway/ve/series/edit/task/list",
        payload=payload,
        app_key=app_key,
        app_secret=app_secret,
        base_url=args.base_url,
        timeout=args.timeout,
    )
    print_response(data, raw=args.raw)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="GhostCut API helper")
    parser.add_argument("--app-key", help="GhostCut AppKey. Defaults to GHOSTCUT_APP_KEY.")
    parser.add_argument(
        "--base-url",
        default=DEFAULT_BASE_URL,
        help=f"GhostCut API base URL. Must be exactly {DEFAULT_BASE_URL}.",
    )
    parser.add_argument("--timeout", type=int, default=30)
    subparsers = parser.add_subparsers(dest="command", required=True)

    sign = subparsers.add_parser("sign", help="Print AppSign for a JSON payload.")
    sign.add_argument("--payload", required=True, help="JSON string or path to a JSON file.")
    sign.set_defaults(func=command_sign)

    post = subparsers.add_parser("post", help="POST a signed GhostCut JSON request.")
    post.add_argument("--path", required=True, help="API path, for example /v-w-c/gateway/ve/work/status.")
    post.add_argument("--payload", required=True, help="JSON string or path to a JSON file.")
    post.add_argument("--raw", action="store_true", help="Print the unredacted response; avoid logs and shared terminals.")
    post.set_defaults(func=command_post)

    upload = subparsers.add_parser("upload", help="Upload a local file and print URL/key.")
    upload.add_argument("--file", required=True, help="Local file path.")
    upload.add_argument("--filename", help="ASCII object filename (letters, digits, '.', '_' or '-'). Defaults to UUID plus file extension.")
    upload.add_argument("--material-file-type", help="image, video, srt, video_series, srt_series, etc.")
    upload.add_argument("--id-series", type=int)
    upload.add_argument("--id-material-video", type=int)
    upload.add_argument("--material-name")
    upload.add_argument("--file-name")
    upload.add_argument("--source-lang")
    upload.add_argument("--expire-seconds", type=int)
    upload.add_argument("--upload-timeout", type=int, default=120)
    upload.set_defaults(func=command_upload)

    work_status = subparsers.add_parser("work-status", help="Query /v-w-c/gateway/ve/work/status.")
    work_status.add_argument("ids", nargs="*", help="Work IDs sent as idWorks (legacy positional form).")
    status_ids = work_status.add_mutually_exclusive_group()
    status_ids.add_argument("--work-ids", nargs="+", help="Work IDs sent as idWorks.")
    status_ids.add_argument("--project-ids", nargs="+", help="Task IDs from task/list body[].id, sent as idProjects.")
    work_status.add_argument("--raw", action="store_true", help="Include the unredacted API response; avoid logs and shared terminals.")
    work_status.set_defaults(func=command_work_status)

    export_tts = subparsers.add_parser(
        "export-tts",
        help="Query a work and export tts_meta_result fields to an .xlsx file.",
    )
    export_tts.add_argument("work_id", help="GhostCut work ID.")
    export_tts.add_argument("--output", help="Output .xlsx path. Defaults to tts_meta_<work_id>.xlsx.")
    export_tts.set_defaults(func=command_export_tts)

    point_balance = subparsers.add_parser("point-balance", help="Query current AppKey point card balance.")
    point_balance.add_argument("--raw", action="store_true", help="Include the unredacted API response; avoid logs and shared terminals.")
    point_balance.set_defaults(func=command_point_balance)

    task_list = subparsers.add_parser("task-list", help="Query Series Editing task/list.")
    task_list.add_argument("--payload", help="Optional JSON string or path to a JSON file.")
    task_list.add_argument("--id-series", type=int)
    task_list.add_argument("--ids", type=int, nargs="+")
    task_list.add_argument("--task-type")
    task_list.add_argument("--task-type-in", nargs="+")
    task_list.add_argument("--raw", action="store_true", help="Print the unredacted response; avoid logs and shared terminals.")
    task_list.set_defaults(func=command_task_list)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    try:
        args.func(args)
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
