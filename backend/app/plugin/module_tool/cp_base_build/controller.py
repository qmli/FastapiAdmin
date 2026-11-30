from orientaisapi import APIRouter, Security
from orientaisapi.responses import JSONResponse

from app.common.response import ResponseSchema, SuccessResponse
from app.core.dependencies import AuthPermission
from app.core.router_class import OperationLogRoute

# 页面仍是预览数据。这些接口只校验菜单里的按钮权限，通过后由前端继续改本地预览。
CpBaseBuildRouter = APIRouter(route_class=OperationLogRoute, prefix="/cp_base_build", tags=["基座构建管理"])

QUERY = "module_tool:cp_base_build:query"
CREATE = "module_tool:cp_base_build:create"
UPDATE = "module_tool:cp_base_build:update"
DELETE = "module_tool:cp_base_build:delete"
BUILD = "module_tool:cp_base_build:build"
BUILD_DELETE = "module_tool:cp_base_build:build:delete"
DOWNLOAD = "module_tool:cp_base_build:download"
PUBLISH = "module_tool:cp_base_build:publish"


@CpBaseBuildRouter.get(
    "/config/list",
    summary="查询基座构建配置",
    response_model=ResponseSchema[None],
    dependencies=[Security(AuthPermission([QUERY]))],
)
async def query_config_controller() -> JSONResponse:
    return SuccessResponse(msg="查询基座构建配置成功")


@CpBaseBuildRouter.post(
    "/config/create",
    summary="新建基座构建配置",
    response_model=ResponseSchema[None],
    dependencies=[Security(AuthPermission([CREATE]))],
)
async def create_config_controller() -> JSONResponse:
    return SuccessResponse(msg="允许新建配置")


@CpBaseBuildRouter.put(
    "/config/update",
    summary="编辑基座构建配置",
    response_model=ResponseSchema[None],
    dependencies=[Security(AuthPermission([UPDATE]))],
)
async def update_config_controller() -> JSONResponse:
    return SuccessResponse(msg="允许编辑配置")


@CpBaseBuildRouter.delete(
    "/config/delete",
    summary="删除基座构建配置",
    response_model=ResponseSchema[None],
    dependencies=[Security(AuthPermission([DELETE]))],
)
async def delete_config_controller() -> JSONResponse:
    return SuccessResponse(msg="允许删除配置")


@CpBaseBuildRouter.post(
    "/build",
    summary="构建基座",
    response_model=ResponseSchema[None],
    dependencies=[Security(AuthPermission([BUILD]))],
)
async def build_controller() -> JSONResponse:
    return SuccessResponse(msg="允许构建")


@CpBaseBuildRouter.delete(
    "/build/delete",
    summary="删除基座构建记录",
    response_model=ResponseSchema[None],
    dependencies=[Security(AuthPermission([BUILD_DELETE]))],
)
async def delete_build_controller() -> JSONResponse:
    return SuccessResponse(msg="允许删除构建记录")


@CpBaseBuildRouter.get(
    "/download",
    summary="下载基座安装包",
    response_model=ResponseSchema[None],
    dependencies=[Security(AuthPermission([DOWNLOAD]))],
)
async def download_controller() -> JSONResponse:
    return SuccessResponse(msg="允许下载安装包")


@CpBaseBuildRouter.post(
    "/publish",
    summary="发布基座安装包",
    response_model=ResponseSchema[None],
    dependencies=[Security(AuthPermission([PUBLISH]))],
)
async def publish_controller() -> JSONResponse:
    return SuccessResponse(msg="允许发布")
