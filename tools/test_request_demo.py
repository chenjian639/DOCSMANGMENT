# tools/test_request_demo.py
# 简单示例：使用 Flask 的 test_client 对 /edit_document/<id> 发起 POST 测试请求
# 注意：此脚本会直接调用你的应用并尝试写入数据库，建议在测试环境或在你知情的情况下运行。
import os
import sys

# 把项目根目录加入 sys.path，确保可以导入顶层的 `app` 模块
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from app import app


def _inject_session(client, user_id=1, username='testuser', role='admin'):
    # 在 test_client 中注入 session，使请求具有登录态
    with client.session_transaction() as sess:
        sess['user_id'] = user_id
        sess['username'] = username
        sess['role'] = role


def run_add_document_test():
    app.testing = True
    with app.test_client() as client:
        # 首先注册并登录一个临时测试用户（如果已存在则忽略返回）
        import time
        test_user = f"test_runner_{int(time.time())}"
        pw = 'TestPass123'
        client.post('/register', data={'username': test_user, 'password': pw, 'confirm_password': pw, 'real_name': '自动化测试', 'role': 'admin'})
        # 登录
        resp_login = client.post('/login', data={'username': test_user, 'password': pw})
        print('Login Status:', resp_login.status_code)

        data = {
            'collection_id': 4,
            'title': '测试新增文书-来自测试脚本',
            'content': '这是测试新增的内容，包含中文。',
            'create_date': '2025-12-15',
            'source_id': 8,
            'category_id': 7,
            'org_id': '百搭'
        }
        resp = client.post('/add_document', data=data)
        print('Add Status:', resp.status_code)
        try:
            j = resp.get_json()
            print('Add Response JSON:', j)
            return j.get('doc_id')
        except Exception:
            print('Add Response data:', resp.data.decode('utf-8', errors='ignore'))
            return None


def run_edit_document_test(document_id=34):
    app.testing = True
    with app.test_client() as client:
        # 复用同样的注册/登录流程以获得会话
        import time
        test_user = f"test_runner_{int(time.time())}"
        pw = 'TestPass123'
        client.post('/register', data={'username': test_user, 'password': pw, 'confirm_password': pw, 'real_name': '自动化测试', 'role': 'admin'})
        client.post('/login', data={'username': test_user, 'password': pw})
        data = {
            'title': '测试编辑标题-来自测试脚本',
            'content': '测试编辑内容-来自测试脚本，包含中文。',
            'create_date': '2025-12-15',
            'collection_id': 4,
            'source_id': 8,
            'category_id': 7,
            'org_id': '百搭'
        }
        resp = client.post(f'/edit_document/{document_id}', data=data)
        print('Edit Status:', resp.status_code)
        try:
            print('Edit Response JSON:', resp.get_json())
        except Exception:
            print('Edit Response data:', resp.data.decode('utf-8', errors='ignore'))


if __name__ == '__main__':
    print('Running add_document test...')
    doc_id = run_add_document_test()
    print('\nRunning edit_document test...')
    if doc_id:
        run_edit_document_test(document_id=doc_id)
    else:
        print('新增未返回 doc_id，跳过编辑测试。')
