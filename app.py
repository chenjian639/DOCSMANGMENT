
# app.py
from flask import Flask, render_template, request, redirect, session, url_for, flash, jsonify
from db import get_connection, shutdown
import mysql.connector
import os
import tempfile
import subprocess
import sys
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = 'yongtai_docs_secret_key'

# 若未在其他地方定义，提供一个安全的类别类型默认列表以供下拉使用
ALLOWED_TYPES = [
    '信函',
    '医药',
    '契约',
    '宗教',
    '家礼',
    '家谱',
    '戏剧',
    '教育考试',
    '日用类书与工具书',
    '行政',
    '诉讼',
    '账本',
    '赋役',
    '其他'
]

# 延迟创建数据库连接，避免在导入时因 DB 不可用导致程序崩溃
_db = None
def get_db():
    global _db
    if _db is None:
        try:
            _db = get_connection()
        except Exception as e:
            app.logger.error(f"无法建立数据库连接: {e}")
            _db = None
    return _db

# =========================
    db.execute_query('DELETE FROM annotation WHERE note_id=%s', (annotation_id,), commit=True)
# =========================
# 首页路由已在文件后面定义（包含登录检查），因此此处移除重复定义以避免冲突

# =========================
# 添加文书 - 使用统一模板
# =========================
@app.route('/add_document', methods=['GET', 'POST'])
def add_document():
    db = get_db()
    if request.method == 'POST':
        try:
            org_name = request.form.get('org_id', '').strip()
            org_address = request.form.get('org_address', '').strip() or None
            org_phone = request.form.get('org_phone', '').strip() or None
            org_id = None
            if org_name:
                # 使用 ensure_org：若不存在则创建，若存在则更新地址/电话（若提供）
                try:
                    org_id = db.ensure_org(org_name, org_address=org_address, phone=org_phone)
                except Exception:
                    org_id = None
            print(f"[DEBUG] 机构名称: {org_name}, 获取/新建 org_id: {org_id}")
            if org_id:
                try:
                    org_id = int(org_id)
                except Exception:
                    pass
            
            # 文书类别由下面统一处理（按名称或 id 查找/创建）

            # 处理收藏：始终按名称处理（不再把输入当作 id）
            collection_raw = request.form.get('collection', '').strip()
            collection_id_val = None
            if collection_raw:
                try:
                    existing = db.execute_query('SELECT collection_id FROM collection WHERE collection_name=%s', (collection_raw,)) if db else None
                    if existing and len(existing) > 0:
                        collection_id_val = existing[0]['collection_id']
                    else:
                        conn = db.get_connection()
                        cursor = conn.cursor()
                        try:
                            cursor.execute('INSERT INTO collection (collection_name, create_time) VALUES (%s, NOW())', (collection_raw,))
                            conn.commit()
                            collection_id_val = cursor.lastrowid
                        finally:
                            cursor.close()
                            conn.close()
                except Exception:
                    collection_id_val = None
            # 如果用户未提供收藏，则确保存在一个默认收藏 '未分类'（表结构要求 collection_id NOT NULL）
            if not collection_id_val:
                try:
                    default = db.execute_query('SELECT collection_id FROM collection WHERE collection_name=%s', ('未分类',))
                    if default and len(default) > 0:
                        collection_id_val = default[0]['collection_id']
                    else:
                        conn = db.get_connection()
                        cursor = conn.cursor()
                        try:
                            cursor.execute('INSERT INTO collection (collection_name, create_time) VALUES (%s, NOW())', ('未分类',))
                            conn.commit()
                            collection_id_val = cursor.lastrowid
                        finally:
                            cursor.close()
                            conn.close()
                except Exception:
                    collection_id_val = None

            data = {
                'title': request.form['title'].strip(),
                'content': request.form['content'].strip(),
                'create_date': request.form['create_date'],
                'org_id': org_id
            }
            
            if collection_id_val:
                data['collection_id'] = int(collection_id_val)
                
            # 处理来源（source）：始终按名称处理（不再把输入当作 id）
            source_raw = request.form.get('source', '').strip()
            if source_raw:
                try:
                    existing = db.execute_query('SELECT source_id FROM source WHERE source_name=%s', (source_raw,))
                    if existing and len(existing) > 0:
                        data['source_id'] = existing[0]['source_id']
                    else:
                        conn = db.get_connection()
                        cursor = conn.cursor()
                        try:
                            cursor.execute('INSERT INTO source (source_name) VALUES (%s)', (source_raw,))
                            conn.commit()
                            data['source_id'] = cursor.lastrowid
                        finally:
                            cursor.close()
                            conn.close()
                except Exception:
                    pass
                            
            # 处理类别：支持下拉传回的名称或 id，若名称在 DB 中不存在则创建
            cat_id_raw = request.form.get('category_id', '').strip()
            if cat_id_raw:
                try:
                    # 首先尝试作为数字 id
                    data['category_id'] = int(cat_id_raw)
                except Exception:
                    # 作为名称查找或创建
                    try:
                        existing = db.execute_query('SELECT category_id FROM category WHERE category_name=%s', (cat_id_raw,))
                        if existing:
                            data['category_id'] = existing[0]['category_id']
                        else:
                            conn = db.get_connection()
                            cursor = conn.cursor()
                            try:
                                code = 'auto_%s' % (cat_id_raw[:6])
                                cursor.execute('INSERT INTO category (category_name, category_code, create_time) VALUES (%s,%s,NOW())', (cat_id_raw, code))
                                conn.commit()
                                data['category_id'] = cursor.lastrowid
                            finally:
                                cursor.close()
                                conn.close()
                    except Exception:
                        pass

            if not db:
                return jsonify({'status': 'fail', 'msg': '数据库连接不可用'})

            # 清理 data：避免将空字符串插入到 INT 列导致 FK 约束问题
            for k in list(data.keys()):
                if data[k] is None or (isinstance(data[k], str) and data[k].strip() == ''):
                    del data[k]
            # 确保 id 字段为整数
            for k in list(data.keys()):
                if k.endswith('_id') and k in data:
                    try:
                        data[k] = int(data[k])
                    except Exception:
                        del data[k]

            doc_id = db.insert_document(data)

            # 处理图片：优先接受上传文件，其次接受 image_url 文本
            saved_image_url = None
            if 'image_file' in request.files:
                f = request.files['image_file']
                if f and f.filename:
                    uploads_dir = os.path.join(os.getcwd(), 'static', 'uploads')
                    os.makedirs(uploads_dir, exist_ok=True)
                    filename = secure_filename(f.filename)
                    import time
                    filename = f"{int(time.time())}_{filename}"
                    dest = os.path.join(uploads_dir, filename)
                    f.save(dest)
                    saved_image_url = f"/static/uploads/{filename}"

            # 不再回退到手工填写的 image_url，仅接受上传文件作为图片来源

            image_desc = request.form.get('image_desc', '').strip()
            if saved_image_url:
                try:
                    db.insert_image({'document_id': doc_id, 'image_url': saved_image_url, 'image_desc': image_desc})
                except Exception:
                    app.logger.warning('无法插入 image 记录')

            user_id = session.get('user_id')
            if user_id:
                title = data.get('title', '')
                username = session.get('username') or None
                db.insert_operation_log(
                    document_id=doc_id,
                    user_id=user_id,
                    operation_type='ADD',
                    operation_desc='新增文书',
                    title=title,
                    username=username
                )

            return jsonify({'status': 'success', 'doc_id': doc_id})
        except Exception as e:
            print(f"[ERROR] 添加文书失败: {e}")
            return jsonify({'status': 'fail', 'msg': str(e)})

    else:
        if not db:
            collections = []
            sources = []
            categories = []
            organizations = []
        else:
            collections = db.fetch_collections()
            sources = db.execute_query("SELECT * FROM source")
            # 构建固定下拉：保证显示 ALLOWED_TYPES，若在 DB 中存在则附带 category_id
            categories = []
            for t in ALLOWED_TYPES:
                row = db.execute_query('SELECT category_id FROM category WHERE category_name=%s', (t,))
                if row:
                    categories.append({'category_id': row[0]['category_id'], 'category_name': t})
                else:
                    categories.append({'category_id': None, 'category_name': t})
            organizations = db.execute_query("SELECT * FROM organization")

        # 使用统一模板
        return render_template(
            'document_form.html',  # 改为使用统一模板
            is_edit=False,  # 标记为新增模式
            collections=collections,
            sources=sources,
            categories=categories,
            organizations=organizations,
            # 新增模式下需要空的文档对象
            document={
                'title': '',
                'content': '',
                'create_date': '',
                'org_id': '',
                'document_id': 0  # 添加一个虚拟的 document_id
            },
            collection_value='',
            source_value='',
            org_address_value='',
            org_phone_value='',
            image_value='',
            image_desc_value=''
        )


