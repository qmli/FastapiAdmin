import json
import re
import time
import urllib.parse
from collections.abc import Callable, Coroutine
from typing import Any, TypedDict

from orientaisapi import Request, Response
from orientaisapi.routing import APIRoute
from starlette.background import BackgroundTask, BackgroundTasks

from app.config.setting import settings
from app.core.database import async_db_session
from app.core.logger import logger
from app.utils.ip_local_util import get_client_ip

_SENSITIVE_KEYS: set[str] = {
    "password",
    "passwd",
    "old_password",
    "new_password",
    "confirm_password",
    "captcha_key",
    "token",
    "access_token",
    "refresh_token",
    "api_key",
    "apikey",
    "secret",
    "client_secret",
    "secret_key",
    "authorization",
}
_REDACTED = "******"


# 路径分段命中这些名字时，视为文件下载或上传，即使是 GET 也要记操作日志。
_TRANSFER_SEGMENTS = frozenset({"download", "upload", "export", "import", "download_dir"})
_TRANSFER_SUMMARY_WORDS = ("下载", "上传", "导出", "导入")
_FILENAME_STAR_RE = re.compile(r"filename\*\s*=\s*UTF-8''([^;]+)", re.IGNORECASE)
_FILENAME_RE = re.compile(r'filename\s*=\s*"?([^";]+)"?', re.IGNORECASE)


def _is_file_transfer(*, path: str, summary: str, request_content_type: str, content_disposition: str) -> bool:
    """判断这次请求是不是文件下载或上传。"""
    parts = [part for part in path.lower().split("/") if part]
    if any(part in _TRANSFER_SEGMENTS for part in parts):
        return True
    if any(word in summary for word in _TRANSFER_SUMMARY_WORDS):
        return True
    if request_content_type.lower().startswith("multipart/form-data"):
        return True
    disposition = content_disposition.lower()
    return "attachment" in disposition or "filename" in disposition


def _log_form_value(key: str, value: Any) -> Any:
    """表单字段写入日志。上传文件只记文件名，不记文件内容。"""
    if str(key).lower() in _SENSITIVE_KEYS:
        return _REDACTED
    if hasattr(value, "filename") or hasattr(value, "read"):
        info: dict[str, Any] = {"filename": getattr(value, "filename", None) or ""}
        content_type = getattr(value, "content_type", None)
        if content_type:
            info["content_type"] = content_type
        size = getattr(value, "size", None)
        if isinstance(size, int):
            info["size"] = size
        return info
    return value


def _attachment_filename(disposition: str) -> str | None:
    """从 Content-Disposition 取出下载文件名。"""
    starred = _FILENAME_STAR_RE.search(disposition)
    if starred:
        return urllib.parse.unquote(starred.group(1).strip().strip('"'))
    plain = _FILENAME_RE.search(disposition)
    if plain:
        return urllib.parse.unquote(plain.group(1).strip())
    return None


def _attachment_log_meta(response: Response) -> dict[str, Any] | None:
    """下载响应只记文件名和类型，不把文件正文写入日志。"""
    disposition = response.headers.get("content-disposition", "")
    if not disposition:
        return None
    lowered = disposition.lower()
    if "attachment" not in lowered and "filename" not in lowered:
        return None
    meta: dict[str, Any] = {}
    filename = _attachment_filename(disposition)
    if filename:
        meta["filename"] = filename
    content_type = response.headers.get("content-type")
    if content_type:
        meta["content_type"] = content_type.split(";", 1)[0].strip()
    length = response.headers.get("content-length")
    if length:
        meta["content_length"] = length
    return meta


def _attach_log_task(response: Response, log_data: "OperationLogRecord") -> None:
    """追加操作日志任务，保留响应上已有的后台任务（如下载后删除临时文件）。"""
    existing = response.background
    if isinstance(existing, BackgroundTasks):
        existing.add_task(_write_operation_log_async, log_data)
        return
    log_task = BackgroundTask(_write_operation_log_async, log_data)
    if existing is None:
        response.background = log_task
        return
    response.background = BackgroundTasks(tasks=[existing, log_task])


def _redact_sensitive(obj: Any) -> Any:
    """递归脱敏 dict/list 中的敏感字段（键名匹配不区分大小写）。"""
    if isinstance(obj, dict):
        return {k: (_REDACTED if str(k).lower() in _SENSITIVE_KEYS else _redact_sensitive(v)) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_redact_sensitive(item) for item in obj]
    return obj


