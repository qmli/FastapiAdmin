from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.base_model import ModelMixin, UserMixin


class LicenseModel(ModelMixin, UserMixin):
    """许可证文件的元数据。

    一行对应一份许可证。创建文件时把内容交给通用上传接口落盘，这里只保存返回的路径和地址。
    """

    __tablename__: str = "license_license"
    __table_args__: dict[str, str] = {"comment": "许可证表"}

    name: Mapped[str] = mapped_column(String(64), nullable=False, index=True, comment="名称")
    license_key: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True, comment="许可证密钥")
    holder: Mapped[str | None] = mapped_column(String(100), nullable=True, comment="授权对象")
    license_type: Mapped[str] = mapped_column(String(32), nullable=False, default="standard", index=True, comment="类型(trial/standard/enterprise)")
    expire_time: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, comment="到期时间")
    status: Mapped[int] = mapped_column(Integer, default=0, nullable=False, index=True, comment="状态(0:正常 1:停用)")
    description: Mapped[str | None] = mapped_column(Text, nullable=True, comment="备注")
    file_path: Mapped[str | None] = mapped_column(String(1000), nullable=True, comment="上传后的文件路径")
    file_name: Mapped[str | None] = mapped_column(String(255), nullable=True, comment="上传后的文件名")
    origin_name: Mapped[str | None] = mapped_column(String(255), nullable=True, comment="原始文件名")
    file_url: Mapped[str | None] = mapped_column(String(1000), nullable=True, comment="文件访问地址")