@app.route('/bulk_import', methods=['GET', 'POST'])
def bulk_import():
    db = get_db()
    if request.method == 'GET':
        return render_template('bulk_import.html')

    # POST: 处理上传文件并调用 tools/bulk_importer.py
    if 'file' not in request.files:
        return jsonify({'status': 'fail', 'msg': '未提供文件'}), 400
    f = request.files['file']
    if f.filename == '':
        return jsonify({'status': 'fail', 'msg': '文件名为空'}), 400

    # 保存到临时文件
    suffix = os.path.splitext(f.filename)[1]
    tmpdir = tempfile.gettempdir()
    tmp_path = os.path.join(tmpdir, f"bulk_upload_{int(os.times().system)}{suffix}")
    f.save(tmp_path)

    # 构建 db-url 从环境变量读取优先
    host = os.environ.get('MYSQL_HOST', '10.7.219.67')
    port = os.environ.get('MYSQL_PORT', '3306')
    user = os.environ.get('MYSQL_USER', 'paper_user')
    password = os.environ.get('MYSQL_PASSWORD', 'UserPassword123!')
    database = os.environ.get('MYSQL_DB', 'yongtai_docs')
    db_url = f"mysql://{user}:{password}@{host}:{port}/{database}"

    # 使用 --call-sp 参数优先尝试存储过程导入，失败时回退到应用层处理
    cmd = [sys.executable, os.path.join(os.getcwd(), 'tools', 'bulk_importer.py'), '--file', tmp_path, '--db-url', db_url, '--call-sp']
    # 若有登录用户，传递用户名与 user_id 给导入脚本以便写入操作日志
    username = session.get('username')
    userid = session.get('user_id')
    if username:
        cmd.extend(['--imported-by', username])
    if userid:
        cmd.extend(['--imported-userid', str(userid)])
    proc = None
    try:
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=300, text=True)
        out = (proc.stdout or '') + '\n' + (proc.stderr or '')
        # 清理临时文件
        try:
            os.remove(tmp_path)
        except Exception:
            pass
        if proc.returncode != 0:
            app.logger.error('bulk_import failed: returncode=%s, output=%s', proc.returncode, out)
            return jsonify({'status': 'fail', 'returncode': proc.returncode, 'output': out}), 500
        return jsonify({'status': 'success', 'output': out})
    except subprocess.TimeoutExpired as e:
        # 超时也要清理临时文件
        try:
            os.remove(tmp_path)
        except Exception:
            pass
        app.logger.error('bulk_import timeout: %s', e)
        return jsonify({'status': 'fail', 'msg': 'import timed out', 'details': str(e)}), 500
    except Exception as e:
        try:
            os.remove(tmp_path)
        except Exception:
            pass
        app.logger.exception('bulk_import unexpected error')
        return jsonify({'status': 'fail', 'msg': str(e)}), 500


