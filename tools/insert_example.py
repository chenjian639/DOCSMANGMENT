from db import get_connection
from datetime import date
import json


def main():
    db = get_connection()

    # 创建/获取来源
    src_name = "地方志档案"
    row = db.execute_query("SELECT source_id FROM source WHERE source_name=%s", (src_name,))
    if row:
        src_id = row[0]['source_id']
    else:
        conn = db.get_connection(); cur = conn.cursor()
        try:
            cur.execute("INSERT INTO source (source_name) VALUES (%s)", (src_name,))
            conn.commit()
            src_id = cur.lastrowid
        finally:
            cur.close(); conn.close()

    # 创建/获取类别
    cat_name = "契约"
    row = db.execute_query("SELECT category_id FROM category WHERE category_name=%s", (cat_name,))
    if row:
        cat_id = row[0]['category_id']
    else:
        conn = db.get_connection(); cur = conn.cursor()
        try:
            cur.execute("INSERT INTO category (category_name, category_code) VALUES (%s,%s)", (cat_name, "契约"))
            conn.commit()
            cat_id = cur.lastrowid
        finally:
            cur.close(); conn.close()

    # 确保至少有一个 collection（若无则创建）并获取 collection_id
    row = db.execute_query("SELECT collection_id FROM collection ORDER BY create_time DESC LIMIT 1")
    if row:
        collection_id = row[0]['collection_id']
    else:
        conn = db.get_connection(); cur = conn.cursor()
        try:
            cur.execute("INSERT INTO collection (collection_name, create_time) VALUES (%s, NOW())", ("默认收藏",))
            conn.commit()
            collection_id = cur.lastrowid
        finally:
            cur.close(); conn.close()

    # 作者将在插入文书后创建（author 表需要 document_id）

    # 确保保管机构存在（如果 id=1 不存在则创建示例机构）
    org_id = 1
    rorg = db.execute_query("SELECT org_id FROM organization WHERE org_id=%s", (org_id,))
    if not rorg:
        conn = db.get_connection(); cur = conn.cursor()
        try:
            cur.execute("INSERT INTO organization (org_name) VALUES (%s)", ("示例机构",))
            conn.commit()
            org_id = cur.lastrowid
        finally:
            cur.close(); conn.close()

    # 插入文书
    doc = {
        'collection_id': collection_id,
        'title': '示例地契文书',
        'content': '这是一个用于测试的地契文书内容，包含地契关键字。',
        'create_date': date.today().isoformat(),
        'source_id': src_id,
        'category_id': cat_id,
        'org_id': org_id
    }
    try:
        doc_id = db.insert_document(doc)
        # 插入作者并关联（author 表需要 document_id 字段）
        try:
            author_name = "示例作者"
            row = db.execute_query("SELECT author_id FROM author WHERE author_name=%s", (author_name,))
            if row:
                author_id = row[0]['author_id']
            else:
                conn = db.get_connection(); cur = conn.cursor()
                try:
                    cur.execute("INSERT INTO author (document_id, author_name) VALUES (%s, %s)", (doc_id, author_name))
                    conn.commit()
                    author_id = cur.lastrowid
                finally:
                    cur.close(); conn.close()
            # 关联到 document_author（冗余但保持一致）
            try:
                db.add_document_author(doc_id, author_id)
            except Exception:
                pass
        except Exception:
            pass
        output = {'status': 'success', 'doc_id': doc_id, 'source_id': src_id, 'category_id': cat_id}
    except Exception as e:
        output = {'status': 'fail', 'error': str(e)}

    print(json.dumps(output, ensure_ascii=False))


if __name__ == '__main__':
    main()
