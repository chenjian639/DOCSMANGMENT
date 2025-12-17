#!/usr/bin/env python3
"""
在数据库中把现有用户的明文密码替换为 Werkzug/Flask 可验证的哈希。

用法（在宿主机）：
  docker cp tools/hash_passwords.py flask_app:/app/tools/hash_passwords.py
  docker exec -it flask_app python /app/tools/hash_passwords.py

脚本会跳过已以 pbkdf2/argon2 等格式哈希的密码。
"""
from db.db_connection import create_db_connection
from werkzeug.security import generate_password_hash


def main():
    db = create_db_connection()
    users = db.execute_query("SELECT user_id, username, password FROM user")
    if not users:
        print("没有找到用户记录")
        return
    for u in users:
        uid = u.get('user_id')
        username = u.get('username')
        pw = (u.get('password') or '')
        if pw.startswith('pbkdf2:') or pw.startswith('argon2:') or pw.startswith('scrypt:'):
            print(f"跳过已哈希用户: {username}")
            continue
        if not pw:
            print(f"用户 {username} 密码为空，跳过")
            continue
        hashed = generate_password_hash(pw)
        db.execute_query("UPDATE user SET password=%s WHERE user_id=%s", (hashed, uid), commit=True)
        print(f"已更新用户密码为哈希: {username}")


if __name__ == '__main__':
    main()
