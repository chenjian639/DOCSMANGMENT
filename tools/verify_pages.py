import urllib.request

urls = [
    ('/', 'http://127.0.0.1:5000/'),
    ('/login', 'http://127.0.0.1:5000/login'),
    ('/bulk_import', 'http://127.0.0.1:5000/bulk_import'),
    ('/static/css/style.css', 'http://127.0.0.1:5000/static/css/style.css'),
    ('/static/img/pku_badge.svg', 'http://127.0.0.1:5000/static/img/pku_badge.svg'),
]

for name, url in urls:
    try:
        with urllib.request.urlopen(url, timeout=10) as resp:
            status = resp.getcode()
            data = resp.read()
            try:
                text = data.decode('utf-8', errors='replace')
            except Exception:
                text = str(data)
            snippet = text[:500]
            print(f"{name} -> {status}")
            print(snippet)
            print('-' * 60)
    except Exception as e:
        print(f"{name} -> ERR: {e}")
        print('-' * 60)
