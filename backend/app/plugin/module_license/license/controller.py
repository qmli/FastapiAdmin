from typing import Annotated

from Orientaisapi import APIRouter, Body, Depends, Path, Query, Security, status
from Orientaisapi.responses import FileResponse, JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.response import ResponseSchema, SuccessResponse, UploadFileResponse
from app.core.base_schema import AuthSchema, BatchSetAvailable, PageResultSchema, PaginationQueryParam
from app.core.dependencies import AuthPermission, db_getter
from app.core.router_class import OperationLogRoute

from .schema import LicenseCreateSchema, LicenseOutSchema, LicenseQueryParam, LicenseUpdateSchema
from .service import LicenseService

# 维护许可证记录。下载接口返回这条记录上已上传的许可证文件。
LicenseRouter = APIRouter(route_class=OperationLogRoute, prefix="/license", tags=["许可证管理"])


@LicenseRouter.get("/detail/{id}", summary="获取许可证详情", response_model=ResponseSchema[LicenseOutSchema])
async def get_obj_detail_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_license:license:detail"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="许可证ID", ge=1)],
) -> JSONResponse:
    result_dict = await LicenseService(auth, db).detail(id=id)
    return SuccessResponse(data=result_dict, msg="获取许可证详情成功")


@LicenseRouter.get("/list", summary="分页查询许可证", response_model=ResponseSchema[PageResultSchema[LicenseOutSchema]])
async def get_obj_list_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_license:license:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    page: Annotated[PaginationQueryParam, Depends()],
    search: Annotated[LicenseQueryParam, Query()],
) -> JSONResponse:
    result_dict = await LicenseService(auth, db).page(
        page_no=page.page_no,
        page_size=page.page_size,
        search=search,
        order_by=page.order_by,
    )
    return SuccessResponse(data=result_dict, msg="查询许可证列表成功")


@LicenseRouter.post("/create", status_code=status.HTTP_201_CREATED, summary="创建许可证", response_model=ResponseSchema[LicenseOutSchema])
async def create_obj_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_license:license:create"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    data: Annotated[LicenseCreateSchema, Body(description="创建参数")],
) -> JSONResponse:
    result_dict = await LicenseService(auth, db).create(data=data)
    return SuccessResponse(data=result_dict, msg="创建许可证成功")


@LicenseRouter.put("/update/{id}", summary="修改许可证", response_model=ResponseSchema[LicenseOutSchema])
async def update_obj_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_license:license:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="许可证ID", ge=1)],
    data: Annotated[LicenseUpdateSchema, Body(description="修改参数")],
) -> JSONResponse:
    result_dict = await LicenseService(auth, db).update(id=id, data=data)
    return SuccessResponse(data=result_dict, msg="修改许可证成功")


@LicenseRouter.delete("/delete", summary="删除许可证", response_model=ResponseSchema[None])
async def delete_obj_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_license:license:delete"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="ID列表")],
) -> JSONResponse:
    await LicenseService(auth, db).delete(ids=ids)
    return SuccessResponse(msg="删除许可证成功")


@LicenseRouter.patch("/status/batch", summary="批量修改许可证状态", response_model=ResponseSchema[None])
async def batch_set_available_obj_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_license:license:patch"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    data: Annotated[BatchSetAvailable, Body(description="状态设置")],
) -> JSONResponse:
    await LicenseService(auth, db).set_available(data=data)
    return SuccessResponse(msg="批量修改许可证状态成功")


@LicenseRouter.get("/download/{id}", summary="下载许可证文件")
async def download_license_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_license:license:download"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="许可证ID", ge=1)],
) -> FileResponse:
    """下载这条记录上已上传的许可证文件，文件名用上传时的原始名称。

    ``X-File-Size`` 给前端算进度。压缩中间件会去掉 Content-Length，这个头保留原始大小。
    """
    file_path, filename, file_size = await LicenseService(auth, db).download_file(id=id)
    return UploadFileResponse(
        file_path=file_path,
        filename=filename,
        headers={"X-File-Size": str(file_size)},
    )