# =========================
# 编辑文书 - 使用统一模板
# =========================
@app.route('/edit_document/<int:document_id>', methods=['GET', 'POST'])
def edit_document(document_id):
    db = get_db()
    if request.method == 'POST':
        try:
            org_name = request.form.get('org_id', '').strip()
            org_address = request.form.get('org_address', '').strip() or None
            org_phone = request.form.get('org_phone', '').strip() or None
            org_id = None
            if org_name:
                try:
                    org_id = db.ensure_org(org_name, org_address=org_address, phone=org_phone)
                except Exception:
                    org_id = None
            print(f"[DEBUG] 机构名称: {org_name}, 获取/新建 org_id: {org_id}")
            if not org_id:
                # 机构可以为空，根据用户要求允许为空
                org_id = None
            else:
                org_id = int(org_id)
            
            # 处理收藏：始终按名称处理（不再把输入当作 id）
            collection_raw = request.form.get('collection', '').strip()
            collection_id_val = None
            if collection_raw:
                try:
                    existing = db.execute_query('SELECT collection_id FROM collection WHERE collection_name=%s', (collection_raw,)) if db else None
                    if existing and len(existing) > 0:
                        collection_id_val = existing[0]['collection_id']
                    else:
                        conn = db.get_connection()
                        cursor = conn.cursor()
                        try:
                            cursor.execute('INSERT INTO collection (collection_name, create_time) VALUES (%s, NOW())', (collection_raw,))
                            conn.commit()
                            collection_id_val = cursor.lastrowid
                        finally:
                            cursor.close()
                            conn.close()
                except Exception:
                    collection_id_val = None

            data = {
                'title': request.form.get('title', '').strip(),
                'content': request.form.get('content', '').strip(),
                'create_date': request.form.get('create_date', '').strip(),
                'org_id': org_id
            }
            
            if collection_id_val:
                data['collection_id'] = int(collection_id_val)
                
            # 处理来源（source）：始终按名称处理（不再把输入当作 id）
            source_raw = request.form.get('source', '').strip()
            if source_raw:
                try:
                    existing = db.execute_query('SELECT source_id FROM source WHERE source_name=%s', (source_raw,)) if db else None
                    if existing and len(existing) > 0:
                        data['source_id'] = existing[0]['source_id']
                    else:
                        conn = db.get_connection()
                        cursor = conn.cursor()
                        try:
                            cursor.execute('INSERT INTO source (source_name) VALUES (%s)', (source_raw,))
                            conn.commit()
                            data['source_id'] = cursor.lastrowid
                        finally:
                            cursor.close()
                            conn.close()
                except Exception:
                    pass
                            
            # 处理类别：支持下拉传回的名称或 id，若名称在 DB 中不存在则创建
            cat_id_raw = request.form.get('category_id', '').strip()
            if cat_id_raw:
                try:
                    data['category_id'] = int(cat_id_raw)
                except Exception:
                    try:
                        existing = db.execute_query('SELECT category_id FROM category WHERE category_name=%s', (cat_id_raw,))
                        if existing:
                            data['category_id'] = existing[0]['category_id']
                        else:
                            conn = db.get_connection()
                            cursor = conn.cursor()
                            try:
                                code = 'auto_%s' % (cat_id_raw[:6])
                                cursor.execute('INSERT INTO category (category_name, category_code, create_time) VALUES (%s,%s,NOW())', (cat_id_raw, code))
                                conn.commit()
                                data['category_id'] = cursor.lastrowid
                            finally:
                                cursor.close()
                                conn.close()
                    except Exception:
                        pass

            # 打印 SQL 调试
            set_clause = ', '.join([f"{k}=%s" for k in data.keys()])
            sql_debug = f"UPDATE document SET {set_clause} WHERE document_id={document_id} AND status=1"
            print(f"[DEBUG] SQL: {sql_debug}, 参数: {list(data.values())}")

            if not db:
                return jsonify({'status': 'fail', 'msg': '数据库连接不可用'})

            # 清理 data 同 add_document
            for k in list(data.keys()):
                if data[k] is None or (isinstance(data[k], str) and data[k].strip() == ''):
                    del data[k]
            for k in list(data.keys()):
                if k.endswith('_id') and k in data:
                    try:
                        data[k] = int(data[k])
                    except Exception:
                        del data[k]

            user_id = session.get('user_id')
            db.update_document(document_id, data, session_user_id=user_id)

            # 编辑时如果上传了文件或提供了 image_url，则新增 image 记录
            saved_image_url = None
            if 'image_file' in request.files:
                f = request.files['image_file']
                if f and f.filename:
                    uploads_dir = os.path.join(os.getcwd(), 'static', 'uploads')
                    os.makedirs(uploads_dir, exist_ok=True)
                    filename = secure_filename(f.filename)
                    import time
                    filename = f"{int(time.time())}_{filename}"
                    dest = os.path.join(uploads_dir, filename)
                    f.save(dest)
                    saved_image_url = f"/static/uploads/{filename}"

            # 不再回退到手工填写的 image_url，仅接受上传文件作为图片来源

            image_desc = request.form.get('image_desc', '').strip()
            if saved_image_url:
                try:
                    db.insert_image({'document_id': document_id, 'image_url': saved_image_url, 'image_desc': image_desc})
                except Exception:
                    app.logger.warning('无法插入/更新 image 记录')
            # 触发器已记录自动操作；仍在应用层记录操作日志以保证可追溯性
            user_id = session.get('user_id')
            if user_id:
                title = data.get('title') or ''
                username = session.get('username') or None
                db.insert_operation_log(
                    document_id=document_id,
                    user_id=user_id,
                    operation_type='UPDATE',
                    operation_desc='修改文书',
                    title=title,
                    username=username
                )

            return jsonify({'status': 'success'})
        except Exception as e:
            print(f"[ERROR] 更新文书失败: {e}")
            return jsonify({'status': 'fail', 'msg': str(e)})

    else:
        if not db:
            doc = None
            collections = []
            sources = []
            categories = []
            organizations = []
            source_value = ''
            collection_value = ''
            org_value = ''
        else:
            doc = db.fetch_document(document_id)
            collections = db.fetch_collections()
            sources = db.execute_query("SELECT * FROM source")
            # 构建固定下拉：保证显示 ALLOWED_TYPES，若在 DB 中存在则附带 category_id
            categories = []
            for t in ALLOWED_TYPES:
                row = db.execute_query('SELECT category_id FROM category WHERE category_name=%s', (t,))
                if row:
                    categories.append({'category_id': row[0]['category_id'], 'category_name': t})
                else:
                    categories.append({'category_id': None, 'category_name': t})
            organizations = db.execute_query("SELECT * FROM organization")
            
            # 取得当前文书的来源名称和收藏名称以便预填
            source_value = ''
            collection_value = ''
            org_value = ''
            org_phone_value = ''
            org_address_value = ''
            image_value = ''
            image_desc_value = ''
            if doc and doc.get('source_id'):
                r = db.execute_query('SELECT source_name FROM source WHERE source_id=%s', (doc.get('source_id'),))
                if r:
                    source_value = r[0].get('source_name')
            if doc and doc.get('collection_id'):
                rc = db.execute_query('SELECT collection_name FROM collection WHERE collection_id=%s', (doc.get('collection_id'),))
                if rc:
                    collection_value = rc[0].get('collection_name')
            if doc and doc.get('org_id'):
                ro = db.execute_query('SELECT org_name, org_address, phone FROM organization WHERE org_id=%s', (doc.get('org_id'),))
                if ro:
                    org_value = ro[0].get('org_name')
                    org_address_value = ro[0].get('org_address') or ''
                    org_phone_value = ro[0].get('phone') or ''
            # 获取文书的首张图像以便在编辑时预览（与机构无关）
            imgs = db.fetch_images(document_id) or []
            if imgs:
                image_value = imgs[0].get('image_url')
                image_desc_value = imgs[0].get('image_desc') or ''
            
            # 确保文档对象包含所有必要字段
            if doc:
                # 添加缺失的字段或设置默认值
                doc.setdefault('category_id', '')
                # 补充 category_name 以便模板比较
                try:
                    if doc.get('category_id'):
                        rc = db.execute_query('SELECT category_name FROM category WHERE category_id=%s', (doc.get('category_id'),))
                        if rc:
                            doc['category_name'] = rc[0].get('category_name')
                        else:
                            doc['category_name'] = ''
                    else:
                        doc['category_name'] = ''
                except Exception:
                    doc['category_name'] = ''
                doc.setdefault('collection_id', '')
                doc.setdefault('source_id', '')
                doc.setdefault('org_id', '')

        # 使用统一模板
        return render_template(
            'document_form.html',  # 改为使用统一模板
            is_edit=True,  # 标记为编辑模式
            document=doc,  # 文档数据
            collections=collections,
            sources=sources,
            categories=categories,
            organizations=organizations,
            source_value=source_value,
            collection_value=collection_value,
            org_value=org_value,
            org_address_value=org_address_value,
            image_value=image_value,
            image_desc_value=image_desc_value
        )
