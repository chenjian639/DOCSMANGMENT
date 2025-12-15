import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from app import app

with app.test_client() as c:
    rv = c.get('/login')
    print('STATUS:', rv.status_code)
    data = rv.get_data(as_text=True)
    print('LENGTH:', len(data))
    print(data[:800])
    # 尝试直接加载模板并渲染以捕获可能的渲染错误
    try:
        tmpl = app.jinja_env.get_template('login.html')
        rendered = tmpl.render()
        print('\nTEMPLATE_RENDERED_LENGTH:', len(rendered))
        print(rendered[:800])
        # 直接获取模板源
        src, filename, uptodate = app.jinja_env.loader.get_source(app.jinja_env, 'login.html')
        print('\nTEMPLATE SOURCE LENGTH:', len(src))
        print('TEMPLATE PATH:', filename)
        print(src[:800])
        # 检查文件实际大小与前几个字节（以二进制）
        import os
        size = os.path.getsize(filename)
        print('OS FILE SIZE:', size)
        with open(filename, 'rb') as f:
            b = f.read(64)
        print('FIRST BYTES:', b)
    except Exception as e:
        print('\nTEMPLATE ERROR:', e)
