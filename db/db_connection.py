# db/db_connection.py
import mysql.connector
from mysql.connector import pooling
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')


class DatabaseConnection:
    # ----------- 机构 Organization -----------
    def get_org_by_name(self, org_name):
        sql = "SELECT org_id FROM organization WHERE org_name=%s"
        result = self.execute_query(sql, (org_name,))
        return result[0]['org_id'] if result else None

    def insert_org(self, org_name):
        conn = self.get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            sql = "INSERT INTO organization (org_name) VALUES (%s)"
            cursor.execute(sql, (org_name,))
            conn.commit()
            return cursor.lastrowid
        except mysql.connector.Error as e:
            conn.rollback()
            logging.error(f"插入机构失败: {e}")
            return None
        finally:
            cursor.close()
            conn.close()

    def __init__(self, host, user, password, database, pool_size=5):
        """
        初始化 MySQL 连接池
        """
        try:
            self.pool = pooling.MySQLConnectionPool(
                pool_name=f"{host}:{database}",
                pool_size=pool_size,
                host=host,
                user=user,
                password=password,
                database=database,
                charset='utf8mb4',
                use_unicode=True,
                collation='utf8mb4_0900_ai_ci'
            )
            logging.info("MySQL连接池创建成功")
        except mysql.connector.Error as e:
            logging.error(f"连接池创建失败: {e}")
            raise

    def get_connection(self):
        return self.pool.get_connection()

    def execute_query(self, query, params=None, commit=False):
        """
        通用查询执行方法
        """
        conn = self.get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(query, params)
            if commit:
                conn.commit()
            else:
                return cursor.fetchall() if cursor.with_rows else None
        except mysql.connector.Error as e:
            if commit:
                conn.rollback()
            logging.error(f"SQL执行错误: {e}\nQuery: {query}\nParams: {params}")
            raise
        finally:
            cursor.close()
            conn.close()

    # ------------------- 文书 Document -------------------

    def insert_document(self, data: dict):
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            columns = ', '.join(data.keys())
            placeholders = ', '.join(['%s'] * len(data))
            sql = f"INSERT INTO document ({columns}) VALUES ({placeholders})"
            cursor.execute(sql, tuple(data.values()))
            conn.commit()
            return cursor.lastrowid   # ⭐ 关键
        except mysql.connector.Error as e:
            conn.rollback()
            logging.error(f"插入文书失败: {e}")
            raise
        finally:
            cursor.close()
            conn.close()

    def delete_document(self, document_id: int):
        # 逻辑删除
        sql = "UPDATE document SET status=0 WHERE document_id=%s"
        self.execute_query(sql, (document_id,), commit=True)

    def fetch_document(self, document_id: int):
        sql = "SELECT * FROM document WHERE document_id=%s"
        result = self.execute_query(sql, (document_id,))
        return result[0] if result else None

    def fetch_documents(self, condition='1=1'):
        sql = f"SELECT * FROM document WHERE {condition} ORDER BY create_time DESC"
        return self.execute_query(sql)
    def update_document(self, document_id: int, data: dict, session_user_id=None):
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            # 确保会话使用 utf8mb4，避免触发器或服务器端字符串插入时的编码错误
            try:
                cursor.execute("SET NAMES utf8mb4")
            except Exception:
                # 若底层驱动不支持该语句，忽略并继续（连接本身已尝试设置 charset）
                pass
            # 若提供了 session_user_id，则在当前连接上下文设置会话变量，触发器可读取该变量
            if session_user_id is not None:
                try:
                    cursor.execute("SET @current_user_id = %s", (int(session_user_id),))
                except Exception:
                    logging.info("无法在会话中设置 @current_user_id，但更新会继续")
            # 确保触发器使用 ASCII 描述（若数据库中还保留包含中文的触发器，尝试用安全的 ASCII 文本替换）
            try:
                cursor.execute("DROP TRIGGER IF EXISTS trg_document_after_update")
                create_trg_sql = (
                    "CREATE TRIGGER trg_document_after_update AFTER UPDATE ON document "
                    "FOR EACH ROW "
                    "INSERT INTO operation_log (document_id, user_id, operation_type, operation_desc) "
                    "VALUES (NEW.document_id, IFNULL(@current_user_id, 0), 'UPDATE', CONCAT('Auto-trigger - Update document ID=', NEW.document_id))"
                )
                cursor.execute(create_trg_sql)
            except Exception:
                # 创建触发器失败不应阻塞更新（可能没有权限），继续执行更新并记录日志
                logging.info("无法创建/替换触发器（可能无权限），继续执行更新")
            set_clause = ', '.join([f"{k}=%s" for k in data.keys()])
            sql = f"UPDATE document SET {set_clause} WHERE document_id=%s"
            params = list(data.values()) + [document_id]
            logging.info(f"执行 SQL: {sql}，参数: {params}")  # 打印 SQL
            cursor.execute(sql, params)
            conn.commit()
        except mysql.connector.Error as e:
            conn.rollback()
            logging.error(f"更新文书失败: {e}")
            raise
        finally:
            cursor.close()
            conn.close()

    # ------------------- 作者 Author -------------------

    def insert_author(self, data: dict):
        columns = ', '.join(data.keys())
        placeholders = ', '.join(['%s'] * len(data))
        sql = f"INSERT INTO author ({columns}) VALUES ({placeholders})"
        self.execute_query(sql, tuple(data.values()), commit=True)

    def update_author(self, author_id: int, data: dict):
        set_clause = ', '.join([f"{k}=%s" for k in data.keys()])
        sql = f"UPDATE author SET {set_clause} WHERE author_id=%s"
        params = list(data.values()) + [author_id]
        self.execute_query(sql, params, commit=True)

    def delete_author(self, author_id: int):
        sql = "DELETE FROM author WHERE author_id=%s"
        self.execute_query(sql, (author_id,), commit=True)

    def fetch_author(self, author_id: int):
        sql = "SELECT * FROM author WHERE author_id=%s"
        result = self.execute_query(sql, (author_id,))
        return result[0] if result else None

    def fetch_authors(self, condition='1=1'):
        sql = f"SELECT * FROM author WHERE {condition} ORDER BY author_name"
        return self.execute_query(sql)

    # ------------------- 文书-作者关联 Document_Author -------------------

    def add_document_author(self, document_id: int, author_id: int):
        sql = "INSERT INTO document_author (document_id, author_id) VALUES (%s, %s)"
        self.execute_query(sql, (document_id, author_id), commit=True)

    def remove_document_author(self, document_id: int, author_id: int):
        sql = "DELETE FROM document_author WHERE document_id=%s AND author_id=%s"
        self.execute_query(sql, (document_id, author_id), commit=True)

    def fetch_document_authors(self, document_id: int):
        sql = """SELECT a.* 
                 FROM author a 
                 JOIN document_author da ON a.author_id = da.author_id 
                 WHERE da.document_id=%s"""
        return self.execute_query(sql, (document_id,))

    # ------------------- 注释 Annotation -------------------

    def insert_annotation(self, data: dict):
        columns = ', '.join(data.keys())
        placeholders = ', '.join(['%s'] * len(data))
        sql = f"INSERT INTO annotation ({columns}) VALUES ({placeholders})"
        self.execute_query(sql, tuple(data.values()), commit=True)

    def fetch_annotations(self, document_id: int):
        sql = "SELECT * FROM annotation WHERE document_id=%s ORDER BY created_at DESC"
        return self.execute_query(sql, (document_id,))

    # ------------------- 图像 Image -------------------

    def insert_image(self, data: dict):
        columns = ', '.join(data.keys())
        placeholders = ', '.join(['%s'] * len(data))
        sql = f"INSERT INTO image ({columns}) VALUES ({placeholders})"
        self.execute_query(sql, tuple(data.values()), commit=True)

    def fetch_images(self, document_id: int):
        sql = "SELECT * FROM image WHERE document_id=%s ORDER BY upload_time DESC"
        return self.execute_query(sql, (document_id,))

    # ------------------- 收藏 Collection -------------------

    def insert_collection(self, data: dict):
        columns = ', '.join(data.keys())
        placeholders = ', '.join(['%s'] * len(data))
        sql = f"INSERT INTO collection ({columns}) VALUES ({placeholders})"
        self.execute_query(sql, tuple(data.values()), commit=True)

    def fetch_collections(self):
        sql = "SELECT * FROM collection ORDER BY create_time DESC"
        return self.execute_query(sql)

    # ------------------- 用户 User -------------------

    def insert_user(self, data: dict):
        columns = ', '.join(data.keys())
        placeholders = ', '.join(['%s'] * len(data))
        sql = f"INSERT INTO user ({columns}) VALUES ({placeholders})"
        self.execute_query(sql, tuple(data.values()), commit=True)

    def get_user_by_username(self, username: str):
        sql = "SELECT * FROM user WHERE username=%s AND status=1"
        result = self.execute_query(sql, (username,))
        return result[0] if result else None


    # ------------------- 操作日志 Operation_Log -------------------

    def insert_operation_log(self, document_id, user_id, operation_type, operation_desc=None):
        conn = self.get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            sql = """
                INSERT INTO operation_log 
                (document_id, user_id, operation_type, operation_desc)
                VALUES (%s, %s, %s, %s)
            """
            cursor.execute(sql, (document_id, user_id, operation_type, operation_desc))
            conn.commit()
        except mysql.connector.Error as e:
            conn.rollback()
            logging.error(f"插入操作日志失败: {e}")
            raise
        finally:
            cursor.close()
            conn.close()


# 全局创建连接实例
def create_db_connection():
    config = {
        'host': 'localhost',
        'user': 'root',
        'password': '13374285',
        'database': 'yongtai_docs'
    }
    return DatabaseConnection(**config)


def close_connections():
    # 每个连接用完自动关闭，所以这里无需额外操作
    pass
def shutdown():
    # 每个连接用完自动关闭，所以这里无需额外操作
    pass