# =========================
# 删除文书
# =========================
@app.route('/delete_document/<int:document_id>', methods=['DELETE'])
def delete_document(document_id):
    try:
        db = get_db()
        if not db:
            return jsonify({'status': 'fail', 'msg': '数据库连接不可用'})

        # 在删除前记录包含文书标题与用户名的操作日志，避免外键约束导致日志写入失败
        user_id = session.get('user_id')
        # 获取文书标题用于日志描述
        try:
            doc = db.fetch_document(document_id) if db else None
            title = doc.get('title') if doc else ''
        except Exception:
            title = ''

        username = session.get('username') or None
        if user_id and db:
            # 若 session 中没有 username，从数据库查询
            if not username:
                u = db.execute_query('SELECT username FROM user WHERE user_id=%s', (user_id,))
                username = u[0]['username'] if u else str(user_id)

            desc = f"删除文书: {title} | 用户: {username}"
            try:
                db.insert_operation_log(document_id=document_id, user_id=user_id, operation_type='DELETE', operation_desc=desc, title=title, username=username)
            except Exception as e:
                app.logger.warning(f"写入删除日志失败: {e}")

        # 执行删除（逻辑或物理，db.delete_document 内部会处理兼容）
        db.delete_document(document_id)
        return jsonify({'status': 'success'})
    except Exception as e:
        print(f"[ERROR] 删除文书失败: {e}")
        return jsonify({'status': 'fail', 'msg': str(e)})

