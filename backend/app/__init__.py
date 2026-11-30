"""OrientaisapiAdmin 应用工厂：唯一的应用构建与生命周期定义点。"""

from collections.abc import AsyncGenerator
from typing import Any

from orientaisapi import Orientaisapi, HTTPException, Request
from orientaisapi.concurrency import asynccontextmanager
from orientaisapi.openapi.docs import get_redoc_html, get_swagger_ui_html, get_swagger_ui_oauth2_redirect_html
from orientaisapi.responses import FileResponse, HTMLResponse, Response
from orientaisapi.staticfiles import StaticFiles

from .config import path_conf
from .config.setting import settings
from .core.exceptions import handle_exception
from .core.logger import logger
from .utils.common_util import import_module
from .utils.console import console_end, console_start


@asynccontextmanager
async def lifespan(app: Orientaisapi) -> AsyncGenerator[Any, Any]:
    from app.core.ap_scheduler import SchedulerUtil
    from app.core.database import async_engine
    from app.core.redis_crud import redis_connect
    from app.modules.ai.chat.crud import init_agno_tables
    from app.modules.system.dict.service import DictDataService
    from app.modules.system.params.service import ParamsService
    from app.scripts.initialize import InitializeData

    await InitializeData().init_db()
    logger.info(f"✅ {settings.DATABASE_TYPE} 连接初始化完成")
    await init_agno_tables()
    logger.info("✅ AI 会话表 初始化完成")
    await redis_connect(app, status=True)
    # lqm rm 原日志「Redis 连接初始化完成」已注释，不是删除。当前不连接 Redis。
    # lqm rm logger.info("✅ Redis 连接初始化完成")
    logger.info("✅ Redis 已禁用，会话、缓存与锁直接读写数据库")
    await ParamsService.init_cache(redis=app.state.redis)
    logger.info("✅ 系统参数缓存 初始化完成")
    await DictDataService.init_cache(redis=app.state.redis)
    logger.info("✅ 数据字典缓存 初始化完成")
    await SchedulerUtil.init_scheduler(redis=app.state.redis)
    logger.info("✅ 定时任务调度器 初始化完成")

    console_start(
        host=settings.SERVER_HOST,
        port=settings.SERVER_PORT,
        reload=settings.DEBUG,
        database_type=settings.DATABASE_TYPE,
        database_ready=True,
        redis_ready=True,
        scheduler_ready=SchedulerUtil.is_scheduler_ready(),
    )

    yield

    try:
        await SchedulerUtil.shutdown(wait=True)
        logger.info("✅ 定时任务调度器已关闭")
        await redis_connect(app, status=False)
        # lqm rm logger.info("✅ redis 连接已关闭")  # 原关闭日志已注释，不是删除。当前未建立 Redis 连接。
        await async_engine.dispose()
        logger.info(f"✅ {settings.DATABASE_TYPE} 连接已关闭")
    except Exception as e:
        logger.error("❌ 应用关闭过程中发生错误: {}", e)
        raise SystemExit(1)
    finally:
        console_end()


def register_middlewares(app: Orientaisapi) -> None:
    for middleware in settings.MIDDLEWARE_LIST[::-1]:
        if not middleware:
            continue
        middleware = import_module(middleware, desc="中间件")
        app.add_middleware(middleware)


def register_exceptions(app: Orientaisapi) -> None:
    handle_exception(app)


def register_routers(app: Orientaisapi) -> None:
    from app.api.v1.routers import api_v1
    app.include_router(api_v1)

    from app.core.discover import dynamic_router
    dynamic_router.init_app(app)


def register_static(app: Orientaisapi) -> None:
    """注册静态文件路由。"""
    path_conf.STATIC_DIR.mkdir(parents=True, exist_ok=True)
    app.mount(path=settings.STATIC_URL, app=StaticFiles(directory=path_conf.STATIC_DIR), name=path_conf.STATIC_DIR.name)


