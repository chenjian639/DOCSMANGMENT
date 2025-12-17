-- 06_advanced_features.sql
-- 包含：
-- 1) 存储过程：批量导入 JSON 数组格式的文书记录
-- 2) 触发器：记录 document 更新操作到 operation_log
-- 3) 视图：每个收藏的文书数量与类型分布（JSON）
-- 4) 全文索引与示例全文搜索查询

USE yongtai_docs;

-- =========================
-- 1) 存储过程：bulk_import_documents(json_docs)
-- 参数：json_docs 为 JSON 数组，每项包含 collection_id,title,content,create_date,source_id,category_id,org_id
-- 示例调用：
-- CALL bulk_import_documents('[{"collection_id":1,"title":"示例","content":"内容","create_date":"2020-01-01","source_id":1,"category_id":1,"org_id":1}]');
-- =========================
DROP PROCEDURE IF EXISTS bulk_import_documents;
DELIMITER $$
CREATE PROCEDURE bulk_import_documents(IN json_docs JSON)
BEGIN
    DECLARE i INT DEFAULT 0;
    DECLARE n INT DEFAULT 0;
    DECLARE inserted_count INT DEFAULT 0;

    SET n = JSON_LENGTH(json_docs);

    WHILE i < n DO
        INSERT INTO document (collection_id, title, content, create_date, source_id, category_id, org_id)
        VALUES (
            CAST(JSON_UNQUOTE(JSON_EXTRACT(json_docs, CONCAT('$[', i, '].collection_id'))) AS UNSIGNED),
            JSON_UNQUOTE(JSON_EXTRACT(json_docs, CONCAT('$[', i, '].title'))),
            JSON_UNQUOTE(JSON_EXTRACT(json_docs, CONCAT('$[', i, '].content'))),
            JSON_UNQUOTE(JSON_EXTRACT(json_docs, CONCAT('$[', i, '].create_date'))),
            CAST(JSON_UNQUOTE(JSON_EXTRACT(json_docs, CONCAT('$[', i, '].source_id'))) AS UNSIGNED),
            CAST(JSON_UNQUOTE(JSON_EXTRACT(json_docs, CONCAT('$[', i, '].category_id'))) AS UNSIGNED),
            CAST(JSON_UNQUOTE(JSON_EXTRACT(json_docs, CONCAT('$[', i, '].org_id'))) AS UNSIGNED)
        );

        SET inserted_count = inserted_count + ROW_COUNT();
        SET i = i + 1;
    END WHILE;

    SELECT inserted_count AS inserted_rows, n AS total_items;
END$$
DELIMITER ;


-- =========================
-- 2) 触发器：在 document 更新后记录到 operation_log
-- 说明：web 应用可在会话中设置用户变量 @current_user_id（如 session 中用户 id），触发器会读取该变量，否则记录 0
-- =========================
DROP TRIGGER IF EXISTS trg_document_after_update;
DELIMITER $$
CREATE TRIGGER trg_document_after_update
AFTER UPDATE ON document
FOR EACH ROW
BEGIN
    INSERT INTO operation_log (document_id, user_id, operation_type, operation_desc)
    VALUES (NEW.document_id, IFNULL(@current_user_id, 0), 'UPDATE', CONCAT('Auto-trigger - Update document ID=', NEW.document_id));
END$$
DELIMITER ;


-- =========================
-- 3) 视图：collection_overview
-- 返回：collection_id, collection_name, total_documents, type_distribution(JSON数组[{category,count},...])
-- =========================
DROP VIEW IF EXISTS collection_overview;
CREATE VIEW collection_overview AS
SELECT
    col.collection_id,
    col.collection_name,
    COUNT(d.document_id) AS total_documents,
    (
        SELECT JSON_ARRAYAGG(JSON_OBJECT('category', ct.category_name, 'count', IFNULL(cnt,0)))
        FROM (
            SELECT c.category_name,
                   (SELECT COUNT(*) FROM document dd WHERE dd.collection_id = col.collection_id AND dd.category_id = c.category_id) AS cnt
            FROM category c
        ) AS ct
    ) AS type_distribution
FROM collection col
LEFT JOIN document d ON col.collection_id = d.collection_id
GROUP BY col.collection_id, col.collection_name;


-- =========================
-- 4) 全文索引与示例全文搜索
-- 为 document.content 与 annotation.note_content 添加 FULLTEXT 索引（若已有则忽略）
-- =========================
-- 注意：不要在此脚本强制修改表结构以保持与 `01_create_tables.sql` 一致。
-- `01_create_tables.sql` 中已经为 `document.content` 与 `annotation.note_content` 定义了 FULLTEXT 索引。
-- 如果你的库中确实缺失索引，请在数据库管理员确认后单独运行对应的 ALTER 语句：
-- ALTER TABLE document ADD FULLTEXT INDEX ft_document_content (content);
-- ALTER TABLE annotation ADD FULLTEXT INDEX ft_annotation_note (note_content);
-- 上述 ALTER 将修改表结构；本文件默认不执行以避免意外更改。

-- 示例全文搜索：
-- SELECT d.document_id, d.title, MATCH(d.content) AGAINST('土地' IN NATURAL LANGUAGE MODE) AS score
-- FROM document d
-- WHERE MATCH(d.content) AGAINST('土地' IN NATURAL LANGUAGE MODE)
-- ORDER BY score DESC;

-- 在注释中搜索关键词：
-- SELECT a.note_id, a.note_content, MATCH(a.note_content) AGAINST('契约' IN NATURAL LANGUAGE MODE) AS score
-- FROM annotation a
-- WHERE MATCH(a.note_content) AGAINST('契约' IN NATURAL LANGUAGE MODE)
-- ORDER BY score DESC;

-- =========================
-- 完成
-- =========================
SELECT 'advanced_features_installed' AS status;
