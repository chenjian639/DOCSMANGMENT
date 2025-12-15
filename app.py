
# app.py
from flask import Flask, render_template, request, redirect, session, url_for, flash, jsonify
from db import get_connection, shutdown

app = Flask(__name__)
app.secret_key = 'yongtai_docs_secret_key'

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
# 添加文书
# =========================
@app.route('/add_document', methods=['GET', 'POST'])
def add_document():
    db = get_db()
    if request.method == 'POST':
        try:

            org_name = request.form['org_id'].strip()
            org_id = db.get_org_by_name(org_name)
            if not org_id:
                org_id = db.insert_org(org_name)
            print(f"[DEBUG] 机构名称: {org_name}, 获取/新建 org_id: {org_id}")
            if not org_id:
                return jsonify({'status': 'fail', 'msg': f'无法获取或创建机构: {org_name}'})
            org_id = int(org_id)
            data = {
                'collection_id': int(request.form['collection_id']),
                'title': request.form['title'].strip(),
                'content': request.form['content'].strip(),
                'create_date': request.form['create_date'],
                'source_id': int(request.form['source_id']),
                'category_id': int(request.form['category_id']),
                'org_id': org_id
            }

            if not db:
                return jsonify({'status': 'fail', 'msg': '数据库连接不可用'})

            doc_id = db.insert_document(data)

            user_id = session.get('user_id')
            if user_id:
                db.insert_operation_log(
                    document_id=doc_id,
                    user_id=user_id,
                    operation_type='ADD',
                    operation_desc='新增文书'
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
            categories = db.execute_query("SELECT * FROM category")
            organizations = db.execute_query("SELECT * FROM organization")

        return render_template(
            'add_document.html',
            collections=collections,
            sources=sources,
            categories=categories,
            organizations=organizations
        )

# =========================
# 编辑文书
# =========================
@app.route('/edit_document/<int:document_id>', methods=['GET', 'POST'])
def edit_document(document_id):
    db = get_db()
    if request.method == 'POST':
        try:

            org_name = request.form.get('org_id', '').strip()
            org_id = db.get_org_by_name(org_name)
            if not org_id:
                org_id = db.insert_org(org_name)
            print(f"[DEBUG] 机构名称: {org_name}, 获取/新建 org_id: {org_id}")
            if not org_id:
                return jsonify({'status': 'fail', 'msg': f'无法获取或创建机构: {org_name}'})
            org_id = int(org_id)
            data = {
                'title': request.form.get('title', '').strip(),
                'content': request.form.get('content', '').strip(),
                'create_date': request.form.get('create_date', '').strip(),
                'collection_id': int(request.form.get('collection_id', 0)),
                'source_id': int(request.form.get('source_id', 0)),
                'category_id': int(request.form.get('category_id', 0)),
                'org_id': org_id
            }

            # 打印 SQL 调试
            set_clause = ', '.join([f"{k}=%s" for k in data.keys()])
            sql_debug = f"UPDATE document SET {set_clause} WHERE document_id={document_id} AND status=1"
            print(f"[DEBUG] SQL: {sql_debug}, 参数: {list(data.values())}")

            if not db:
                return jsonify({'status': 'fail', 'msg': '数据库连接不可用'})

            user_id = session.get('user_id')
            db.update_document(document_id, data, session_user_id=user_id)

            # 触发器已记录自动操作；仍在应用层记录操作日志以保证可追溯性
            user_id = session.get('user_id')
            if user_id:
                db.insert_operation_log(
                    document_id=document_id,
                    user_id=user_id,
                    operation_type='UPDATE',
                    operation_desc='修改文书'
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
        else:
            doc = db.fetch_document(document_id)
            collections = db.fetch_collections()
            sources = db.execute_query("SELECT * FROM source")
            categories = db.execute_query("SELECT * FROM category")
            organizations = db.execute_query("SELECT * FROM organization")

        return render_template(
            'edit_document.html',
            document=doc,
            collections=collections,
            sources=sources,
            categories=categories,
            organizations=organizations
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

        db.delete_document(document_id)
        user_id = session.get('user_id')
        if user_id:
            db.insert_operation_log(
                document_id=document_id,
                user_id=user_id,
                operation_type='DELETE',
                operation_desc='删除文书'
            )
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
    per_page = 10

    documents = []
    total = 0
    total_pages = 0

    if db:
        # 构建 WHERE 条件
        where_clauses = ["d.status=1"]
        params = []
        if title:
            where_clauses.append("d.title LIKE %s")
            params.append(f"%{title}%")
        if collection_id:
            where_clauses.append("d.collection_id = %s")
            params.append(collection_id)
        if category_id:
            where_clauses.append("d.category_id = %s")
            params.append(category_id)
        if author:
            where_clauses.append("EXISTS (SELECT 1 FROM document_author da JOIN author a ON da.author_id=a.author_id WHERE da.document_id=d.document_id AND a.author_name LIKE %s)")
            params.append(f"%{author}%")
        where_sql = " AND ".join(where_clauses)

        # 排序
        if sort_by == 'title':
            order_by = f"d.title {sort_order.upper()}"
        elif sort_by == 'category':
            order_by = f"cat.category_name {sort_order.upper()}"
        else:
            order_by = f"d.create_time {sort_order.upper()}"

        # 查询总数
        count_sql = f"SELECT COUNT(*) as cnt FROM document d LEFT JOIN category cat ON d.category_id = cat.category_id WHERE {where_sql}"
        count_result = db.execute_query(count_sql, tuple(params))
        total = count_result[0]['cnt'] if count_result else 0
        total_pages = (total + per_page - 1) // per_page

        # 防止 page 超出范围
        page = max(1, min(page, total_pages if total_pages > 0 else 1))
        offset = (page - 1) * per_page

        # 查询文书与关联信息
        sql = f"""
            SELECT 
                d.document_id, d.collection_id, d.title, d.content, d.create_date, d.create_time,
                d.source_id, d.category_id, d.org_id, d.status,
                c.collection_name,
                cat.category_name,
                s.source_name,
                o.org_name
            FROM document d
            LEFT JOIN collection c ON d.collection_id = c.collection_id
            LEFT JOIN category cat ON d.category_id = cat.category_id
            LEFT JOIN source s ON d.source_id = s.source_id
            LEFT JOIN organization o ON d.org_id = o.org_id
            WHERE {where_sql}
            ORDER BY {order_by}
            LIMIT {per_page} OFFSET {offset}
        """
        documents = db.execute_query(sql, tuple(params))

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
        per_page=per_page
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
    where = "d.status=1"
    if collection_id:
        where += f" AND d.collection_id={collection_id}"
    
    # 查询总数（用于分页）
    count_sql = f"SELECT COUNT(*) as cnt FROM document d WHERE {where}"
    count_result = db.execute_query(count_sql)
    total = count_result[0]['cnt'] if count_result else 0
    total_pages = (total + per_page - 1) // per_page
    
    # 防止 page 超出范围
    page = max(1, min(page, total_pages if total_pages > 0 else 1))
    offset = (page - 1) * per_page
    
    # 查询文书与关联信息（JOIN 获取 collection_name, category_name, source_name）
    sql = f"""
        SELECT 
            d.document_id, d.collection_id, d.title, d.content, d.create_date, d.create_time,
            d.source_id, d.category_id, d.org_id, d.status,
            c.collection_name,
            cat.category_name,
            s.source_name,
            o.org_name
        FROM document d
        LEFT JOIN collection c ON d.collection_id = c.collection_id
        LEFT JOIN category cat ON d.category_id = cat.category_id
        LEFT JOIN source s ON d.source_id = s.source_id
        LEFT JOIN organization o ON d.org_id = o.org_id
        WHERE {where}
        ORDER BY {order_by}
        LIMIT {per_page} OFFSET {offset}
    """
    documents = db.execute_query(sql)
    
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
    )

# =========================
# 启动应用
# =========================
if __name__ == '__main__':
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
        return render_template('document_detail.html', document=document, authors=authors, annotations=annotations, logs=logs)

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
    try:
        app.run(debug=True)
    finally:
        shutdown()