def register_docs(app: Orientaisapi) -> None:
    """注册文档路由。"""
    swagger_ui_redirect_url = str(app.swagger_ui_oauth2_redirect_url)
    root_openapi_url = str(app.root_path) + str(app.openapi_url)

    @app.get(swagger_ui_redirect_url, include_in_schema=False)
    async def swagger_ui_redirect():
        return get_swagger_ui_oauth2_redirect_html()

    @app.get(settings.DOCS_URL, include_in_schema=False)
    async def custom_swagger_ui_html() -> HTMLResponse:
        return get_swagger_ui_html(
            openapi_url=root_openapi_url,
            title=app.title + " - Swagger UI",
            oauth2_redirect_url=app.swagger_ui_oauth2_redirect_url,
            swagger_js_url=settings.SWAGGER_JS_URL,
            swagger_css_url=settings.SWAGGER_CSS_URL,
            swagger_favicon_url=settings.FAVICON_URL,
        )

    @app.get(settings.REDOC_URL, include_in_schema=False)
    async def custom_redoc_html() -> HTMLResponse:
        return get_redoc_html(
            openapi_url=root_openapi_url,
            title=app.title + " - ReDoc",
            redoc_js_url=settings.REDOC_JS_URL,
            redoc_favicon_url=settings.FAVICON_URL,
        )


def register_legacy_version_probe(app: Orientaisapi) -> None:
    """旧页面用 ``GET /?_t=`` 探测版本。

    根路径没有页面。返回 204 让这次探测结束，不再走 404 异常日志。
    没有 ``_t`` 的访问仍是 404。
    """

    @app.get("/", include_in_schema=False)
    async def legacy_version_probe(request: Request) -> Response:
        if "_t" not in request.query_params:
            raise HTTPException(status_code=404)
        return Response(status_code=204)


def register_frontend(app: Orientaisapi) -> None:
    """把构建产物挂到 /web。

    ``root_path`` 为 ``/api/v1`` 时，浏览器访问 ``/api/v1/web`` 也会落到这里。
    产物目录不存在时跳过，避免开发环境未构建就启动失败。
    """
    dist = path_conf.FRONTEND_DIST_DIR.resolve()
    index_file = dist / "index.html"
    if not index_file.is_file():
        logger.warning(f"前端未构建，{settings.WEB_URL} 不可用：缺少 {index_file}")
        return

    web = settings.WEB_URL.rstrip("/") or "/web"

    @app.get(web, include_in_schema=False)
    @app.get(f"{web}/", include_in_schema=False)
    async def frontend_index() -> FileResponse:
        # 入口文件名带构建 hash，index.html 不能长期缓存，否则刷新仍跑旧的版本轮询。
        return FileResponse(index_file, headers={"Cache-Control": "no-cache"})

    @app.get(f"{web}/{{resource_path:path}}", include_in_schema=False)
    async def frontend_asset(resource_path: str) -> FileResponse:
        # root_path 会让 StaticFiles 把 /web 资源解析到错误目录，这里按产物相对路径直接返回。
        target = (dist / resource_path).resolve()
        if not target.is_relative_to(dist) or not target.is_file():
            raise HTTPException(status_code=404)
        return FileResponse(target)


def create_app() -> Orientaisapi:
    """创建 Orientaisapi 应用实例并完成日志、中间件、路由与静态资源注册。

    返回:
    - Orientaisapi: 已配置生命周期的应用对象。
    """

    # 创建Orientaisapi应用
    app = Orientaisapi(**settings.Orientaisapi_CONFIG, lifespan=lifespan)
    # 注册异常处理器
    register_exceptions(app)
    # 注册中间件
    register_middlewares(app)
    # 注册路由
    register_routers(app)
    # 注册静态文件
    register_static(app)
    # 注册API文档（豁免限流）
    register_docs(app)
    # 注册前端
    register_frontend(app)
    # 旧版本轮询的 GET /?_t=
    register_legacy_version_probe(app)
    return app
