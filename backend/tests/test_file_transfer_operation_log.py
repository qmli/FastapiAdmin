"""下载与上传必须写入操作日志，并带上文件名，不写入文件正文。"""

from collections.abc import AsyncIterator
from typing import Annotated

from Orientaisapi import APIRouter, BackgroundTasks, Orientaisapi, File, UploadFile
from Orientaisapi.testclient import TestClient

from app.common.response import StreamResponse
from app.core.router_class import OperationLogRoute


def _client(monkeypatch) -> tuple[TestClient, dict]:
    recorded: dict = {}

    async def fake_write(log_data: dict) -> None:
        recorded.clear()
        recorded.update(log_data)

    monkeypatch.setattr("app.core.router_class._write_operation_log_async", fake_write)

    app = Orientaisapi()
    router = APIRouter(route_class=OperationLogRoute)

    @router.get("/license/download/{id}", summary="下载许可证文件")
    async def download_license(id: int) -> StreamResponse:
        async def chunks() -> AsyncIterator[bytes]:
            yield b'{"license_key":"SECRET-KEY"}'

        return StreamResponse(
            data=chunks(),
            media_type="application/json",
            headers={"Content-Disposition": "attachment; filename*=UTF-8''acme"},
        )

    @router.get("/license/list", summary="分页查询许可证")
    async def list_license() -> dict:
        return {"items": []}

    @router.post("/file/upload", summary="上传文件")
    async def upload_file(file: Annotated[UploadFile, File()]) -> dict:
        await file.read()
        return {"ok": True}

    cleaned = {"done": False}

    @router.post("/file/download", summary="下载文件")
    async def download_file(background_tasks: BackgroundTasks) -> StreamResponse:
        def mark_cleaned() -> None:
            cleaned["done"] = True

        background_tasks.add_task(mark_cleaned)
        return StreamResponse(
            data=iter([b"file-bytes"]),
            media_type="application/octet-stream",
            headers={"Content-Disposition": 'attachment; filename="demo.bin"'},
        )

    app.include_router(router)
    client = TestClient(app)
    client.cleaned = cleaned  # type: ignore[attr-defined]
    return client, recorded


def test_get_download_is_logged_without_file_body(monkeypatch) -> None:
    client, recorded = _client(monkeypatch)
    response = client.get("/license/download/7")
    assert response.status_code == 200
    assert recorded["request_method"] == "GET"
    assert recorded["description"] == "下载许可证文件"
    assert "acme" in recorded["response_json"]
    assert "SECRET-KEY" not in recorded["response_json"]
    assert "7" in recorded["request_payload"]


def test_plain_get_is_not_logged(monkeypatch) -> None:
    client, recorded = _client(monkeypatch)
    response = client.get("/license/list")
    assert response.status_code == 200
    assert recorded == {}


def test_upload_log_keeps_filename_not_bytes(monkeypatch) -> None:
    client, recorded = _client(monkeypatch)
    response = client.post("/file/upload", files={"file": ("note.txt", b"hello-bytes", "text/plain")})
    assert response.status_code == 200
    assert "note.txt" in recorded["request_payload"]
    assert "hello-bytes" not in recorded["request_payload"]


def test_download_log_keeps_existing_background_task(monkeypatch) -> None:
    client, recorded = _client(monkeypatch)
    response = client.post("/file/download")
    assert response.status_code == 200
    assert client.cleaned["done"] is True  # type: ignore[attr-defined]
    assert "demo.bin" in recorded["response_json"]
    assert "file-bytes" not in recorded["response_json"]
