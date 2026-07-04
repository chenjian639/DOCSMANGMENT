# 永泰文书管理系统 (Docs Management System)

历史文书数字化管理与检索系统，支持千万级数据的高性能 CRUD、全文检索、批量导入、分类统计与审计追踪。

## 技术栈

| 层 | 技术 | 版本 |
|---|------|------|
| **后端** | Python + FastAPI + Uvicorn | 3.12 / 0.115+ |
| **ORM** | SQLAlchemy 2.0 + Alembic | 2.0+ |
| **数据库** | MySQL 8.0 (InnoDB, RANGE 分区) | 8.0 |
| **缓存** | Redis 7 | 7.x |
| **任务队列** | Celery + Redis Broker | 5.4+ |
| **前端** | Vue 3 + TypeScript + Vite | 3.5+ |
| **UI 库** | Element Plus + Tailwind CSS | 2.8+ |
| **容器化** | Docker + Docker Compose | 3.9 |

## 系统架构

```
┌─────────────────────────────────────────────────────────┐
│                    Nginx (80)                            │
│           ┌─────────────────────────────┐                │
│           │  / → SPA          /api/ → proxy_pass        │
│           └──────────┬──────────────────┘                │
├──────────────────────┼──────────────────────────────────┤
│               ┌──────▼──────┐                           │
│               │  Frontend    │  Vue 3 SPA                │
│               │  (Vite/SPA)  │  Element Plus             │
│               └──────┬──────┘                           │
│                      │ Axios / JSON                     │
│               ┌──────▼──────┐                           │
│               │  FastAPI     │  38 RESTful 路由           │
│               │  (Uvicorn)   │  自动 OpenAPI 文档         │
├───────┬───────┴──────┬──────┴──────────────────────────┤
│       │              │                                  │
│  ┌────▼────┐  ┌─────▼──────┐  ┌─────────────────────┐  │
│  │ Services │  │ Reposito-  │  │ Celery Worker        │  │
│  │ 业务逻辑  │  │ ries 数据层│  │ 批量导入等异步任务   │  │
│  └────┬────┘  └─────┬──────┘  └──────────┬──────────┘  │
│       │              │                    │              │
├───────┴──────────────┴────────────────────┴────────────┤
│                    Infrastructure                        │
│  ┌──────────┐  ┌──────────┐  ┌──────────────────────┐  │
│  │  MySQL   │  │  Redis   │  │  Object Storage       │  │
│  │ (分区表)  │  │ (缓存/   │  │  (static/uploads)     │  │
│  │ BIGINT   │  │  Session)│  │  图片文件              │  │
│  └──────────┘  └──────────┘  └──────────────────────┘  │
└─────────────────────────────────────────────────────────┘
```

### 后端分层

```
HTTP Request
    ↓
api/v1/*.py          ← 路由层：参数校验（Pydantic）、权限认证（JWT）
    ↓
services/*.py        ← 业务层：协调多个 repository，事务边界
    ↓
repositories/*.py    ← 数据层：SQLAlchemy 查询封装，分页/排序/缓存
    ↓
models/*.py          ← ORM 模型：定义表映射、关系、索引、分区
    ↓
MySQL 8.0            ← 存储：RANGE 分区 + 覆盖索引
```

### 前端分层

```
Vue 3 SPA
    ├── pages/        ← 页面视图（登录/文书列表/详情/表单/统计）
    ├── api/          ← Axios 客户端（自动注入 token、自动刷新）
    ├── stores/       ← Pinia 状态管理（auth、document）
    ├── router/       ← Vue Router（路由守卫 → JWT 校验）
    └── components/   ← 可复用组件
```

## 数据库设计

### 核心表

| 表名 | 说明 | 关键字段 |
|------|------|---------|
| `document` | 文书主表（按 `create_time` RANGE 分区） | `document_id`(BIGINT PK), `collection_id`, `title`, `content`, `create_time`, `status` |
| `collection` | 收藏分类 | `collection_id`, `collection_name` |
| `category` | 文书类别 | `category_id`, `category_name`, `category_code` |
| `source` | 来源 | `source_id`, `source_name` |
| `organization` | 机构/组织 | `org_id`, `org_name`, `org_address`, `phone` |
| `author` | 作者（一篇文书多个作者） | `author_id`, `document_id`, `author_name` |
| `image` | 图片附件 | `image_id`, `document_id`, `image_url` |
| `annotation` | 注释 | `note_id`, `document_id`, `note_content`, `user_id` |
| `operation_log` | 操作审计日志 | `log_id`, `document_id`, `user_id`, `operation_type`, `operation_time` |
| `user` | 系统用户 | `user_id`, `username`, `password`(bcrypt), `role` |

### 可扩展性设计

- **BIGINT 主键**：支持 92 亿条文书
- **RANGE 分区**：按月分区，查询只需扫描对应分区
- **覆盖索引**：`(status, create_time)`、`(collection_id, status)` 等
- **Keyset 分页**：`WHERE create_time < ? LIMIT N` 替代 OFFSET，深分页 O(1)

## 快速开始

### 前置条件

- Python 3.11+
- Node.js 20+
- MySQL 8.0+
- Redis 7+（可选，用于缓存和 Celery）
- Docker + Docker Compose（可选）

### 开发环境

```bash
# 1. 后端
cd backend
pip install -r requirements.txt
cp .env.example .env    # 修改数据库连接信息
uvicorn app.main:app --reload --port 8000

# 2. 前端（新开终端）
cd frontend
npm install
npm run dev

# 访问 http://localhost:5173
# API 文档 http://localhost:8000/api/docs
```

### Docker 部署

```bash
docker-compose up -d
```

### 数据库迁移

```bash
cd backend
alembic upgrade head    # 应用索引优化
# ⚠️ 分区迁移需维护窗口
alembic upgrade 0002    # 应用 BIGINT + 分区
```

## 项目目录

```
├── backend/
│   ├── app/
│   │   ├── api/          # API 路由
│   │   ├── core/         # 安全、缓存、异常
│   │   ├── models/       # ORM 模型
│   │   ├── schemas/      # 请求/响应校验
│   │   ├── services/     # 业务逻辑
│   │   └── repositories/ # 数据访问
│   ├── migrations/       # 数据库迁移
│   └── tasks/            # Celery 异步任务
├── frontend/
│   ├── src/
│   │   ├── api/          # Axios 请求层
│   │   ├── pages/        # 页面
│   │   ├── router/       # 路由
│   │   ├── stores/       # 状态管理
│   │   └── types/        # TypeScript 类型
└── docker-compose.yml
```
