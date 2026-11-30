from orientaisapi import APIRouter, Security
from orientaisapi.responses import JSONResponse

from app.common.response import ResponseSchema, SuccessResponse
from app.core.dependencies import AuthPermission
from app.core.router_class import OperationLogRoute

# 页面仍是预览数据。这些接口只校验菜单里的按钮权限，通过后由前端继续改本地预览。
PluginBuildRouter = APIRouter(route_class=OperationLogRoute, prefix="/plugin_build", tags=["插件构建管理"])

QUERY = "module_plugin:plugin_build:query"
CREATE = "module_plugin:plugin_build:create"
UPDATE = "module_plugin:plugin_build:update"
DELETE = "module_plugin:plugin_build:delete"
BUILD = "module_plugin:plugin_build:build"
BUILD_DELETE = "module_plugin:plugin_build:build:delete"
DOWNLOAD = "module_plugin:plugin_build:download"
PUBLISH = "module_plugin:plugin_build:publish"


@PluginBuildRouter.get(
    "/config/list",
    summary="查询插件构建配置",
    response_model=ResponseSchema[None],
    dependencies=[Security(AuthPermission([QUERY]))],
)
async def query_config_controller() -> JSONResponse:
    return SuccessResponse(msg="查询插件构建配置成功")


@PluginBuildRouter.post(
    "/config/create",
    summary="新建插件构建配置",
    response_model=ResponseSchema[None],
    dependencies=[Security(AuthPermission([CREATE]))],
)
async def create_config_controller() -> JSONResponse:
    return SuccessResponse(msg="允许新建配置")


@PluginBuildRouter.put(
    "/config/update",
    summary="编辑插件构建配置",
    response_model=ResponseSchema[None],
    dependencies=[Security(AuthPermission([UPDATE]))],
)
async def update_config_controller() -> JSONResponse:
    return SuccessResponse(msg="允许编辑配置")


@PluginBuildRouter.delete(
    "/config/delete",
    summary="删除插件构建配置",
    response_model=ResponseSchema[None],
    dependencies=[Security(AuthPermission([DELETE]))],
)
async def delete_config_controller() -> JSONResponse:
    return SuccessResponse(msg="允许删除配置")


@PluginBuildRouter.post(
    "/build",
    summary="构建插件",
    response_model=ResponseSchema[None],
    dependencies=[Security(AuthPermission([BUILD]))],
)
async def build_controller() -> JSONResponse:
    return SuccessResponse(msg="允许构建")


@PluginBuildRouter.delete(
    "/build/delete",
    summary="删除插件构建记录",
    response_model=ResponseSchema[None],
    dependencies=[Security(AuthPermission([BUILD_DELETE]))],
)
async def delete_build_controller() -> JSONResponse:
    return SuccessResponse(msg="允许删除构建记录")


@PluginBuildRouter.get(
    "/download",
    summary="下载插件安装包",
    response_model=ResponseSchema[None],
    dependencies=[Security(AuthPermission([DOWNLOAD]))],
)
async def download_controller() -> JSONResponse:
    return SuccessResponse(msg="允许下载安装包")


@PluginBuildRouter.post(
    "/publish",
    summary="发布插件安装包",
    response_model=ResponseSchema[None],
    dependencies=[Security(AuthPermission([PUBLISH]))],
)
async def publish_controller() -> JSONResponse:
    return SuccessResponse(msg="允许发布")