# =========================
# 关键词搜索
# =========================
@app.route('/search')
def search():
    db = get_db()
    # 获取多条件参数
    title = request.args.get('title', '').strip()
    collection_id = request.args.get('collection_id', '').strip()
    category_id = request.args.get('category_id', '').strip()
    author = request.args.get('author', '').strip()
    sort_by = request.args.get('sort', 'create_time')
    sort_order = request.args.get('order', 'desc')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)

    documents = []
    total = 0
    total_pages = 0

    if db:
        # 构建 WHERE 条件
        where_clauses = []
        # 仅当数据库中存在 status 列时才使用逻辑删除过滤条件，避免 Unknown column 错误
        try:
            use_status = getattr(db, 'has_status', True)
        except Exception:
            use_status = True
        if use_status:
            where_clauses.append("d.status=1")
        params = []
        if title:
            # 支持部分搜索：将用户输入拆分为词并使用布尔模式的前缀匹配（每个词追加 '*'）
            tokens = [t.strip() for t in title.split() if t.strip()]
            if tokens:
                boolean_q = ' '.join([t + '*' for t in tokens])
            else:
                boolean_q = title
            where_clauses.append("MATCH(d.title, d.content) AGAINST (%s IN BOOLEAN MODE)")
            params.append(boolean_q)
        if collection_id:
            where_clauses.append("d.collection_id = %s")
            params.append(collection_id)
        if category_id:
            where_clauses.append("d.category_id = %s")
            params.append(category_id)
        if author:
            # 如果没有 document_author 交叉表，作者可能直接存在 author.document_id 字段
            where_clauses.append("EXISTS (SELECT 1 FROM author a WHERE a.document_id=d.document_id AND a.author_name LIKE %s)")
            params.append(f"%{author}%")
        where_sql = " AND ".join(where_clauses)
        if not where_sql:
            where_sql = '1=1'

        # 排序
        if sort_by == 'title':
            order_by = f"d.title {sort_order.upper()}"
        elif sort_by == 'category':
            order_by = f"cat.category_name {sort_order.upper()}"
        else:
            order_by = f"d.create_time {sort_order.upper()}"

        # 查询总数（优先尝试 MATCH 全文检索；若失败回退到 LIKE；亦对缺失 status 做兼容）
        count_sql = f"SELECT COUNT(*) as cnt FROM document d LEFT JOIN category cat ON d.category_id = cat.category_id WHERE {where_sql}"
        try:
            count_result = db.execute_query(count_sql, tuple(params))
            total = count_result[0]['cnt'] if count_result else 0
        except Exception as e:
            # 若 MATCH 不被支持、缺少 FULLTEXT 索引或出现语法错误，则回退到 LIKE 检索（仅当用户传入 title）
            is_fulltext_error = False
            try:
                if isinstance(e, mysql.connector.errors.DatabaseError):
                    errstr = str(e)
                    if 'FULLTEXT' in errstr or "Can't find FULLTEXT index" in errstr or getattr(e, 'errno', None) == 1191:
                        is_fulltext_error = True
            except Exception:
                is_fulltext_error = False

            if title and (is_fulltext_error or isinstance(e, mysql.connector.errors.ProgrammingError)):
                # 重建 where_clauses：移除 MATCH 子句并改为 title/content LIKE
                where_clauses = [c for c in where_clauses if not c.strip().upper().startswith('MATCH(')]
                where_clauses.append('(d.title LIKE %s OR d.content LIKE %s)')
                # 重新构建 params，顺序： title_like1, title_like2, collection_id, category_id, author_like
                new_params = []
                new_params.extend([f"%{title}%", f"%{title}%"])
                if collection_id:
                    new_params.append(collection_id)
                if category_id:
                    new_params.append(category_id)
                if author:
                    new_params.append(f"%{author}%")
                params = new_params
                where_sql = ' AND '.join(where_clauses)
                count_sql = f"SELECT COUNT(*) as cnt FROM document d LEFT JOIN category cat ON d.category_id = cat.category_id WHERE {where_sql}"
                count_result = db.execute_query(count_sql, tuple(params))
                total = count_result[0]['cnt'] if count_result else 0
            else:
                # 兼容旧逻辑：若 status 列缺失则移除该条件并重试
                if isinstance(e, mysql.connector.errors.ProgrammingError) and 'Unknown column' in str(e) and 'status' in str(count_sql):
                    where_sql = where_sql.replace('d.status=1 AND ', '').replace('d.status=1', '1=1')
                    count_sql = f"SELECT COUNT(*) as cnt FROM document d LEFT JOIN category cat ON d.category_id = cat.category_id WHERE {where_sql}"
                    count_result = db.execute_query(count_sql, tuple(params))
                    total = count_result[0]['cnt'] if count_result else 0
                else:
                    raise
        total_pages = (total + per_page - 1) // per_page

        # 防止 page 超出范围
        page = max(1, min(page, total_pages if total_pages > 0 else 1))
        offset = (page - 1) * per_page

        # 查询文书与关联信息（包含作者）
        sql = f"""
            SELECT 
                d.document_id, d.collection_id, d.title, d.content, d.create_date, d.create_time,
                d.source_id, d.category_id, d.org_id,
                c.collection_name,
                cat.category_name,
                s.source_name,
                o.org_name,
                GROUP_CONCAT(DISTINCT a.author_name SEPARATOR ',') AS authors
            FROM document d
            LEFT JOIN collection c ON d.collection_id = c.collection_id
            LEFT JOIN category cat ON d.category_id = cat.category_id
            LEFT JOIN source s ON d.source_id = s.source_id
            LEFT JOIN organization o ON d.org_id = o.org_id
            LEFT JOIN author a ON a.document_id = d.document_id
            WHERE {where_sql}
            GROUP BY d.document_id
            ORDER BY {order_by}
            LIMIT {per_page} OFFSET {offset}
        """
        try:
            documents = db.execute_query(sql, tuple(params))
        except Exception as e:
            # 若 MATCH 不被支持或缺少 FULLTEXT 索引则回退到 LIKE 并重试（仅当 title 存在）
            is_fulltext_error = False
            try:
                if isinstance(e, mysql.connector.errors.DatabaseError):
                    errstr = str(e)
                    if 'FULLTEXT' in errstr or "Can't find FULLTEXT index" in errstr or getattr(e, 'errno', None) == 1191:
                        is_fulltext_error = True
            except Exception:
                is_fulltext_error = False

            if title and (is_fulltext_error or isinstance(e, mysql.connector.errors.ProgrammingError)):
                where_clauses = [c for c in where_clauses if not c.strip().upper().startswith('MATCH(')]
                where_clauses.append('(d.title LIKE %s OR d.content LIKE %s)')
                new_params = []
                new_params.extend([f"%{title}%", f"%{title}%"])
                if collection_id:
                    new_params.append(collection_id)
                if category_id:
                    new_params.append(category_id)
                if author:
                    new_params.append(f"%{author}%")
                params = new_params
                where_sql = ' AND '.join(where_clauses)
                sql = f"""
            SELECT 
                d.document_id, d.collection_id, d.title, d.content, d.create_date, d.create_time,
                d.source_id, d.category_id, d.org_id,
                c.collection_name,
                cat.category_name,
                s.source_name,
                o.org_name,
                GROUP_CONCAT(DISTINCT a.author_name SEPARATOR ',') AS authors
            FROM document d
            LEFT JOIN collection c ON d.collection_id = c.collection_id
            LEFT JOIN category cat ON d.category_id = cat.category_id
            LEFT JOIN source s ON d.source_id = s.source_id
            LEFT JOIN organization o ON d.org_id = o.org_id
            LEFT JOIN author a ON a.document_id = d.document_id
            WHERE {where_sql}
            GROUP BY d.document_id
            ORDER BY {order_by}
            LIMIT {per_page} OFFSET {offset}
        """
                documents = db.execute_query(sql, tuple(params))
            else:
                # 若是 status 列缺失，回退处理
                if isinstance(e, mysql.connector.errors.ProgrammingError) and 'Unknown column' in str(e) and 'status' in str(sql):
                    where_sql = where_sql.replace('d.status=1 AND ', '').replace('d.status=1', '1=1')
                    sql = f"""
            SELECT 
                d.document_id, d.collection_id, d.title, d.content, d.create_date, d.create_time,
                d.source_id, d.category_id, d.org_id,
                c.collection_name,
                cat.category_name,
                s.source_name,
                o.org_name,
                GROUP_CONCAT(DISTINCT a.author_name SEPARATOR ',') AS authors
            FROM document d
            LEFT JOIN collection c ON d.collection_id = c.collection_id
            LEFT JOIN category cat ON d.category_id = cat.category_id
            LEFT JOIN source s ON d.source_id = s.source_id
            LEFT JOIN organization o ON d.org_id = o.org_id
            LEFT JOIN author a ON a.document_id = d.document_id
            WHERE {where_sql}
            GROUP BY d.document_id
            ORDER BY {order_by}
            LIMIT {per_page} OFFSET {offset}
        """
                    documents = db.execute_query(sql, tuple(params))
                else:
                    raise

    # 供下拉用
    collections = db.fetch_collections() if db else []
    categories = db.execute_query("SELECT * FROM category") if db else []

    return render_template(
        'index.html',
        documents=documents,
        collections=collections,
        categories=categories,
        current_collection=collection_id if collection_id else '',
        current_page=page,
        total_pages=total_pages,
        total_count=total,
        sort_by=sort_by,
        sort_order=sort_order,
        per_page=per_page,
        keyword=' '.join(filter(None, [title, author]))
    )
    
