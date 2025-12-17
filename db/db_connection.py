# db/db_connection.py
import mysql.connector
import os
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

    def ensure_org(self, org_name, org_address=None, phone=None):
        """
        确保机构存在：若存在则返回 org_id，并根据提供的 address/phone 更新该机构；
        若不存在则创建并写入可用的 address/phone。
        """
        if not org_name:
            return None
        try:
            org_id = self.get_org_by_name(org_name)
        except Exception:
            org_id = None

        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            if not org_id:
                sql = "INSERT INTO organization (org_name, org_address, phone) VALUES (%s, %s, %s)"
                cursor.execute(sql, (org_name, org_address, phone))
                conn.commit()
                return cursor.lastrowid
            # 已存在则根据提供的字段更新
            updates = []
            params = []
            if org_address is not None:
                updates.append('org_address=%s')
                params.append(org_address)
            if phone is not None:
                updates.append('phone=%s')
                params.append(phone)
            if updates:
                params.append(org_id)
                sql = 'UPDATE organization SET ' + ', '.join(updates) + ' WHERE org_id=%s'
                cursor.execute(sql, tuple(params))
                conn.commit()
            return org_id
        except mysql.connector.Error as e:
            conn.rollback()
            logging.error(f"ensure_org 失败: {e}")
            raise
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
            # 检测 document 表是否包含 status 列，缓存结果以避免在查询时触发错误日志
            try:
                conn = self.get_connection()
                cur = conn.cursor()
                cur.execute("SELECT COUNT(*) FROM information_schema.columns WHERE table_schema=%s AND table_name='document' AND column_name='status'", (database,))
                r = cur.fetchone()
                self.has_status = bool(r and r[0])
                cur.close()
                conn.close()
                logging.info(f"document.status 列存在: {self.has_status}")
            except Exception:
                # 如果检测失败，默认启用 status 以兼容旧逻辑（后续查询有回退）
                self.has_status = True
            # 检测 operation_log 是否包含 document_title 与 username 列
            try:
                conn = self.get_connection()
                cur = conn.cursor()
                cur.execute("SELECT column_name FROM information_schema.columns WHERE table_schema=%s AND table_name='operation_log'", (database,))
                cols = [r[0] for r in cur.fetchall()] if cur.with_rows else []
                self.oplog_has_title = 'title' in cols
                self.oplog_has_username = 'username' in cols
                cur.close()
                conn.close()
                logging.info(f"operation_log columns - title: {self.oplog_has_title}, username: {self.oplog_has_username}")
            except Exception:
                self.oplog_has_title = False
                self.oplog_has_username = False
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
        """
        删除文书：
        - 优先做逻辑删除（将 `status` 置为 0）以保留关联记录。
        - 若数据库不包含 `status` 列（旧表结构），则在一个事务中先删除所有关联子表的行（兼容有/无交叉表的情况），
          再物理删除主表，避免外键约束阻塞删除操作。
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            # 如果检测到存在 status 列，尝试逻辑删除
            if getattr(self, 'has_status', True):
                try:
                    cursor.execute("UPDATE document SET status=0 WHERE document_id=%s", (document_id,))
                    conn.commit()
                    return
                except mysql.connector.Error as e:
                    # 如果是 Unknown column，回退到物理删除流程；否则抛出
                    if not (isinstance(e, mysql.connector.errors.ProgrammingError) and 'Unknown column' in str(e)):
                        conn.rollback()
                        logging.error(f"逻辑删除失败: {e}")
                        raise
                    # 否则继续到物理删除分支

            # 物理删除分支：先删除可能的子表数据，兼容各种 schema
            try:
                cursor.execute("DELETE FROM document_author WHERE document_id=%s", (document_id,))
            except Exception:
                pass
            try:
                cursor.execute("DELETE FROM author WHERE document_id=%s", (document_id,))
            except Exception:
                pass
            try:
                cursor.execute("DELETE FROM annotation WHERE document_id=%s", (document_id,))
            except Exception:
                pass
            try:
                cursor.execute("DELETE FROM image WHERE document_id=%s", (document_id,))
            except Exception:
                pass
            # 保留 operation_log 以便审计；不要在删除文书时清除日志（若需要清理请在 DB 层单独处理）

            # 最后删除主表行
            cursor.execute("DELETE FROM document WHERE document_id=%s", (document_id,))
            conn.commit()
            logging.info(f"已物理删除 document_id={document_id}（已清理关联子表）")
        except mysql.connector.Error as e:
            conn.rollback()
            logging.error(f"删除文书失败: {e}")
            raise
        finally:
            cursor.close()
            conn.close()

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
        try:
            self.execute_query(sql, (document_id, author_id), commit=True)
        except mysql.connector.Error as e:
            # 如果 document_author 表不存在或无法写入，忽略该关联（保持向后兼容）
            logging.info(f"无法插入 document_author 关联，可能表不存在: {e}")

    def remove_document_author(self, document_id: int, author_id: int):
        sql = "DELETE FROM document_author WHERE document_id=%s AND author_id=%s"
        try:
            self.execute_query(sql, (document_id, author_id), commit=True)
        except mysql.connector.Error as e:
            logging.info(f"无法删除 document_author 关联，可能表不存在: {e}")

    def fetch_document_authors(self, document_id: int):
        # 兼容没有 document_author 交叉表的情形：作者直接记录在 author 表中（包含 document_id 字段）
        try:
            sql = "SELECT * FROM author WHERE document_id=%s ORDER BY author_name"
            return self.execute_query(sql, (document_id,))
        except mysql.connector.Error:
            # 回退到旧的连接查询（如果交叉表存在）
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

    def insert_operation_log(self, document_id, user_id, operation_type, operation_desc=None, title=None, username=None):
        """
        插入操作日志：会根据 operation_log 表的列动态选择要写入的字段（向后兼容）。
        如果数据库不包含 `document_title` / `username` 列，则只写入传统字段。
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cols = ['document_id', 'user_id', 'operation_type', 'operation_desc']
            vals = [document_id, user_id, operation_type, operation_desc]
            if getattr(self, 'oplog_has_title', False):
                cols.append('title')
                vals.append(title)
            if getattr(self, 'oplog_has_username', False):
                cols.append('username')
                vals.append(username)

            cols_sql = ', '.join(cols)
            placeholders = ', '.join(['%s'] * len(vals))
            sql = f"INSERT INTO operation_log ({cols_sql}) VALUES ({placeholders})"
            cursor.execute(sql, tuple(vals))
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
        'host': os.environ.get('MYSQL_HOST', '10.7.219.67'),
        'user': os.environ.get('MYSQL_USER', 'paper_user'),
        'password': os.environ.get('MYSQL_PASSWORD', 'UserPassword123!'),
        'database': os.environ.get('MYSQL_DB', 'yongtai_docs')
    }
    return DatabaseConnection(**config)


def close_connections():
    # 每个连接用完自动关闭，所以这里无需额外操作
    pass
def shutdown():
    # 每个连接用完自动关闭，所以这里无需额外操作
    pass

