USE yongtai_docs;

-- =====================================================
-- 1. 查询某一【文书类型】的所有文书（如：土地契约）
-- =====================================================
SELECT
    d.document_id,
    d.title,
    d.create_date,
    c.category_name
FROM document d
JOIN category c ON d.category_id = c.category_id
WHERE c.category_name = '土地契约'
  AND d.status = 1;


-- =====================================================
-- 2. 查询某一【作者】的所有文书
-- =====================================================
SELECT
    d.document_id,
    d.title,
    d.create_date,
    a.author_name
FROM document d
JOIN document_author da ON d.document_id = da.document_id
JOIN author a ON da.author_id = a.author_id
WHERE a.author_name = '林某'
  AND d.status = 1;


-- =====================================================
-- 3. 查询【正文内容】包含关键词的文书
-- （如：关键词 = 土地）
-- =====================================================
SELECT
    document_id,
    title,
    create_date
FROM document
WHERE content LIKE '%土地%'
  AND status = 1;


-- =====================================================
-- 4. 查询某个【收藏】下的所有文书
-- （如：永泰文书）
-- =====================================================
SELECT
    d.document_id,
    d.title,
    d.create_date,
    col.collection_name
FROM document d
JOIN collection col ON d.collection_id = col.collection_id
WHERE col.collection_name = '永泰文书'
  AND d.status = 1;


-- =====================================================
-- 5. 统计【每种类型】文书数量
-- =====================================================
SELECT
    c.category_name,
    COUNT(d.document_id) AS document_count
FROM category c
LEFT JOIN document d ON c.category_id = d.category_id
GROUP BY c.category_name;


-- =====================================================
-- 6. 查询【最近添加的注释】（最近5条）
-- =====================================================
SELECT
    a.note_id,
    d.title AS document_title,
    a.note_content,
    a.created_at
FROM annotation a
JOIN document d ON a.document_id = d.document_id
ORDER BY a.created_at DESC
LIMIT 5;
