# 改进日志

> 项目：永泰文书管理系统  
> 目标：千万级数据可扩展性 + 数据一致性 + 高并发（万级 QPS/TPS）  
> 日期：2026-07-04

---

## 一、数据库变更

```sql
-- 1. document 表增加乐观锁版本列
ALTER TABLE document ADD COLUMN version INT DEFAULT 0 NOT NULL AFTER status;

-- 2. 评论系统 — Append-Only 表，雪花 ID 主键（无自增瓶颈）
CREATE TABLE comment_log (
    comment_id   BIGINT NOT NULL PRIMARY KEY,
    document_id  INT NOT NULL,
    user_id      INT DEFAULT NULL,
    content      MEDIUMTEXT NOT NULL,
    created_at   DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_comment_doc_time (document_id, created_at),
    FOREIGN KEY (document_id) REFERENCES document(document_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 3. 统计快照表
CREATE TABLE stats_snapshot (
    snapshot_id    BIGINT NOT NULL PRIMARY KEY,
    snapshot_type  VARCHAR(50) NOT NULL,
    collection_id  INT DEFAULT NULL,
    category_id    INT DEFAULT NULL,
    snapshot_data  TEXT NOT NULL,
    computed_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_snapshot_type_time (snapshot_type, computed_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 4. Keyset 分页复合索引
CREATE INDEX idx_document_status_time_id ON document (status, create_time, document_id);

-- 5. 扩展字段容量
ALTER TABLE comment_log MODIFY COLUMN content MEDIUMTEXT NOT NULL;
ALTER TABLE annotation MODIFY COLUMN note_content TEXT;
```

---

## 二、后端改动

### 新建文件（8 个）

| 文件 | 说明 |
|------|------|
| `backend/app/core/snowflake.py` | 雪花 ID 生成器：41bit 毫秒时间戳 + 10bit worker + 12bit 序列号。epoch=2025-01-01，单机 ~409 万/秒，支持 69 年 |
| `backend/app/core/transaction.py` | `get_transactional_db` 依赖注入：自动 commit on success / rollback on exception |
| `backend/app/models/comment_log.py` | CommentLog 模型：MEDIUMTEXT content, BIGINT PK（雪花 ID，无自增） |
| `backend/app/models/stats_snapshot.py` | StatsSnapshot 模型：预聚合统计快照 |
| `backend/app/schemas/comment.py` | CommentCreate（单条）、CommentBatchCreate（批量 ≤500）、CommentResponse |
| `backend/app/services/comment_service.py` | CommentService：create_comment（雪花 ID 单条）、batch_create_comments（bulk insert）、list_comments |
| `backend/app/api/v1/comments.py` | 评论 REST API：GET /documents/{id}/comments、POST 单条、POST /batch |
| `backend/app/tasks/stats_tasks.py` | Celery 定时任务：每小时计算统计 → stats_snapshot + Redis 缓存 |

### 修改文件（12 个）

| 文件 | 改动 |
|------|------|
| `backend/app/config.py` | pool_size 20→50, max_overflow 40→100, 新增 snowflake_worker_id |
| `backend/app/database.py` | pool_recycle 3600→1800, 新增 pool_timeout=30 |
| `backend/app/models/__init__.py` | 注册 CommentLog、StatsSnapshot |
| `backend/app/models/document.py` | 新增 `version` 列；content 类型 `Text`→`MEDIUMTEXT` |
| `backend/app/repositories/document_repo.py` | **乐观锁**：update() 校验 version；**雪花 ID**：create() 用 snowflake.next_id()；**Keyset 分页**：复合 cursor `create_time\|document_id`，移除所有 OFFSET；count 与查询分离避免 only_full_group_by |
| `backend/app/schemas/document.py` | DocumentUpdate 加 `version: int`（必填），DocumentResponse 加 `version` |
| `backend/app/services/document_service.py` | update_document 接收 version 参数；create/update/delete 后 `_invalidate_doc_cache()`；next_cursor 复合格式 |
| `backend/app/services/stats_service.py` | get_overview 优先读 Redis → stats_snapshot → 实时查询 |
| `backend/app/core/cache.py` | 新增 `cache_get_or_set`（穿透保护：缓存 NULL 60s）、`cache_get_or_set_with_lock`（击穿保护：SETNX 锁） |
| `backend/app/main.py` | slowapi 全局限流 200/min + RateLimitExceeded 处理器 |
| `backend/app/api/v1/documents.py` | 写路由改用 `get_transactional_db`，删除手动 `db.commit()`，传 version |
| `backend/app/api/v1/annotations.py` | 写路由改用 `get_transactional_db`，删除手动 `db.commit()` |
| `backend/app/api/v1/__init__.py` | 注册 comments 路由 |
| `backend/requirements.txt` | 新增 `werkzeug==3.0.4`, `slowapi==0.1.9` |

