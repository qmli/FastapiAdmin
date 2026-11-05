"""许可证文件的入参与出参。

记录保存许可证字段。创建文件后，通用上传接口返回的路径和地址写回这些文件字段。
"""

import re

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.base_schema import BaseQueryParam, BaseSchema, UserByQueryParam, UserBySchema
from app.core.validator import DateTimeStr

LICENSE_TYPE_VALUES = ("trial", "standard", "enterprise")
_LICENSE_KEY_RE = re.compile(r"^[A-Za-z0-9-]{8,64}$")


def _normalize_license_type(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    if value not in LICENSE_TYPE_VALUES:
        raise ValueError("许可证类型只能是 trial、standard、enterprise")
    return value


def _normalize_license_key(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    if not value:
        return None
    if not _LICENSE_KEY_RE.fullmatch(value):
        raise ValueError("许可证密钥只能包含字母、数字和中划线，长度 8-64")
    return value.upper()


class LicenseCreateSchema(BaseModel):
    """新增许可证记录，字段会写入后续下载的许可证文件。"""

    name: str = Field(..., min_length=2, max_length=64, description="名称")
    license_key: str | None = Field(default=None, max_length=64, description="许可证密钥，留空自动生成")
    holder: str | None = Field(default=None, max_length=100, description="授权对象")
    license_type: str = Field(default="standard", description="类型(trial/standard/enterprise)")
    expire_time: DateTimeStr | None = Field(default=None, description="到期时间")
    status: int = Field(default=0, ge=0, le=1, description="状态(0:正常 1:停用)")
    description: str | None = Field(default=None, max_length=255, description="备注")
    file_path: str | None = Field(default=None, max_length=1000, description="上传后的文件路径")
    file_name: str | None = Field(default=None, max_length=255, description="上传后的文件名")
    origin_name: str | None = Field(default=None, max_length=255, description="原始文件名")
    file_url: str | None = Field(default=None, max_length=1000, description="文件访问地址")

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("名称不能为空")
        return value

    @field_validator("holder", "description", "file_path", "file_name", "origin_name", "file_url")
    @classmethod
    def strip_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value or None

    @field_validator("license_type")
    @classmethod
    def validate_license_type(cls, value: str) -> str:
        normalized = _normalize_license_type(value)
        if normalized is None:
            raise ValueError("许可证类型不能为空")
        return normalized

    @field_validator("license_key")
    @classmethod
    def validate_license_key(cls, value: str | None) -> str | None:
        return _normalize_license_key(value)

    @field_validator("expire_time", mode="before")
    @classmethod
    def empty_expire_time(cls, value: object) -> object:
        if value == "":
            return None
        return value


class LicenseUpdateSchema(BaseModel):
    """更新许可证"""

    name: str | None = Field(default=None, min_length=2, max_length=64, description="名称")
    license_key: str | None = Field(default=None, max_length=64, description="许可证密钥")
    holder: str | None = Field(default=None, max_length=100, description="授权对象")
    license_type: str | None = Field(default=None, description="类型(trial/standard/enterprise)")
    expire_time: DateTimeStr | None = Field(default=None, description="到期时间")
    status: int | None = Field(default=None, ge=0, le=1, description="状态(0:正常 1:停用)")
    description: str | None = Field(default=None, max_length=255, description="备注")
    file_path: str | None = Field(default=None, max_length=1000, description="上传后的文件路径")
    file_name: str | None = Field(default=None, max_length=255, description="上传后的文件名")
    origin_name: str | None = Field(default=None, max_length=255, description="原始文件名")
    file_url: str | None = Field(default=None, max_length=1000, description="文件访问地址")

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("名称不能为空")
        return value

    @field_validator("holder", "description", "file_path", "file_name", "origin_name", "file_url")
    @classmethod
    def strip_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value or None

    @field_validator("license_type")
    @classmethod
    def validate_license_type(cls, value: str | None) -> str | None:
        return _normalize_license_type(value)

    @field_validator("license_key")
    @classmethod
    def validate_license_key(cls, value: str | None) -> str | None:
        return _normalize_license_key(value)

    @field_validator("expire_time", mode="before")
    @classmethod
    def empty_expire_time(cls, value: object) -> object:
        if value == "":
            return None
        return value


class LicenseOutSchema(LicenseCreateSchema, BaseSchema, UserBySchema):
    """许可证记录响应。这是库中的元数据，不是文件本身。"""

    model_config = ConfigDict(from_attributes=True)

    license_key: str = Field(description="许可证密钥")


class LicenseQueryParam(BaseQueryParam, UserByQueryParam):
    """许可证查询参数"""

    name: str | None = Field(None, description="名称", json_schema_extra={"q": "like"})
    holder: str | None = Field(None, description="授权对象", json_schema_extra={"q": "like"})
    license_key: str | None = Field(None, description="许可证密钥", json_schema_extra={"q": "like"})
    license_type: str | None = Field(None, description="类型", json_schema_extra={"q": "eq"})
    status: int | None = Field(None, description="状态(0:正常 1:停用)", json_schema_extra={"q": "eq"})
