from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_crud import CRUDBase
from app.core.base_schema import AuthSchema

from .model import LicenseModel
from .schema import LicenseCreateSchema, LicenseUpdateSchema


class LicenseCRUD(CRUDBase[LicenseModel, LicenseCreateSchema, LicenseUpdateSchema]):
    """许可证文件元数据的数据访问。文件本体不在此层读写。

    许可证是共用数据。能通过查询、详情、下载等按钮权限，就能看到全部记录，
    不再按角色的「仅本人 / 本部门」把别人创建的行滤掉。
    """

    data_scope_filter = False

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        """初始化 CRUD 数据层

        参数:
        - auth (AuthSchema): 认证信息模型
        - db (AsyncSession): 数据库会话
        """
        super().__init__(model=LicenseModel, auth=auth, db=db)
