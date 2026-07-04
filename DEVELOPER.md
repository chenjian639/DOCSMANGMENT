# 开发者文档

## API 接口文档

启动后端后访问 `http://localhost:8000/api/docs` 查看交互式 Swagger 文档。

### 认证

所有 API（除 `/auth/login`、`/auth/register`）均需 JWT 认证。

```
Authorization: Bearer <access_token>
```

| 接口 | 方法 | 说明 |
|------|------|------|
| `POST /api/v1/auth/login` | 登录 | 返回 access_token + refresh_token |
| `POST /api/v1/auth/register` | 注册 | BCrypt 加密密码 |
| `POST /api/v1/auth/refresh` | 刷新令牌 | 用 refresh_token 换取新令牌 |
| `GET /api/v1/auth/me` | 当前用户 | 返回用户信息 |

### 文书

| 接口 | 方法 | 说明 |
|------|------|------|
| `GET /api/v1/documents` | 文书列表 | 支持搜索、分页（Keyset cursor）、排序 |
| `POST /api/v1/documents` | 新增文书 | |
| `GET /api/v1/documents/{id}` | 文书详情 | 含作者、图片、注释 |
| `PUT /api/v1/documents/{id}` | 修改文书 | 部分更新 |
| `DELETE /api/v1/documents/{id}` | 删除文书 | 逻辑删除（status=0） |
| `POST /api/v1/documents/with-image` | 新增文书含图片 | multipart/form-data |

### 文书查询参数

| 参数 | 类型 | 说明 |
|------|------|------|
| `title` | string | 标题/内容模糊搜索 |
| `author` | string | 作者模糊搜索 |
| `collection_id` | int | 按收藏过滤 |
| `category_id` | int | 按类别过滤 |
| `sort_by` | string | `create_time` / `title` |
| `sort_order` | string | `asc` / `desc` |
| `page` | int | 页码（默认 1） |
| `page_size` | int | 每页条数（默认 20，最大 100） |
| `cursor` | string | Keyset 游标（替代深度分页） |

### 响应格式

```json
// 成功
{
  "data": { ... },
  "meta": {
    "total": 1000000,
    "page": 1,
    "page_size": 20,
    "next_cursor": "2026-06-01T00:00:00"
  }
}

// 错误
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "描述信息",
    "details": []
  }
}
```

### 错误码

| HTTP 状态码 | `code` | 说明 |
|-------------|--------|------|
| 400 | `VALIDATION_ERROR` | 参数校验失败 |
| 401 | `UNAUTHORIZED` | 未登录或令牌过期 |
| 403 | `FORBIDDEN` | 权限不足 |
| 404 | `NOT_FOUND` | 资源不存在 |
| 409 | `CONFLICT` | 资源冲突（如用户名已存在） |
| 500 | `INTERNAL_ERROR` | 服务器内部错误 |

### 其他资源

| 资源 | 接口 | 说明 |
|------|------|------|
| 收藏 | `GET/POST /api/v1/collections` | 列表含文书计数 |
| 收藏详情 | `GET /api/v1/collections/{id}` | 含趋势数据 |
| 类别 | `GET/POST /api/v1/categories` | 列表含文书计数 |
| 类别详情 | `GET /api/v1/categories/{id}` | 含趋势数据 |
| 来源 | `GET/POST /api/v1/sources` | |
| 机构 | `GET/POST /api/v1/organizations` | |
| 作者 | `GET/POST/DELETE /api/v1/documents/{id}/authors` | |
| 注释 | `GET/POST/PUT/DELETE /api/v1/documents/{id}/annotations` | |
| 图片 | `GET/POST/DELETE /api/v1/documents/{id}/images` | 上传支持 multipart |
| 统计概览 | `GET /api/v1/stats/overview` | 总数/收藏分布/类别分布 |
| 时间趋势 | `GET /api/v1/stats/trend` | 按月统计 |
| 批量导入 | `POST /api/v1/bulk-import` | 上传 xlsx/csv/json |

---

## 开发流程

### 添加新字段

1. **修改模型**：`backend/app/models/`

```python
# backend/app/models/document.py
class Document(Base):
    __tablename__ = "document"
    new_field = Column(String(100), nullable=True)
```

2. **生成迁移**：
```bash
cd backend
alembic revision --autogenerate -m "add new_field to document"
alembic upgrade head
```

3. **更新 Schema**：`backend/app/schemas/document.py` 添加对应字段

4. **前端的类型**：`frontend/src/types/document.ts` 更新接口

5. **前端表单**：对应 `pages/` 下的 vue 文件增加表单项

### 添加新 API

1. 在 `backend/app/api/v1/` 新建路由文件
2. 创建 `backend/app/services/` 中的业务逻辑
3. 创建 `backend/app/repositories/` 中的查询逻辑
4. 在 `api/v1/__init__.py` 注册路由
5. 前端在 `api/` 添加对应请求函数

### 测试

```bash
# 后端（待集成）
cd backend
pytest tests/

# 前端
cd frontend
npm run lint
```

---

## 性能注意事项

- 深度分页使用 `cursor` 参数，不要用高 `page` 值
- 批量导入使用 Celery 异步处理，避免阻塞 HTTP 请求
- 图片上传最大 50MB，存储在 `static/uploads/` 目录
- 全文搜索目前使用 MySQL LIKE，千万级数据建议迁移到 Elasticsearch
- 分区迁移 `0002` 对生产环境有写锁，需在维护窗口执行

## 环境变量

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `MYSQL_HOST` | `10.7.219.67` | |
| `MYSQL_PORT` | `3306` | |
| `MYSQL_USER` | `paper_user` | |
| `MYSQL_PASSWORD` | 生产环境必改 | |
| `MYSQL_DB` | `yongtai_docs` | |
| `JWT_SECRET_KEY` | 生产环境必改 | |
| `REDIS_URL` | `redis://localhost:6379/0` | |
| `CELERY_BROKER_URL` | `redis://localhost:6379/1` | |
| `CORS_ORIGINS` | `["http://localhost:5173"]` | |
| `UPLOAD_DIR` | `static/uploads` | |