from werkzeug.security import generate_password_hash, check_password_hash
from flask import flash, session, redirect, url_for

# ---------------- 用户登录 ----------------
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']
        db = get_db()
        if not db:
            flash('数据库连接不可用，稍后重试')
            return render_template('login.html')

        user = db.get_user_by_username(username)
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['user_id']
            session['username'] = user['username']
            return redirect(url_for('index'))
        else:
            flash('用户名或密码错误')
    return render_template('login.html')

# ---------------- 用户注册 ----------------
@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']
        confirm = request.form['confirm_password']
        if password != confirm:
            flash('两次输入密码不一致')
            return render_template('register.html')

        db = get_db()
        if not db:
            flash('数据库连接不可用，稍后重试')
            return render_template('register.html')

        existing_user = db.get_user_by_username(username)
        if existing_user:
            flash('用户名已存在')
            return render_template('register.html')

        hashed_pw = generate_password_hash(password)
        # 填充缺省的 real_name 与 role，避免数据库中 NOT NULL 约束失败
        real_name = request.form.get('real_name', username)
        role = request.form.get('role', 'user')
        db.insert_user({'username': username, 'password': hashed_pw, 'real_name': real_name, 'role': role, 'status': 1})
        flash('注册成功，请登录')
        return redirect(url_for('login'))

    return render_template('register.html')

# ---------------- 用户登出 ----------------
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))
@app.route('/')
def index():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    db = get_db()
    # 若含有搜索或过滤参数（title/author/category_id/collection_id），使用 search() 的兼容实现处理
    if any(k in request.args for k in ('title', 'author', 'category_id', 'collection_id')):
        return search()
    # 获取排序、分页、过滤参数
    sort_by = request.args.get('sort', 'create_time')  # 排序字段：create_time, title, category
    sort_order = request.args.get('order', 'desc')  # 排序顺序：asc 或 desc
    page = request.args.get('page', 1, type=int)
    per_page = 10  # 每页显示条数
    
    collection_id = request.args.get('collection_id')

    if not db:
        return "数据库连接不可用，请稍后重试", 503

    # 构建排序 SQL 片段
    if sort_by == 'title':
        order_by = f"d.title {sort_order.upper()}"
    elif sort_by == 'category':
        order_by = f"cat.category_name {sort_order.upper()}"
    else:
        order_by = f"d.create_time {sort_order.upper()}"
    
    # 构建 WHERE 条件
    try:
        use_status = getattr(db, 'has_status', True)
    except Exception:
        use_status = True
    if use_status:
        where = "d.status=1"
    else:
        where = "1=1"
    if collection_id:
        where += f" AND d.collection_id={collection_id}"
    
    # 查询总数（用于分页），对缺失 status 列做回退
    count_sql = f"SELECT COUNT(*) as cnt FROM document d WHERE {where}"
    try:
        count_result = db.execute_query(count_sql)
        total = count_result[0]['cnt'] if count_result else 0
    except Exception as e:
        if isinstance(e, mysql.connector.errors.ProgrammingError) and 'Unknown column' in str(e) and 'status' in str(count_sql):
            where = where.replace('d.status=1 AND ', '').replace('d.status=1', '1=1')
            count_sql = f"SELECT COUNT(*) as cnt FROM document d WHERE {where}"
            count_result = db.execute_query(count_sql)
            total = count_result[0]['cnt'] if count_result else 0
        else:
            raise
    total_pages = (total + per_page - 1) // per_page
    
    # 防止 page 超出范围
    page = max(1, min(page, total_pages if total_pages > 0 else 1))
    offset = (page - 1) * per_page
    
    # 查询文书与关联信息（包含作者）
    sql = f"""
        SELECT 
            d.document_id, d.collection_id, d.title, d.content, d.create_date, d.create_time,
            d.source_id, d.category_id, d.org_id,
            c.collection_name,
            cat.category_name,
            s.source_name,
            o.org_name,
            GROUP_CONCAT(DISTINCT a.author_name SEPARATOR ',') AS authors
        FROM document d
        LEFT JOIN collection c ON d.collection_id = c.collection_id
        LEFT JOIN category cat ON d.category_id = cat.category_id
        LEFT JOIN source s ON d.source_id = s.source_id
        LEFT JOIN organization o ON d.org_id = o.org_id
        LEFT JOIN author a ON a.document_id = d.document_id
        WHERE {where}
        GROUP BY d.document_id
        ORDER BY {order_by}
        LIMIT {per_page} OFFSET {offset}
    """
    try:
        documents = db.execute_query(sql)
    except Exception as e:
        if isinstance(e, mysql.connector.errors.ProgrammingError) and 'Unknown column' in str(e) and 'status' in str(sql):
            where = where.replace('d.status=1 AND ', '').replace('d.status=1', '1=1')
            sql = f"""
        SELECT 
            d.document_id, d.collection_id, d.title, d.content, d.create_date, d.create_time,
            d.source_id, d.category_id, d.org_id,
            c.collection_name,
            cat.category_name,
            s.source_name,
            o.org_name,
            GROUP_CONCAT(DISTINCT a.author_name SEPARATOR ',') AS authors
        FROM document d
        LEFT JOIN collection c ON d.collection_id = c.collection_id
        LEFT JOIN category cat ON d.category_id = cat.category_id
        LEFT JOIN source s ON d.source_id = s.source_id
        LEFT JOIN organization o ON d.org_id = o.org_id
        LEFT JOIN author a ON a.document_id = d.document_id
        WHERE {where}
        GROUP BY d.document_id
        ORDER BY {order_by}
        LIMIT {per_page} OFFSET {offset}
    """
            documents = db.execute_query(sql)
        else:
            raise
    
    collections = db.fetch_collections()

    return render_template(
        'index.html',
        documents=documents,
        collections=collections,
        current_collection=collection_id,
        current_page=page,
        total_pages=total_pages,
        total_count=total,
        sort_by=sort_by,
        sort_order=sort_order,
        per_page=per_page
        ,
        keyword=' '.join(filter(None, [request.args.get('title', ''), request.args.get('author', '')]))
    )


