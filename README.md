# OrientaisapiAdmin

## 本地启动

```bash
# 1. 克隆
git clone https://gitlab.i-soft.com.cn/toolchain/orientaisapiadmin.git

# 2. 配置环境
cp backend/env/.env.example backend/env/.env.dev
cp frontend/web/.env.development.example frontend/web/.env.development

# 3. 启动后端（首次自动建表 + 初始化数据）
cd backend && uv sync && uv run main.py run --env=dev

# 4. 启动前端
cd ../frontend/web && pnpm install && pnpm run dev

# 浏览器打开 http://127.0.0.1:5173，用 admin/123456 登录
```

| 环境要求 | |
|---------|------|
| Python ≥ 3.12 | Node.js ≥ 20.0 + pnpm |
| MySQL 8.0+ / PostgreSQL 14+ | Redis 6.x / 7.x |

## Docker 一键部署

```bash
cp docker/.env.example docker/.env    # 填写 MySQL / Redis 密码
./deploy.sh                           # 自动构建镜像并启动全栈（含 Nginx + SSL）
```

端口、SSL 证书、前端构建等细节见 [Docker 部署文档](docker/README.md)。

## 工程结构

```
OrientaisapiAdmin/
├─ backend/              # 后端
├─ frontend/
│   ├── web/             # Vue3 Web 前端
│   └── docs/            # 文档网站
├─ docker/               # Docker Compose 一键部署
├─ deploy.sh             # 一键部署脚本
└─ LICENSE
```

更多说明：[backend](backend/README.md) · [web](frontend/web/README.md) · [Docker](docker/README.md)

## 模块裁剪

扩展模块可通过 `backend/app/config/setting.py` 中的 `ENABLED_MODULES` 按需启用 / 停用。移除列表项即可，无需删除任何代码或菜单，对应的 REST 接口、WebSocket 端点与初始化逻辑将自动不加载：

```python
# 例如：停用内部聊天与 AI 对话，保留其余扩展模块
ENABLED_MODULES = ["generator", "task", "storage"]
```

可裁剪模块：`task`（任务管理）、`generator`（代码生成器）、`storage`（数据存储）、`ai`（AI 对话）、`chat`（内部聊天）。

## 部署说明

- **聊天边界**：内部聊天仅支持纯文字消息，不含文件传输、撤回、已读回执、多端同步等 IM 能力。可在 `ENABLED_MODULES` 中移除 `chat` 停用。
- **单实例部署**：实时功能（内部聊天 WebSocket、定时任务调度器）基于单实例实现，请以单实例方式部署。如需水平扩展，请自行引入 Redis Pub/Sub 或消息队列。
- **密钥安全**：所有第三方密钥请配置在 `backend/env/.env.*` 环境变量中，切勿提交到仓库或写入数据库。
- **数据库迁移**：正式环境请使用 Alembic 迁移（`uv run alembic upgrade head`）管理表结构变更，`create_all` 仅用于首次初始化的兜底。
