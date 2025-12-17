# tools/check_author_db.py
import os,sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from db import create_db_connection

def run(doc_id):
    db = create_db_connection()
    rows = db.execute_query('SELECT * FROM author WHERE document_id=%s', (doc_id,))
    print('authors for doc', doc_id, rows)

if __name__ == '__main__':
    import sys
    run(int(sys.argv[1]) if len(sys.argv)>1 else 54)
