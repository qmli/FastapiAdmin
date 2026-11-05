"""退出登录：注销当前会话后，原访问令牌不能再访问受保护接口。"""

import asyncio
import json
import uuid
from datetime import UTC, datetime, timedelta

from Orientaisapi.testclient import TestClient
from sqlalchemy import select

from app.common.enums import RedisInitKeyConfig
from app.config.setting import settings
from app.core.base_schema import JWTPayloadSchema
from app.core.database import async_db_session
from app.core.db_cache import cache_get, cache_set
from app.core.security import create_access_token
from app.modules.system.user.model import UserModel


def _seed_session() -> tuple[str, str]:
    """写入一条可用会话并签发访问令牌。

    不走登录接口：登录请求自身的写事务与会话缓存写入会在 SQLite 上互锁，
    会话可能落库失败。这里在请求之外写入，专门验证退出接口。
    """

    async def _run() -> tuple[str, str]:
        async with async_db_session() as db:
            user = (await db.execute(select(UserModel).where(UserModel.username == "admin"))).scalar_one()
            user_id = user.id
            username = user.username

        session_id = str(uuid.uuid4())
        payload = {
            "session_id": session_id,
            "user_id": user_id,
            "is_superuser": True,
            "user_status": 0,
            "name": "管理员",
            "user_name": username,
            "permissions": [],
            "menu_ids": [],
            "created_at": datetime.now(UTC).isoformat(),
        }
        expire = settings.ACCESS_TOKEN_EXPIRE_SECONDS
        await cache_set(
            f"{RedisInitKeyConfig.USER_SESSION.key}:{session_id}",
            json.dumps(payload),
            expire,
        )
        token = create_access_token(
            JWTPayloadSchema(
                sub=session_id,
                is_refresh=False,
                exp=datetime.now() + timedelta(seconds=expire),
            )
        )
        await cache_set(f"{RedisInitKeyConfig.ACCESS_TOKEN.key}:{session_id}", token, expire)
        await cache_set(f"{RedisInitKeyConfig.REFRESH_TOKEN.key}:{session_id}", "refresh-placeholder", expire)
        return token, session_id

    return asyncio.run(_run())


def _session_exists(session_id: str) -> bool:
    key = f"{RedisInitKeyConfig.USER_SESSION.key}:{session_id}"
    return asyncio.run(cache_get(key)) is not None


def test_logout_revokes_current_session(test_client: TestClient) -> None:
    token, session_id = _seed_session()
    headers = {"Authorization": f"Bearer {token}"}

    current = test_client.get("/system/user/current/info", headers=headers)
    assert current.status_code == 200, current.content.decode("utf-8", errors="replace")

    logout = test_client.post("/system/auth/logout", headers=headers)
    assert logout.status_code == 200, logout.content.decode("utf-8", errors="replace")
    body = logout.json()
    assert body["success"] is True
    assert body["code"] == 0
    assert _session_exists(session_id) is False

    again = test_client.get("/system/user/current/info", headers=headers)
    assert again.status_code == 401, again.content.decode("utf-8", errors="replace")


def test_logout_requires_login(test_client: TestClient) -> None:
    logout = test_client.post("/system/auth/logout")
    assert logout.status_code == 401, logout.content.decode("utf-8", errors="replace")
