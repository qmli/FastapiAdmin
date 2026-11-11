from pathlib import Path

from orientaisapi import UploadFile

from app.config.setting import settings
from app.core.base_schema import DownloadFileSchema, UploadResponseSchema
from app.core.exceptions import CustomException
from app.core.logger import logger
from app.utils.upload_util import UploadUtil


class FileService:
    """文件管理服务层
    """

    @classmethod
    async def upload_service(
        cls,
        base_url: str,
        file: UploadFile,
        upload_type: str = "file",
        target_path: str | None = None,
    ) -> UploadResponseSchema:
        """上传文件"""

        filename, filepath, file_url = await UploadUtil.upload_file(
            file=file,
            base_url=base_url,
            upload_type=upload_type,
            target_path=target_path,
        )

        return UploadResponseSchema(
            file_path=f"{filepath}",
            file_name=filename,
            origin_name=file.filename,
            file_url=f"{file_url}",
        )

    @classmethod
    def init_chunk_upload(
        cls,
        *,
        user_id: int,
        filename: str,
        file_size: int,
        upload_type: str,
        target_path: str | None,
    ) -> dict:
        """创建分片上传任务。"""
        return UploadUtil.init_chunk_upload(
            user_id=user_id,
            filename=filename,
            file_size=file_size,
            upload_type=upload_type,
            target_path=target_path,
        )

    @classmethod
    async def save_chunk(cls, *, user_id: int, upload_id: str, index: int, file: UploadFile) -> None:
        """保存一片。"""
        await UploadUtil.save_chunk(user_id=user_id, upload_id=upload_id, index=index, file=file)

    @classmethod
    async def complete_chunk_upload(cls, *, user_id: int, upload_id: str, base_url: str) -> UploadResponseSchema:
        """合并分片并返回与普通上传相同的文件信息。"""
        filename, filepath, file_url, origin_name = await UploadUtil.complete_chunk_upload(
            user_id=user_id,
            upload_id=upload_id,
            base_url=base_url,
        )
        return UploadResponseSchema(
            file_path=f"{filepath}",
            file_name=filename,
            origin_name=origin_name,
            file_url=f"{file_url}",
        )

    @classmethod
    async def download_service(cls, file_path: str) -> DownloadFileSchema:
        """下载文件"""
        if not file_path:
            raise CustomException(msg="请选择要下载的文件")

        dangerous_patterns = ["../", "..\\", "\0"]
        for pattern in dangerous_patterns:
            if pattern in file_path:
                logger.error(f"检测到路径穿越攻击: {file_path}")
                raise CustomException(msg="非法的文件路径")

        upload_root = settings.UPLOAD_FILE_PATH.resolve()
        # resolve() 会规范化路径并解析符号链接；is_relative_to 做目录包含判断，
        # 避免 startswith 字符串前缀被同前缀兄弟目录（如 uploads_private）绕过
        abs_path = Path(file_path).resolve()
        if not abs_path.is_relative_to(upload_root):
            logger.error(f"路径不在上传目录内: {file_path}")
            raise CustomException(msg="非法的文件路径")

        if not UploadUtil.check_file_exists(str(abs_path)):
            raise CustomException(msg="文件不存在")

        return DownloadFileSchema(
            file_path=str(abs_path),
            file_name=abs_path.name,
        )
