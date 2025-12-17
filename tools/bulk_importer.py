"""
tools/bulk_importer.py
简易批量导入脚本：支持 xlsx/csv/json 文件 -> 插入到 staging_documents，优先尝试以 JSON 调用存储过程，否则回退并执行 process_staging.py

用法示例：
  python tools/bulk_importer.py --file sample.xlsx --db-url mysql://user:pass@host:3306/dbname --call-sp

依赖：pandas, mysql-connector-python
"""
import argparse
import os
import sys
import json
from urllib.parse import urlparse

import pandas as pd
import mysql.connector
import subprocess


COLUMN_VARIANTS = {
    'title': ['title', 'name', '标题'],
    'content': ['content', 'body', '内容'],
    'collection_name': ['collection', 'collection_name', 'folder', '收藏'],
    'create_date': ['create_date', 'date', '创建日期'],
    'source_name': ['source', 'source_name', '来源'],
    'category_name': ['category', 'category_name', '类别'],
    'org_name': ['org', 'org_name', '机构'],
    'authors': ['authors', 'author', '作者']
}


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument('--file', '-f', required=True)
    p.add_argument('--db-url')
    p.add_argument('--host', default='127.0.0.1')
    p.add_argument('--port', type=int, default=3306)
    import os
    p.add_argument('--user', default=os.environ.get('MYSQL_USER', 'paper_user'))
    p.add_argument('--password', default=os.environ.get('MYSQL_PASSWORD', ''))
    p.add_argument('--database', default='yongtai_docs')
    p.add_argument('--call-sp', action='store_true')
    p.add_argument('--imported-by', dest='imported_by', default=None, help='username who initiated the import')
    p.add_argument('--imported-userid', dest='imported_userid', type=int, default=None, help='user_id who initiated the import')
    return p.parse_args()