class OperationLogRecord(TypedDict):
    """操作日志落库记录（字段与 OperationLogModel 对应，定义与消费同处）。"""

    username: str
    request_path: str
    request_method: str
    request_payload: str
    response_code: int
    response_json: str
    process_time: str
    description: str
    request_ip: str


async def _write_operation_log_async(log_data: OperationLogRecord) -> None:
    """落库操作日志（BackgroundTask 中执行；失败仅告警，不影响响应）。"""
    from app.modules.system.log.model import OperationLogModel  # 延迟导入：core 导入期不依赖业务层（守卫不变式 3）

    try:
        async with async_db_session() as session, session.begin():
            session.add(OperationLogModel(**log_data))
    except Exception:
        logger.exception("操作日志写入失败: path={}", log_data.get("request_path"))


class OperationLogRoute(APIRoute):
    """操作日志路由 — 写操作记日志；下载与上传不论方法都会记，并带上文件名。"""

    def get_route_handler(self) -> Callable[[Request], Coroutine[Any, Any, Response]]:
        original_route_handler = super().get_route_handler()

        async def custom_route_handler(request: Request) -> Response:
            start = time.perf_counter()
            response: Response = await original_route_handler(request)

            route: APIRoute | None = request.scope.get("route")
            summary = (route.summary or "") if route else ""
            content_type = request.headers.get("Content-Type", "")
            disposition = response.headers.get("content-disposition", "")
            file_transfer = _is_file_transfer(
                path=request.url.path,
                summary=summary,
                request_content_type=content_type,
                content_disposition=disposition,
            )
            # 普通查询不记；下载/上传即使是 GET 也要留下文件名。
            if request.method not in settings.OPERATION_RECORD_METHOD and not file_transfer:
                return response

            try:
                oper_param: dict[str, Any] = {}
                if content_type.startswith(("multipart/form-data", "application/x-www-form-urlencoded")):
                    try:
                        form_data = await request.form()
                        oper_param["form"] = {k: _log_form_value(k, v) for k, v in form_data.items()}
                    except Exception:
                        oper_param["form"] = {}
                else:
                    payload = await request.body()
                    if payload:
                        try:
                            oper_param["body"] = _redact_sensitive(json.loads(payload.decode()))
                        except (json.JSONDecodeError, UnicodeDecodeError):
                            oper_param["body"] = payload.decode("utf-8", errors="ignore")

                if request.path_params:
                    oper_param["path_params"] = dict(request.path_params)
                if file_transfer and request.query_params:
                    oper_param["query"] = _redact_sensitive(dict(request.query_params))

                log_payload = json.dumps(oper_param, ensure_ascii=False)
                if len(log_payload) > 2000:
                    log_payload = "请求参数过长"

                file_meta = _attachment_log_meta(response)
                if file_meta is not None:
                    # 附件只记文件信息。许可证文件正文含密钥，不能整份写入日志。
                    response_data = json.dumps({"file": file_meta}, ensure_ascii=False).encode()
                elif "application/json" in response.headers.get("Content-Type", ""):
                    # 响应体同样脱敏：登录/刷新响应含 access_token，明文入库等于 token 泄露
                    try:
                        body = getattr(response, "body", b"")
                        response_data = json.dumps(_redact_sensitive(json.loads(bytes(body).decode())), ensure_ascii=False).encode()
                    except (json.JSONDecodeError, UnicodeDecodeError, TypeError, AttributeError):
                        response_data = b"{}"
                else:
                    response_data = b"{}"

                log_data: OperationLogRecord = {
                    "username": str(getattr(getattr(request.state, "ctx", None), "user_username", None) or "unknown"),
                    "request_path": request.url.path,
                    "request_method": request.method,
                    "request_payload": log_payload,
                    "response_code": response.status_code,
                    "response_json": bytes(response_data).decode(),
                    "process_time": f"{(time.perf_counter() - start):.2f}s",
                    "description": summary,
                    "request_ip": get_client_ip(request),
                }
                _attach_log_task(response, log_data)
            except Exception:
                logger.warning("操作日志采集异常: {}", request.url.path, exc_info=True)
            return response

        return custom_route_handler
