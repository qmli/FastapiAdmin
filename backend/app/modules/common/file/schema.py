from typing import Literal

from pydantic import BaseModel, Field


class ChunkUploadInitSchema(BaseModel):
    """创建分片上传任务。"""

    filename: str = Field(..., min_length=1, max_length=255, description="原始文件名")
    file_size: int = Field(..., gt=0, description="文件总字节数")
    upload_type: Literal["file", "avatar", "param", "resource"] = Field(default="file", description="上传类型")
    target_path: str | None = Field(default=None, description="目标目录，仅 resource 类型使用")


class ChunkUploadInitOutSchema(BaseModel):
    """分片任务。前端按返回的片大小切文件。"""

    upload_id: str = Field(description="上传任务 ID")
    chunk_size: int = Field(description="每片字节数")
    total_chunks: int = Field(description="总片数")


class ChunkUploadCompleteSchema(BaseModel):
    """全部分片传完后合并。"""

    upload_id: str = Field(..., min_length=32, max_length=32, description="上传任务 ID")