def read_file(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in ('.xlsx', '.xls'):
        return pd.read_excel(path)
    if ext == '.csv':
        return pd.read_csv(path)
    if ext == '.json':
        try:
            return pd.read_json(path)
        except ValueError:
            data = []
            with open(path, 'r', encoding='utf-8') as f:
                for line in f:
                    line=line.strip()
                    if not line:
                        continue
                    data.append(json.loads(line))
            return pd.DataFrame(data)
    raise ValueError('不支持的文件类型: %s' % ext)


def to_staging_df(df):
    cols = ['collection_name','title','content','create_date','source_name','category_name','org_name','authors']
    mapping = {}
    lower_cols = {c.lower(): c for c in df.columns}
    def pick(variants):
        for n in variants:
            if n.lower() in lower_cols:
                return lower_cols[n.lower()]
        return None
    for target, variants in COLUMN_VARIANTS.items():
        mapping[target] = pick(variants)
    out = pd.DataFrame(columns=cols)
    for k in cols:
        src = mapping.get(k)
        if src is not None:
            out[k] = df[src]
        else:
            out[k] = None
    if out['title'].isnull().any() or out['content'].isnull().any():
        missing = out[out['title'].isnull() | out['content'].isnull()].index.tolist()
        raise ValueError('存在缺失 title 或 content 的行: %s' % missing)
    out['create_date'] = pd.to_datetime(out['create_date'], errors='coerce').dt.date
    def authors_to_str(x):
        if pd.isna(x):
            return None
        if isinstance(x, list):
            return ','.join([str(i).strip() for i in x if i])
        return str(x).strip()
    out['authors'] = out['authors'].apply(authors_to_str)
    return out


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


def insert_staging(conn, df):
    cur = conn.cursor()
    sql = ("INSERT INTO staging_documents (collection_name, title, content, create_date, source_name, category_name, org_name, authors)"
           " VALUES (%s,%s,%s,%s,%s,%s,%s,%s)")
    data = []
    for _, r in df.iterrows():
        data.append((
            r['collection_name'] if not pd.isna(r['collection_name']) else None,
            r['title'],
            r['content'],
            r['create_date'].isoformat() if not pd.isna(r['create_date']) else None,
            r['source_name'] if not pd.isna(r['source_name']) else None,
            r['category_name'] if not pd.isna(r['category_name']) else None,
            r['org_name'] if not pd.isna(r['org_name']) else None,
            r['authors'] if not pd.isna(r['authors']) else None,
        ))
    cur.executemany(sql, data)
    conn.commit()
    cur.close()
    return len(data)


def get_existing_categories(conn):
    cur = conn.cursor()
    try:
        cur.execute('SELECT category_name FROM category')
        rows = cur.fetchall()
        names = set([r[0].strip().lower() for r in rows if r and r[0]])
        return names
    except Exception:
        return set()
    finally:
        cur.close()


def ensure_category_exists(conn, name='其他'):
    if not name:
        return
    cur = conn.cursor()
    try:
        cur.execute('SELECT category_id FROM category WHERE category_name=%s', (name,))
        if cur.fetchone():
            return
        cur.execute('INSERT INTO category (category_name, create_time) VALUES (%s, NOW())', (name,))
        conn.commit()
    finally:
        cur.close()


def normalize_categories_df(conn, df):
    existing = get_existing_categories(conn)
    if '其他' not in existing:
        try:
            ensure_category_exists(conn, '其他')
            existing.add('其他')
        except Exception:
            pass
    def map_cat(x):
        if pd.isna(x) or not str(x).strip():
            return '其他'
        s = str(x).strip()
        if s.lower() not in existing:
            return '其他'
        return s
    if 'category_name' in df.columns:
        df['category_name'] = df['category_name'].apply(map_cat)


def insert_documents(conn, df, imported_by=None, imported_userid=None):
    cur = conn.cursor()
    inserted = 0
    for _, r in df.iterrows():
        # collection
        coll_name = r['collection_name'] if not pd.isna(r['collection_name']) and str(r['collection_name']).strip() else '默认收藏'
        cur.execute('SELECT collection_id FROM collection WHERE collection_name=%s', (coll_name,))
        row = cur.fetchone()
        if row:
            coll_id = row[0]
        else:
            # 尝试带/不带 create_time 的插入以兼容不同 schema
            try:
                cur.execute('INSERT INTO collection (collection_name, create_time) VALUES (%s, NOW())', (coll_name,))
                coll_id = cur.lastrowid
            except Exception:
                try:
                    cur.execute('INSERT INTO collection (collection_name) VALUES (%s)', (coll_name,))
                    coll_id = cur.lastrowid
                except Exception:
                    # 回退：尝试根据名称查询（某些 DB 会在触发器里创建）或取任意已有 collection
                    try:
                        cur.execute('SELECT collection_id FROM collection WHERE collection_name=%s', (coll_name,))
                        rr = cur.fetchone()
                        coll_id = rr[0] if rr else None
                    except Exception:
                        coll_id = None
                    if not coll_id:
                        cur.execute('SELECT collection_id FROM collection LIMIT 1')
                        rr = cur.fetchone()
                        coll_id = rr[0] if rr else None
            # 若仍无可用 collection_id，抛出错误以便上层回退
        if not coll_id:
            raise ValueError('无法确定 collection_id，目标数据库可能要求额外字段或无可用收藏')

        # source
        src_id = None
        src_name = r['source_name'] if not pd.isna(r['source_name']) and str(r['source_name']).strip() else None
        if src_name:
            cur.execute('SELECT source_id FROM source WHERE source_name=%s', (src_name,))
            row = cur.fetchone()
            if row:
                src_id = row[0]
            else:
                try:
                    cur.execute('INSERT INTO source (source_name) VALUES (%s)', (src_name,))
                    src_id = cur.lastrowid
                except Exception:
                    # 回退到查询已存在的同名 source
                    try:
                        cur.execute('SELECT source_id FROM source WHERE source_name=%s', (src_name,))
                        rr = cur.fetchone()
                        src_id = rr[0] if rr else None
                    except Exception:
                        src_id = None

        # category
        cat_id = None
        cat_name = r['category_name'] if not pd.isna(r['category_name']) and str(r['category_name']).strip() else None
        if cat_name:
            cur.execute('SELECT category_id FROM category WHERE category_name=%s', (cat_name,))
            row = cur.fetchone()
            if row:
                cat_id = row[0]
            else:
                code = 'imp_%d' % (inserted + 1)
                try:
                    cur.execute('INSERT INTO category (category_name, category_code, create_time) VALUES (%s,%s,NOW())', (cat_name, code))
                    cat_id = cur.lastrowid
                except Exception:
                    try:
                        cur.execute('INSERT INTO category (category_name, category_code) VALUES (%s,%s)', (cat_name, code))
                        cat_id = cur.lastrowid
                    except Exception:
                        # 回退到查询现有类别
                        try:
                            cur.execute('SELECT category_id FROM category WHERE category_name=%s', (cat_name,))
                            rr = cur.fetchone()
                            cat_id = rr[0] if rr else None
                        except Exception:
                            cat_id = None

        # organization
        org_id = None
        org_name = r['org_name'] if not pd.isna(r['org_name']) and str(r['org_name']).strip() else None
        if org_name:
            cur.execute('SELECT org_id FROM organization WHERE org_name=%s', (org_name,))
            row = cur.fetchone()
            if row:
                org_id = row[0]
            else:
                try:
                    cur.execute('INSERT INTO organization (org_name) VALUES (%s)', (org_name,))
                    org_id = cur.lastrowid
                except Exception:
                    try:
                        cur.execute('SELECT org_id FROM organization WHERE org_name=%s', (org_name,))
                        rr = cur.fetchone()
                        org_id = rr[0] if rr else None
                    except Exception:
                        org_id = None

        # document
        title = r['title']
        content = r['content']
        create_date = r['create_date'].isoformat() if not pd.isna(r['create_date']) else None
        cur.execute(
            'INSERT INTO document (collection_id, title, content, create_date, source_id, category_id, org_id) VALUES (%s,%s,%s,%s,%s,%s,%s)',
            (coll_id, title, content, create_date, src_id, cat_id, org_id)
        )
        doc_id = cur.lastrowid

        # authors: 当前 DB 只有 `author` 表（含 document_id FK），不使用 document_author 交叉表
        if 'authors' in r and r['authors'] and str(r['authors']).strip():
            for a in str(r['authors']).split(','):
                name = a.strip()
                if not name:
                    continue
                # 优先按 (author_name, document_id) 查询以兼容当前 schema
                try:
                    cur.execute('SELECT author_id FROM author WHERE author_name=%s AND document_id=%s', (name, doc_id))
                    row = cur.fetchone()
                    if row:
                        aid = row[0]
                    else:
                        # 插入时同时写入 document_id 字段（当前表要求 NOT NULL）
                        try:
                            cur.execute('INSERT INTO author (document_id, author_name) VALUES (%s, %s)', (doc_id, name))
                            aid = cur.lastrowid
                        except Exception:
                            # 退一步，尝试只按 author_name 插入（兼容不同 schema）
                            try:
                                cur.execute('INSERT INTO author (author_name) VALUES (%s)', (name,))
                                aid = cur.lastrowid
                                # 若插入成功但表无 document_id，可尝试更新关联（若 schema 支持）
                                try:
                                    cur.execute('UPDATE author SET document_id=%s WHERE author_id=%s', (doc_id, aid))
                                except Exception:
                                    pass
                            except Exception:
                                aid = None
                except Exception:
                    # 查询/插入失败时忽略该作者
                    aid = None

        conn.commit()
        inserted += 1

        # 写入操作日志（尽量记录 username/user_id；日志写入失败不影响主流程）
        try:
            op_desc = f"批量导入文书: {title}"
            cur.execute(
                'INSERT INTO operation_log (document_id, user_id, operation_type, operation_desc, title, username) VALUES (%s,%s,%s,%s,%s,%s)',
                (doc_id, imported_userid, 'IMPORT', op_desc, title, imported_by)
            )
            conn.commit()
        except Exception:
            pass

    cur.close()
    return inserted


def call_sp_with_json(conn, records):
    cur = conn.cursor()
    try:
        json_docs = json.dumps(records, ensure_ascii=False)
        cur.execute('CALL bulk_import_documents(%s)', (json_docs,))
        conn.commit()
    finally:
        cur.close()


def main():
    args = parse_args()
    if args.db_url:
        conn = get_conn_from_url(args.db_url)
    else:
        conn = mysql.connector.connect(host=args.host, port=args.port, user=args.user, password=args.password, database=args.database)
    df_raw = read_file(args.file)
    df = to_staging_df(df_raw)
    try:
        normalize_categories_df(conn, df)
    except Exception:
        pass

    if args.call_sp:
        try:
            records = df.to_dict(orient='records')
            import datetime as _dt
            norm_records = []
            for r in records:
                nr = {}
                for k, v in r.items():
                    if v is None or (isinstance(v, float) and pd.isna(v)):
                        nr[k] = None
                        continue
                    if isinstance(v, (_dt.date, _dt.datetime)):
                        try:
                            nr[k] = v.isoformat()
                        except Exception:
                            nr[k] = str(v)
                    else:
                        nr[k] = v
                if not nr.get('collection_name'):
                    nr['collection_name'] = '默认收藏'
                norm_records.append(nr)
            print('Calling bulk_import_documents(json) with', len(norm_records), 'records')
            call_sp_with_json(conn, norm_records)
            print('Stored procedure executed with JSON payload.')
            conn.close()
            return
        except Exception as e:
            print('Calling SP with JSON failed, falling back to direct insert into document table:', e)
            try:
                try:
                    normalize_categories_df(conn, df)
                except Exception:
                    pass
                inserted = insert_documents(conn, df, imported_by=args.imported_by, imported_userid=args.imported_userid)
                print('Inserted rows into document table (fallback):', inserted)
                conn.close()
                return
            except Exception as e2:
                print('Fallback direct insert also failed:', e2)

    # 默认直接插入到 document 表（不再使用 staging）
    inserted = insert_documents(conn, df, imported_by=args.imported_by, imported_userid=args.imported_userid)
    print('Inserted rows into document table:', inserted)
    if args.call_sp:
        print('Calling bulk_import_documents()...')
        try:
            cur = conn.cursor()
            cur.execute('CALL bulk_import_documents()')
            conn.commit()
            cur.close()
            print('Stored procedure executed.')
        except Exception as e:
            print('Calling no-arg SP failed:', e)
    conn.close()


if __name__ == '__main__':
    main()