# -----------------
# 收藏/类别 概览与详情
# -----------------
@app.route('/collections')
def collections_overview():
    db = get_db()
    if not db:
        return '数据库连接不可用', 503
    # 统计每个收藏下的文书数量
    cols = db.execute_query('''
        SELECT c.collection_id, c.collection_name, COUNT(d.document_id) AS cnt
        FROM collection c
        LEFT JOIN document d ON c.collection_id = d.collection_id
        GROUP BY c.collection_id, c.collection_name
        ORDER BY cnt DESC
    ''') or []
    chart_data = {'labels': [c['collection_name'] or '未分类' for c in cols], 'counts': [c['cnt'] for c in cols]}
    return render_template('collections.html', collections=cols, chart_data=chart_data)


@app.route('/categories')
def categories_overview():
    db = get_db()
    if not db:
        return '数据库连接不可用', 503
    # 确保 "其他" 类别存在，方便统一映射与展示
    try:
        exists = db.execute_query('SELECT category_id FROM category WHERE category_name=%s', ('其他',))
        if not exists:
            conn = db.get_connection()
            cur = conn.cursor()
            try:
                cur.execute("INSERT INTO category (category_name, category_code, create_time) VALUES (%s,%s,NOW())", ('其他', 'other'))
                conn.commit()
            except Exception:
                pass
            finally:
                cur.close()
                conn.close()
    except Exception:
        pass

    cats = db.execute_query('''
        SELECT cat.category_id, cat.category_name, COUNT(d.document_id) AS cnt
        FROM category cat
        LEFT JOIN document d ON cat.category_id = d.category_id
        GROUP BY cat.category_id, cat.category_name
        ORDER BY cnt DESC
    ''') or []
    chart_data = {'labels': [c['category_name'] or '其他' for c in cats], 'counts': [c['cnt'] for c in cats]}
    return render_template('categories.html', categories=cats, chart_data=chart_data)


@app.route('/collection/<int:collection_id>')
def collection_detail(collection_id):
    db = get_db()
    if not db:
        return '数据库连接不可用', 503
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    offset = (page - 1) * per_page
    # 文书列表
    docs = db.execute_query('''
        SELECT d.document_id, d.title, d.content, d.create_date, d.create_time, d.org_id, d.source_id, d.category_id,
               c.collection_name, cat.category_name, s.source_name, o.org_name
        FROM document d
        LEFT JOIN collection c ON d.collection_id = c.collection_id
        LEFT JOIN category cat ON d.category_id = cat.category_id
        LEFT JOIN source s ON d.source_id = s.source_id
        LEFT JOIN organization o ON d.org_id = o.org_id
        WHERE d.collection_id=%s
        ORDER BY d.create_time DESC
        LIMIT %s OFFSET %s
    ''', (collection_id, per_page, offset)) or []
    # 总数
    total_r = db.execute_query('SELECT COUNT(*) AS cnt FROM document WHERE collection_id=%s', (collection_id,))
    total = total_r[0]['cnt'] if total_r else 0
    total_pages = (total + per_page - 1) // per_page
    # 时间趋势（近12月）
    trend = db.execute_query('''
        SELECT DATE_FORMAT(create_time, '%%Y-%%m') AS ym, COUNT(*) AS cnt
        FROM document WHERE collection_id=%s
        GROUP BY ym ORDER BY ym DESC LIMIT 12
    ''', (collection_id,)) or []
    labels = [r['ym'] for r in reversed(trend)]
    data = [r['cnt'] for r in reversed(trend)]
    # collection name
    colname_r = db.execute_query('SELECT collection_name FROM collection WHERE collection_id=%s', (collection_id,))
    collection_name = colname_r[0]['collection_name'] if colname_r else ''
    return render_template('collection_detail.html', collection_id=collection_id, collection_name=collection_name,
                           documents=docs, total_count=total, total_pages=total_pages, current_page=page,
                           chart_data={'labels': labels, 'data': data})