---

## 三、前端改动

### 新建文件（4 个）

| 文件 | 说明 |
|------|------|
| `frontend/src/types/comment.ts` | CommentItem、CommentCreateData TS 类型 |
| `frontend/src/api/comments.ts` | listComments、createComment、batchCreateComments API |
| `frontend/src/utils/commentQueue.ts` | 评论批量收集器（1 秒窗口，按文档 ID 合并 → 单次批量 POST） |
| `frontend/src/utils/batchQueue.ts` | 文书更新批量收集器（2 秒窗口，串行处理乐观锁冲突） |

### 修改文件（5 个）

| 文件 | 改动 |
|------|------|
| `frontend/src/types/document.ts` | DocumentItem/DocumentDetail/DocumentUpdateData 加 `version` |
| `frontend/src/pages/documents/DocumentForm.vue` | 编辑时捕获并发送 `version`；content 上限 50000→1000000 |
| `frontend/src/pages/documents/DocumentDetail.vue` | 新增评论区：输入框（maxlength 50000）+ 批量提交 + 评论列表；Ctrl+Enter 快捷提交 |
| `frontend/src/api/client.ts` | 409 Conflict → 「数据已被他人修改，请刷新后重试」 |
| `frontend/tsconfig.node.json` | 新增 `composite: true`, `types: ["node"]` |
| `frontend/vite.config.ts` | `__dirname` → `import.meta.url`（ESM 兼容） |

---

## 四、架构改进对照

| 维度 | 改前 | 改后 |
|------|------|------|
| **全文搜索** | `LIKE '%keyword%'` | 仍为 LIKE（建议后续接 Elasticsearch） |
| **深分页** | OFFSET + cursor 回退 | 纯复合 Keyset cursor，O(1) |
| **主键生成** | MySQL AUTO_INCREMENT | 雪花 ID（应用层生成，无锁） |
| **并发写同一行** | 无保护 → 丢失更新 | 乐观锁 version 校验 → 409 Conflict |
| **事务管理** | 路由层手动 commit，文档和日志可能不同步 | 统一 `get_transactional_db` 依赖，原子提交 |
| **高并发评论** | 不存在 | 前端 1 秒批量 + 后端 bulk INSERT + 雪花 ID |
| **统计查询** | 每次实时 COUNT(*) + GROUP BY | 优先读 Redis/snapshot，每小时预聚合 |
| **缓存** | 模块存在但未使用 | 穿透保护 + 击穿保护 + 文书详情缓存 + 统计缓存 |
| **限流** | 无 | 全局限流 200/min（slowapi） |
| **连接池** | pool=20, overflow=40, recycle=3600 | pool=50, overflow=100, recycle=1800, timeout=30 |
| **容量** | content=Text(65KB), note=varchar(500) | content=MEDIUMTEXT(16MB), note=TEXT(65KB) |

## 五、性能上限估算

| 场景 | 改前 | 改后 |
|------|------|------|
| 读 QPS（同一条文档） | ~200（DB 直读） | ~10,000（多级缓存预估） |
| 写 TPS（同一条文档） | ~200（行锁） | ~200（物理极限，批量合并后等效万级） |
| 写 TPS（不同文档） | ~500 | ~5,000+（雪花 ID + 连接池） |
| 评论写入（万条/秒） | N/A | ✅ 前端 1 秒批量 → 1 次 SQL |
| 深分页（第 100 万条） | ~5s（OFFSET） | ~5ms（Keyset cursor） |
