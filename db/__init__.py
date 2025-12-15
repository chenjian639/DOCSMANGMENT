# db/__init__.py
from .db_connection import DatabaseConnection, close_connections, create_db_connection, shutdown

def get_connection():
    return create_db_connection()

def shutdown():
    close_connections()

import logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
