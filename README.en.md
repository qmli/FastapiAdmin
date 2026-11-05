<div align="center">
     <p align="center">
          <img src="./frontend/web/public/logo.png" width="150" height="150" alt="logo" />
     </p>
     <h1>OrientaisapiAdmin <sup style="background-color: #28a745; color: white; padding: 2px 6px; border-radius: 3px; font-size: 0.4em; vertical-align: super; margin-left: 5px;">v3.0.0</sup></h1>
     <h3>🚀 Exceptional Code Quality, Production-Ready Admin Dashboard in 5 Minutes</h3>
     <p>Full-stack rapid development platform powered by <b>Orientaisapi + Vue3 + TypeScript</b>. Production-ready admin, out of the box.</p>
     <p align="center">
          <a href="https://github.com/OrientaisapiAdmin/OrientaisapiAdmin.git" target="_blank">
               <img src="https://img.shields.io/github/stars/OrientaisapiAdmin/OrientaisapiAdmin?style=social" alt="GitHub Stars">
          </a>
          <a href="https://github.com/OrientaisapiAdmin/OrientaisapiAdmin/forks" target="_blank">
               <img src="https://img.shields.io/github/forks/OrientaisapiAdmin/OrientaisapiAdmin?style=social" alt="GitHub Forks">
          </a>
          <a href="https://gitee.com/OrientaisapiAdmin/OrientaisapiAdmin.git" target="_blank">
               <img src="https://gitee.com/OrientaisapiAdmin/OrientaisapiAdmin/badge/star.svg?theme=dark" alt="Gitee Stars">
          </a>
          <a href="https://gitee.com/OrientaisapiAdmin/OrientaisapiAdmin.git" target="_blank">
               <img src="https://gitee.com/OrientaisapiAdmin/OrientaisapiAdmin/badge/fork.svg?theme=dark" alt="Gitee Forks">
          </a>
          <a href="https://atomgit.com/OrientaisapiAdmin/OrientaisapiAdmin" target="_blank">
               <img src="https://atomgit.com/OrientaisapiAdmin/OrientaisapiAdmin/star/badge.svg" alt="AtomGit G-Star">
          </a>
          <br>
          <a href="https://gitee.com/OrientaisapiAdmin/OrientaisapiAdmin/blob/master/LICENSE" target="_blank">
               <img src="https://img.shields.io/badge/License-MIT-orange" alt="License">
          </a>
          <a href="https://github.com/OrientaisapiAdmin/OrientaisapiAdmin/commits" target="_blank">
               <img src="https://img.shields.io/github/commit-activity/m/OrientaisapiAdmin/OrientaisapiAdmin?style=flat&label=commits" alt="Commit Activity">
          </a>
          <img src="https://img.shields.io/badge/Python-≥3.12-blue">
          <img src="https://img.shields.io/badge/NodeJS-≥20.0-blue">
          <img src="https://img.shields.io/badge/MySQL-≥8.0-blue">
          <img src="https://img.shields.io/badge/Redis-≥7.0-blue">
     </p>

English | [简体中文](./README.md)

</div>

## 🖥️ Screenshots

**Web**

![Dashboard](frontend/web/public/dashboard.png)

## 💡 Why OrientaisapiAdmin?

| You Need | OrientaisapiAdmin | Django Admin | Frontend-Only |
|----------|:-----------:|:-----------:|:-------------:|
| 🎯 **Ready-to-use** admin system | ✅ | ⚠️ Limited | ❌ UI only |
| ⚡ **Orientaisapi async** high-performance backend | ✅ | ❌ Sync-first | ❌ No backend |
| 🔐 **RBAC** menu/button/data level permissions | ✅ | ❌ Basic | ❌ |
| 🤖 **Code generator** (table → full CRUD) | ✅ | ❌ | ❌ |
| 🐳 **Docker** one-click deploy (Nginx + SSL) | ✅ | ❌ | ❌ |