@app.route('/category/<int:category_id>')
def category_detail(category_id):
    db = get_db()
    if not db:
        return '数据库连接不可用', 503
    page = request.args.get('page', 1, type=int)
    per_page = 10
    offset = (page - 1) * per_page
    docs = db.execute_query('''
        SELECT d.document_id, d.title, d.content, d.create_date, d.create_time, d.org_id, d.source_id, d.category_id,
               c.collection_name, cat.category_name, s.source_name, o.org_name
        FROM document d
        LEFT JOIN collection c ON d.collection_id = c.collection_id
        LEFT JOIN category cat ON d.category_id = cat.category_id
        LEFT JOIN source s ON d.source_id = s.source_id
        LEFT JOIN organization o ON d.org_id = o.org_id
        WHERE d.category_id=%s
        ORDER BY d.create_time DESC
        LIMIT %s OFFSET %s
    ''', (category_id, per_page, offset)) or []
    total_r = db.execute_query('SELECT COUNT(*) AS cnt FROM document WHERE category_id=%s', (category_id,))
    total = total_r[0]['cnt'] if total_r else 0
    total_pages = (total + per_page - 1) // per_page
    trend = db.execute_query('''
        SELECT DATE_FORMAT(create_time, '%%Y-%%m') AS ym, COUNT(*) AS cnt
        FROM document WHERE category_id=%s
        GROUP BY ym ORDER BY ym DESC LIMIT 12
    ''', (category_id,)) or []
    labels = [r['ym'] for r in reversed(trend)]
    data = [r['cnt'] for r in reversed(trend)]
    catname_r = db.execute_query('SELECT category_name FROM category WHERE category_id=%s', (category_id,))
    category_name = catname_r[0]['category_name'] if catname_r else ''
    return render_template('category_detail.html', category_id=category_id, category_name=category_name,
                           documents=docs, total_count=total, total_pages=total_pages, current_page=page,
                           chart_data={'labels': labels, 'data': data})

# =========================
# 启动应用
# =========================
from datetime import datetime


# =========================
# 文书详情、注释、历史日志
# =========================
# 文书详情页
@app.route('/document/<int:document_id>')
def document_detail(document_id):
    db = get_db()
    document = db.fetch_document(document_id) if db else None
    if not document:
        return '文书不存在', 404
    # 关联作者
    authors = db.fetch_document_authors(document_id) if db else []
    # 注释，按时间倒序
    annotations = db.fetch_annotations(document_id) if db else []
    user_id = session.get('user_id')
    for ann in annotations:
        # 获取注释用户真实姓名
        user_info = db.execute_query('SELECT real_name, username FROM user WHERE user_id=%s', (ann.get('user_id'),)) if ann.get('user_id') else None
        if user_info and len(user_info) > 0:
            ann['user_name'] = user_info[0].get('real_name') or user_info[0].get('username')
        else:
            ann['user_name'] = '匿名'
        ann['can_edit'] = (user_id and ann.get('user_id') == user_id) or (session.get('role') == 'admin')
    # 历史日志
    logs = db.execute_query('''
        SELECT l.*, u.username as user_name FROM operation_log l
        LEFT JOIN user u ON l.user_id = u.user_id
        WHERE l.document_id=%s ORDER BY l.operation_time DESC
    ''', (document_id,)) if db else []
    # 取得图像与机构补充信息（按行显示）
    image_url = ''
    image_desc = ''
    org_address = ''
    org_phone = ''
    if db:
        try:
            imgs = db.fetch_images(document_id) or []
            if imgs:
                image_url = imgs[0].get('image_url') or ''
                image_desc = imgs[0].get('image_desc') or ''
        except Exception:
            pass
        try:
            if document and document.get('org_id'):
                ro = db.execute_query('SELECT org_address, phone FROM organization WHERE org_id=%s', (document.get('org_id'),))
                if ro:
                    org_address = ro[0].get('org_address') or ''
                    org_phone = ro[0].get('phone') or ''
        except Exception:
            pass

    return render_template('document_detail.html', document=document, authors=authors, annotations=annotations, logs=logs,
                           image_url=image_url, image_desc=image_desc, org_address=org_address, org_phone=org_phone)


# 添加注释
@app.route('/add_annotation/<int:document_id>', methods=['POST'])
def add_annotation(document_id):
    db = get_db()
    user_id = session.get('user_id')
    note_content = request.form.get('content', '').strip()
    if not note_content:
        flash('注释内容不能为空')
        return redirect(url_for('document_detail', document_id=document_id))
    data = {
        'document_id': document_id,
        'user_id': user_id,
        'note_content': note_content,
        'created_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }
    db.insert_annotation(data)
    return redirect(url_for('document_detail', document_id=document_id))


# 删除注释
@app.route('/delete_annotation/<int:annotation_id>', methods=['POST'])
def delete_annotation(annotation_id):
    db = get_db()
    user_id = session.get('user_id')
    role = session.get('role')
    # 查找注释归属
    ann = db.execute_query('SELECT * FROM annotation WHERE annotation_id=%s', (annotation_id,))
    if not ann:
        flash('注释不存在')
        return redirect(request.referrer or url_for('index'))
    ann = ann[0]
    if not (role == 'admin' or ann.get('user_id') == user_id):
        flash('无权限删除该注释')
        return redirect(request.referrer or url_for('index'))
    db.execute_query('DELETE FROM annotation WHERE annotation_id=%s', (annotation_id,), commit=True)
    return redirect(url_for('document_detail', document_id=ann['document_id']))


# 编辑注释
@app.route('/edit_annotation/<int:annotation_id>', methods=['POST'])
def edit_annotation(annotation_id):
    db = get_db()
    user_id = session.get('user_id')
    role = session.get('role')
    note_content = request.form.get('note_content', '').strip()
    ann = db.execute_query('SELECT * FROM annotation WHERE note_id=%s', (annotation_id,))
    if not ann:
        flash('注释不存在')
        return redirect(request.referrer or url_for('index'))
    ann = ann[0]
    if not (role == 'admin' or ann.get('user_id') == user_id):
        flash('无权限编辑该注释')
        return redirect(request.referrer or url_for('index'))
    db.execute_query('UPDATE annotation SET note_content=%s WHERE note_id=%s', (note_content, annotation_id), commit=True)
    return redirect(url_for('document_detail', document_id=ann['document_id']))


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False,
        use_reloader=False
    )

