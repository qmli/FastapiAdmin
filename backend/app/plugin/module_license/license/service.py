"""许可证文件服务。

库里保存许可证记录，以及上传后的文件路径。下载时按路径取出已上传的许可证文件。
"""

import re
import secrets
from collections.abc import Sequence
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema, BatchSetAvailable, PageResultSchema
from app.core.exceptions import CustomException
from app.modules.common.file.service import FileService
from app.utils.common_util import search_to_dict

from .crud import LicenseCRUD
from .model import LicenseModel
from .schema import LicenseCreateSchema, LicenseOutSchema, LicenseQueryParam, LicenseUpdateSchema

# 下载时用作文件名，去掉路径和系统不允许的字符。
_FILENAME_UNSAFE = re.compile(r'[\\/:*?"<>|\r\n]+')


def generate_license_key() -> str:
    """生成写入许可证文件的密钥，例如 ``A1B2-C3D4-...``。"""
    raw = secrets.token_hex(16).upper()
    return "-".join(raw[i : i + 4] for i in range(0, 32, 4))


def _download_filename(origin_name: str | None, file_name: str | None, stored_name: str) -> str:
    """优先用上传时的原始文件名，避免把存储用的随机名交给用户。"""
    raw = (origin_name or file_name or stored_name).strip()
    cleaned = _FILENAME_UNSAFE.sub("_", Path(raw).name).strip("._ ")
    return cleaned or stored_name


class LicenseService:
    """许可证记录维护，以及已上传许可证文件的下载。"""

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        self.auth = auth
        self.db = db

    async def detail(self, id: int) -> LicenseOutSchema:
        """获取许可证详情

        参数:
        - id (int): 许可证 ID

        返回:
        - LicenseOutSchema: 许可证响应模型
        """
        obj = await LicenseCRUD(self.auth, self.db).get(id=id)
        if not obj:
            raise CustomException(msg="该许可证不存在")
        return LicenseOutSchema.model_validate(obj)

    async def get_list(
        self,
        search: LicenseQueryParam | None = None,
        order_by: list[dict[str, str]] | None = None,
    ) -> list[LicenseOutSchema]:
        """获取许可证列表（不分页）

        参数:
        - search (LicenseQueryParam | None): 查询参数
        - order_by (list[dict[str, str]] | None): 排序规则

        返回:
        - list[LicenseOutSchema]: 许可证列表
        """
        obj_list: Sequence[LicenseModel] = await LicenseCRUD(self.auth, self.db).get_list(
            search=search_to_dict(search),
            order_by=order_by,
        )
        return [LicenseOutSchema.model_validate(obj) for obj in obj_list]

    async def page(
        self,
        page_no: int,
        page_size: int,
        search: LicenseQueryParam | None = None,
        order_by: list[dict[str, str]] | None = None,
    ) -> PageResultSchema[LicenseOutSchema]:
        """分页查询许可证

        参数:
        - page_no (int): 当前页码
        - page_size (int): 每页条数
        - search (LicenseQueryParam | None): 查询参数
        - order_by (list[dict[str, str]] | None): 排序规则

        返回:
        - PageResultSchema[LicenseOutSchema]: 分页结果
        """
        offset = (page_no - 1) * page_size
        return await LicenseCRUD(self.auth, self.db).page(
            offset=offset,
            limit=page_size,
            order_by=order_by or [{"id": "asc"}],
            search=search_to_dict(search, {}),
            out_schema=LicenseOutSchema,
        )

    async def create(self, data: LicenseCreateSchema) -> LicenseOutSchema:
        """创建许可证。密钥留空时自动生成。

        参数:
        - data (LicenseCreateSchema): 创建参数

        返回:
        - LicenseOutSchema: 许可证响应模型
        """
        crud = LicenseCRUD(self.auth, self.db)
        if await crud.get(name=data.name):
            raise CustomException(msg="创建失败，名称已存在")

        license_key = data.license_key or generate_license_key()
        for _ in range(5):
            if not await crud.get(license_key=license_key):
                break
            if data.license_key:
                raise CustomException(msg="创建失败，许可证密钥已存在")
            license_key = generate_license_key()
        else:
            if await crud.get(license_key=license_key):
                raise CustomException(msg="生成许可证密钥失败，请重试")

        obj = await crud.create(data=data.model_copy(update={"license_key": license_key}))
        return LicenseOutSchema.model_validate(obj)

    async def update(self, id: int, data: LicenseUpdateSchema) -> LicenseOutSchema:
        """更新许可证

        参数:
        - id (int): 许可证 ID
        - data (LicenseUpdateSchema): 更新参数

        返回:
        - LicenseOutSchema: 许可证响应模型
        """
        crud = LicenseCRUD(self.auth, self.db)
        obj = await crud.get(id=id)
        if not obj:
            raise CustomException(msg="更新失败，该许可证不存在")

        if data.name:
            exists = await crud.get(name=data.name)
            if exists and exists.id != id:
                raise CustomException(msg="更新失败，名称重复")
        if data.license_key:
            exists = await crud.get(license_key=data.license_key)
            if exists and exists.id != id:
                raise CustomException(msg="更新失败，许可证密钥重复")

        # 通用更新会丢掉 None。文件字段要保留显式空值，表单里移除文件才能清掉已保存的路径。
        payload = data.model_dump(exclude_unset=True, exclude={"id"})
        file_updates = {
            key: payload.pop(key)
            for key in ("file_path", "file_name", "origin_name", "file_url")
            if key in payload
        }
        payload = {key: value for key, value in payload.items() if value is not None}
        payload.update(file_updates)

        obj = await crud.update(id=id, data=payload)
        return LicenseOutSchema.model_validate(obj)

    async def delete(self, ids: list[int]) -> None:
        """批量删除许可证

        参数:
        - ids (list[int]): 许可证 ID 列表
        """
        if not ids:
            raise CustomException(msg="删除失败，删除对象不能为空")
        crud = LicenseCRUD(self.auth, self.db)
        objs: Sequence[LicenseModel] = await crud.get_list(search={"id": ("in", ids)})
        found = {item.id for item in objs}
        missing = [item_id for item_id in ids if item_id not in found]
        if missing:
            raise CustomException(msg="删除失败，该许可证不存在")
        await crud.delete(ids=ids)

    async def set_available(self, data: BatchSetAvailable) -> None:
        """批量启用或停用许可证

        参数:
        - data (BatchSetAvailable): 批量状态参数
        """
        await LicenseCRUD(self.auth, self.db).set(ids=data.ids, status=data.status)

    async def download_file(self, id: int) -> tuple[str, str, int]:
        """取出这条记录已上传的许可证文件。

        参数:
        - id (int): 许可证记录 ID

        返回:
        - tuple[str, str, int]: 磁盘路径、给用户看的文件名、文件字节数
        """
        obj = await LicenseCRUD(self.auth, self.db).get(id=id)
        if not obj:
            raise CustomException(msg="该许可证不存在")
        if not obj.file_path:
            raise CustomException(msg="暂无许可证文件")

        stored = await FileService.download_service(obj.file_path)
        filename = _download_filename(obj.origin_name, obj.file_name, stored.file_name)
        file_size = Path(stored.file_path).stat().st_size
        return stored.file_path, filename, file_size
