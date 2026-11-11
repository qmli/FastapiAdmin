"""分片上传：按片落盘后再合并，不把整个文件读进内存。"""

from io import BytesIO

import pytest
from orientaisapi import UploadFile

from app.config.setting import settings
from app.core.exceptions import CustomException
from app.modules.common.file.service import FileService


def _use_tmp_dirs(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(settings, "UPLOAD_FILE_PATH", tmp_path / "upload")
    monkeypatch.setattr(settings, "CHUNK_UPLOAD_PATH", tmp_path / "chunks")
    monkeypatch.setattr(settings, "CHUNK_UPLOAD_PART_SIZE", 8)
    monkeypatch.setattr(settings, "CHUNK_UPLOAD_MAX_SIZE", 1024)
    monkeypatch.setattr(settings, "CHUNK_UPLOAD_TTL_HOURS", 24)


def _piece(data: bytes) -> UploadFile:
    return UploadFile(file=BytesIO(data), filename="part.bin")


@pytest.mark.asyncio
async def test_chunk_upload_merges_in_order(monkeypatch, tmp_path) -> None:
    _use_tmp_dirs(monkeypatch, tmp_path)
    content = b"abcdefghij0123456789"
    task = FileService.init_chunk_upload(
        user_id=7,
        filename="pack.zip",
        file_size=len(content),
        upload_type="file",
        target_path=None,
    )
    assert task["chunk_size"] == 8
    assert task["total_chunks"] == 3

    for index, start in enumerate(range(0, len(content), 8)):
        await FileService.save_chunk(
            user_id=7,
            upload_id=task["upload_id"],
            index=index,
            file=_piece(content[start : start + 8]),
        )
    # 同一片再传一次，已完成的分片直接跳过
    await FileService.save_chunk(
        user_id=7,
        upload_id=task["upload_id"],
        index=0,
        file=_piece(content[:8]),
    )

    result = await FileService.complete_chunk_upload(
        user_id=7,
        upload_id=task["upload_id"],
        base_url="http://test/",
    )
    assert result.origin_name == "pack.zip"
    assert result.file_path
    saved = (tmp_path / "upload").rglob(result.file_name or "")
    files = list(saved)
    assert len(files) == 1
    assert files[0].read_bytes() == content
    assert not (tmp_path / "chunks" / task["upload_id"]).exists()


@pytest.mark.asyncio
async def test_chunk_upload_rejects_other_user_and_bad_type(monkeypatch, tmp_path) -> None:
    _use_tmp_dirs(monkeypatch, tmp_path)
    task = FileService.init_chunk_upload(
        user_id=7,
        filename="pack.zip",
        file_size=8,
        upload_type="file",
        target_path=None,
    )
    with pytest.raises(CustomException, match="无权"):
        await FileService.save_chunk(
            user_id=8,
            upload_id=task["upload_id"],
            index=0,
            file=_piece(b"abcdefgh"),
        )
    with pytest.raises(CustomException, match="不允许上传此类型"):
        FileService.init_chunk_upload(
            user_id=7,
            filename="run.exe",
            file_size=8,
            upload_type="file",
            target_path=None,
        )