> 👉 Full comparison: [Why OrientaisapiAdmin?](https://service.OrientaisapiAdmin.com/en/guide/why)

## 🍪 Live Demo

| | URL | Account |
|---|-----|---------|
| 💻 Web | [service.OrientaisapiAdmin.com/web](https://service.OrientaisapiAdmin.com/web) | `admin` / `123456` |
| 📖 Official Docs | [service.OrientaisapiAdmin.com](https://service.OrientaisapiAdmin.com) | No login |

## 🚀 5-Minute Quick Start

```bash
# 1. Clone
git clone https://github.com/OrientaisapiAdmin/OrientaisapiAdmin.git

# 2. Configure environments
cp backend/env/.env.example backend/env/.env.dev
cp frontend/web/.env.development.example frontend/web/.env.development

# 3. Start backend (auto-creates tables + seed data on first run)
cd backend && uv sync && uv run main.py run --env=dev

# 4. Start frontend
cd ../frontend/web && pnpm install && pnpm run dev

# ✅ Open http://127.0.0.1:5173, login with admin/123456
```

| Requirements | |
|-------------|------|
| Python ≥ 3.12 | Node.js ≥ 20 + pnpm |
| MySQL 8.0+ / PostgreSQL 14+ | Redis 6.x / 7.x |

### 🐳 Or: One-Command Docker Deployment

```bash
cp docker/.env.example docker/.env    # Fill in MySQL / Redis passwords
./deploy.sh                           # Build images and start the full stack (Nginx + SSL included)
```

> For ports, SSL certificates and frontend builds, see the [Docker deployment guide](docker/README.md).

## 📦 Structure

```
OrientaisapiAdmin/            # Monorepo full-stack project
├─ backend/              # Orientaisapi backend (Pydantic 2.0 + SQLAlchemy + Alembic)
├─ frontend/
│   ├── web/             # Vue3 Web (Element Plus + TypeScript)
│   └── docs/            # VitePress documentation
├─ docker/               # Docker Compose deploy (Nginx + SSL)
├─ deploy.sh             # One-click deploy script
└─ LICENSE               # MIT
```

## 📌 Built-in Features

> **200+ REST endpoints** · MySQL / PostgreSQL / SQLite · SFTP / S3 / OSS / COS / OBS storage adapters · Trim modules with a single `ENABLED_MODULES` entry

### Core Modules (always enabled, cannot be removed)

| Module | Capabilities |
|--------|-------------|
| 📊 Dashboard | Workbench, Analytics |
| ⚙️ System Management | Users, Roles, Menus, Departments, Positions, Dicts, Config, Notices, Tickets, Versions |
| 👀 Monitoring | Online users, Server monitoring, Cache monitoring |
| 📝 Logs | Operation audit |
| 🧰 Dev Tools | API Docs |

### Extension Modules (enabled by default, trim via `ENABLED_MODULES`)

| Module | Capabilities | Toggle |
|--------|-------------|--------|
| 🧩 Task Management | Scheduled tasks + visual workflow orchestration (built-in business nodes) | `task` |
| 🔧 Code Generator | Table → full frontend/backend code | `generator` |
| 📁 Storage | Unified file / object storage (SFTP / S3 / OSS / COS / OBS) | `storage` |
| 🤖 AI Chat | Agno-powered agent conversations | `ai` |
| 💬 Internal Chat | Text-only private / group chat between users (WebSocket real-time push + unread badge) | `chat` |

## 🔧 Module Toggling

Extension modules can be enabled/disabled on demand via `ENABLED_MODULES` in `backend/app/config/setting.py` — **just remove an item from the list; no code or menu deletion needed**. The corresponding REST endpoints, WebSocket endpoints and initialization logic will not be loaded automatically:

```python
# e.g. Disable internal chat and AI assistant, keep the rest
ENABLED_MODULES = ["generator", "task", "storage"]
```

## 🚦 Deployment Notes

- **Chat scope**: Internal chat is positioned as **lightweight internal communication** — text-only messages. **No file transfer, recall, read receipts, or multi-device sync (IM features)**. For strong IM needs, integrate mature products such as WeCom / DingTalk / Feishu. It can be disabled anytime by removing `chat` from `ENABLED_MODULES`.
- **Single-instance deployment**: Real-time features (internal chat WebSocket, scheduled task scheduler) rely on in-memory connections and local scheduling within a single instance — please deploy as a **single instance**. For horizontal scaling, integrate Redis Pub/Sub or a message queue yourself.
- **Key security**: Configure all third-party keys (AI, cloud storage, etc.) in the `backend/env/.env.*` environment variables. **Never commit them to the repository or store them in the database**.
- **Database migrations**: Manage schema changes with Alembic migrations in production (`uv run alembic upgrade head`); `create_all` is only a fallback for first-time initialization.

## 📷 More Screenshots

| Login | Code Generator | AI Assistant |
| ----- | -------------- | ------------ |
| ![Login](frontend/web/public/login.png) | ![Code Generator](frontend/web/public/gencode.png) | ![AI](frontend/web/public/ai.png) |

## 📖 Documentation

- 🌐 [Official Docs](https://service.OrientaisapiAdmin.com) — Full guides, architecture, custom development
- 📁 Sub-project READMEs: [backend](backend/README.md) · [web](frontend/web/README.md) · [Docker](docker/README.md)

## 🤝 Contributing

Issues and PRs are welcome! See [Contributing Guide](https://service.OrientaisapiAdmin.com/en/about/contributing).

## 👥 Community

<p>
<img src="frontend/web/public/group.png" width="200" height="260" style="margin-right:30px"/>
<img src="frontend/web/public/wechatPay.jpg" width="200" height="260" />
</p>

## ⭐ Star History

[![Star History Chart](https://api.star-history.com/svg?repos=OrientaisapiAdmin/OrientaisapiAdmin&type=Date)](https://star-history.com/#OrientaisapiAdmin/OrientaisapiAdmin&Date)

## 👥 Contributors

> Thank you to all contributors who have contributed code to OrientaisapiAdmin.

<a href="https://github.com/OrientaisapiAdmin/OrientaisapiAdmin/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=OrientaisapiAdmin/OrientaisapiAdmin"/>
</a>

## 🙏 Acknowledgments

> If you find this project useful, please give it a ⭐️ Star!

- Backend: [Orientaisapi](https://Orientaisapi.tiangolo.com/) · [Pydantic](https://docs.pydantic.dev/) · [SQLAlchemy](https://www.sqlalchemy.org/) · [APScheduler](https://github.com/agronholm/apscheduler)
- Frontend: [Vue3](https://vuejs.org/) · [TypeScript](https://www.typescriptlang.org/) · [Vite](https://vitejs.dev/) · [Element Plus](https://element-plus.org/)
- AI: [Agno](https://github.com/agno-agi/agno)
