"""
tools/process_staging.py
简单处理 staging_documents，将未导入的行应用到主表（collection/source/category/org/document/author），并标记已导入。

用法示例： python tools/process_staging.py --db-url mysql://user:pass@host/db
"""
import argparse
import mysql.connector
from urllib.parse import urlparse


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument('--db-url')
    p.add_argument('--host', default='127.0.0.1')
    p.add_argument('--port', type=int, default=3306)
    import os
    p.add_argument('--user', default=os.environ.get('MYSQL_USER', 'paper_user'))
    p.add_argument('--password', default=os.environ.get('MYSQL_PASSWORD', ''))
    p.add_argument('--database', default='yongtai_docs')
    return p.parse_args()


def get_conn_from_url(db_url):
    parsed = urlparse(db_url)
    if parsed.scheme != 'mysql':
        raise ValueError('db-url 必须以 mysql:// 开始')
    user = parsed.username
    password = parsed.password or ''
    host = parsed.hostname or '127.0.0.1'
    port = parsed.port or 3306
    db = parsed.path.lstrip('/')
    return mysql.connector.connect(user=user, password=password, host=host, port=port, database=db)


def main():
    args = parse_args()
    if args.db_url:
        conn = get_conn_from_url(args.db_url)
    else:
        conn = mysql.connector.connect(host=args.host, port=args.port, user=args.user, password=args.password, database=args.database)

    cur = conn.cursor(dictionary=True)
    cur.execute('SELECT * FROM staging_documents WHERE imported=0 ORDER BY staging_id')
    rows = cur.fetchall()
    if not rows:
        print('No staging rows to process')
        cur.close()
        conn.close()
        return

    for r in rows:
        sid = r['staging_id']
        coll = r.get('collection_name')
        title = r.get('title')
        content = r.get('content')
        create_date = r.get('create_date')
        source = r.get('source_name')
        category = r.get('category_name') or '其他'
        org = r.get('org_name')
        authors = r.get('authors')

        # collection
        collection_id = None
        if coll:
            cur2 = conn.cursor()
            cur2.execute('SELECT collection_id FROM collection WHERE collection_name=%s LIMIT 1', (coll,))
            rr = cur2.fetchone()
            if rr:
                collection_id = rr[0]
            else:
                cur2.execute('INSERT INTO collection (collection_name, create_time) VALUES (%s, NOW())', (coll,))
                collection_id = cur2.lastrowid
            cur2.close()

        # source
        source_id = None
        if source:
            cur2 = conn.cursor()
            cur2.execute('SELECT source_id FROM source WHERE source_name=%s LIMIT 1', (source,))
            rr = cur2.fetchone()
            if rr:
                source_id = rr[0]
            else:
                cur2.execute('INSERT INTO source (source_name) VALUES (%s)', (source,))
                source_id = cur2.lastrowid
            cur2.close()

        # category (map unknown to '其他')
        cur2 = conn.cursor()
        cur2.execute('SELECT category_id FROM category WHERE category_name=%s LIMIT 1', (category,))
        rr = cur2.fetchone()
        if rr:
            category_id = rr[0]
        else:
            cur2.execute('INSERT INTO category (category_name, create_time) VALUES (%s, NOW())', (category,))
            category_id = cur2.lastrowid
        cur2.close()

        # org
        org_id = None
        if org:
            cur2 = conn.cursor()
            cur2.execute('SELECT org_id FROM organization WHERE org_name=%s LIMIT 1', (org,))
            rr = cur2.fetchone()
            if rr:
                org_id = rr[0]
            else:
                cur2.execute('INSERT INTO organization (org_name) VALUES (%s)', (org,))
                org_id = cur2.lastrowid
            cur2.close()

        # insert document
        cur2 = conn.cursor()
        cur2.execute('INSERT INTO document (collection_id, title, content, create_date, source_id, category_id, org_id) VALUES (%s,%s,%s,%s,%s,%s,%s)', (collection_id, title, content, create_date, source_id, category_id, org_id))
        doc_id = cur2.lastrowid

        # authors
        if authors:
            parts = [p.strip() for p in (authors.split(',') if isinstance(authors, str) else []) if p.strip()]
            for p in parts:
                try:
                    cur2.execute('INSERT INTO author (document_id, author_name) VALUES (%s,%s)', (doc_id, p))
                except Exception:
                    pass

        cur2.execute('UPDATE staging_documents SET imported=1 WHERE staging_id=%s', (sid,))
        conn.commit()
        print(f'Imported staging_id={sid} -> document_id={doc_id}')

    cur.close()
    conn.close()


if __name__ == '__main__':
    main()
