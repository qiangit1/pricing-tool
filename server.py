# -*- coding: utf-8 -*-
"""
每日报价存档 - Flask 后端
支持 SQLite（本地）和 PostgreSQL（Railway 部署）
"""
import os, sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

from datetime import datetime
from flask import Flask, request, jsonify, send_from_directory

app = Flask(__name__, static_folder='.')
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ---- Database setup ----
DATABASE_URL = os.environ.get('DATABASE_URL', '')

if DATABASE_URL:
    # PostgreSQL (Railway / cloud)
    import psycopg2
    import psycopg2.extras

    def get_db():
        conn = psycopg2.connect(DATABASE_URL)
        conn.autocommit = False
        return conn

    def init_db():
        conn = get_db()
        cur = conn.cursor()
        cur.execute('''CREATE TABLE IF NOT EXISTS prices (
            id SERIAL PRIMARY KEY,
            name TEXT NOT NULL,
            price DOUBLE PRECISION NOT NULL,
            date TEXT NOT NULL
        )''')
        cur.execute('CREATE INDEX IF NOT EXISTS idx_prices_name ON prices(name)')
        cur.execute('CREATE INDEX IF NOT EXISTS idx_prices_date ON prices(date)')
        conn.commit()
        cur.close()
        conn.close()

    # SQL templates
    def db_insert_many(conn, records):
        cur = conn.cursor()
        for r in records:
            cur.execute('INSERT INTO prices (name, price, date) VALUES (%s, %s, %s)',
                       (r[0], r[1], r[2]))
        conn.commit()
        cur.close()

    def db_query(conn, sql, params=None):
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute(sql, params or ())
        rows = cur.fetchall()
        cur.close()
        return [dict(r) for r in rows]

    def db_execute(conn, sql, params=None):
        cur = conn.cursor()
        cur.execute(sql, params or ())
        conn.commit()
        cur.close()

    print('[报价存档] 数据库: PostgreSQL')
else:
    # SQLite (本地开发)
    import sqlite3

    DB_PATH = os.path.join(BASE_DIR, 'prices.db')

    def get_db():
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        conn.execute('PRAGMA journal_mode=WAL')
        return conn

    def init_db():
        conn = get_db()
        conn.execute('''CREATE TABLE IF NOT EXISTS prices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            price REAL NOT NULL,
            date TEXT NOT NULL
        )''')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_prices_name ON prices(name)')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_prices_date ON prices(date)')
        conn.commit()
        conn.close()

    def db_insert_many(conn, records):
        conn.executemany(
            'INSERT INTO prices (name, price, date) VALUES (?, ?, ?)', records)
        conn.commit()

    def db_query(conn, sql, params=None):
        cur = conn.execute(sql, params or ())
        return [dict(r) for r in cur.fetchall()]

    def db_execute(conn, sql, params=None):
        conn.execute(sql, params or ())
        conn.commit()

    print('[报价存档] 数据库: SQLite')

# ---- Init DB ----
init_db()

# ---- Static files ----
@app.route('/')
def serve_index():
    return send_from_directory(BASE_DIR, 'index.html')

@app.route('/<path:path>')
def serve_static(path):
    return send_from_directory(BASE_DIR, path)

# ---- API: Add prices ----
@app.route('/api/prices', methods=['POST'])
def add_prices():
    data = request.json
    if not data or not isinstance(data, list):
        return jsonify({'error': '需要提供价格数组'}), 400
    if not data:
        return jsonify({'count': 0})
    records = [(d['name'], d['price'], d['date']) for d in data]
    conn = get_db()
    db_insert_many(conn, records)
    conn.close()
    return jsonify({'count': len(data)})

# ---- API: Get prices (with filters) ----
@app.route('/api/prices', methods=['GET'])
def get_prices():
    conn = get_db()
    name = request.args.get('name', '')
    date = request.args.get('date', '')
    product = request.args.get('product', '')
    params = []
    conditions = []
    if product:
        conditions.append('name = %s' if DATABASE_URL else 'name = ?')
        params.append(product)
    elif name:
        conditions.append('name LIKE %s' if DATABASE_URL else 'name LIKE ?')
        params.append(f'%{name}%')
    if date:
        conditions.append('date = %s' if DATABASE_URL else 'date = ?')
        params.append(date)
    sql = 'SELECT * FROM prices'
    if conditions:
        sql += ' WHERE ' + ' AND '.join(conditions)
    sql += ' ORDER BY date DESC, name ASC'
    rows = db_query(conn, sql, params)
    conn.close()
    return jsonify(rows)

# ---- API: Get product list ----
@app.route('/api/names', methods=['GET'])
def get_names():
    conn = get_db()
    rows = db_query(conn, 'SELECT DISTINCT name FROM prices ORDER BY name')
    conn.close()
    return jsonify([r['name'] for r in rows])

# ---- API: Get price history for one product ----
@app.route('/api/prices/<name>', methods=['GET'])
def get_product_prices(name):
    conn = get_db()
    placeholder = '%s' if DATABASE_URL else '?'
    rows = db_query(conn, f'SELECT * FROM prices WHERE name = {placeholder} ORDER BY date ASC', [name])
    conn.close()
    return jsonify(rows)

# ---- API: Export all ----
@app.route('/api/export', methods=['GET'])
def export_data():
    conn = get_db()
    rows = db_query(conn, 'SELECT name, price, date FROM prices ORDER BY date')
    conn.close()
    return jsonify({
        'version': 1,
        'exportDate': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'records': rows
    })

# ---- API: Import data ----
@app.route('/api/import', methods=['POST'])
def import_data():
    data = request.json
    records = data if isinstance(data, list) else (data.get('records', []) if isinstance(data, dict) else [])
    if not records:
        return jsonify({'error': '无数据'}), 400
    items = [(r['name'], r['price'], r['date']) for r in records]
    conn = get_db()
    db_insert_many(conn, items)
    conn.close()
    return jsonify({'count': len(records)})

# ---- API: Clear all ----
@app.route('/api/clear', methods=['POST'])
def clear_data():
    conn = get_db()
    db_execute(conn, 'DELETE FROM prices')
    conn.close()
    return jsonify({'ok': True})

# ---- API: Stats ----
@app.route('/api/stats', methods=['GET'])
def get_stats():
    conn = get_db()
    total = db_query(conn, 'SELECT COUNT(*) as cnt FROM prices')[0]['cnt']
    products = db_query(conn, 'SELECT COUNT(DISTINCT name) as cnt FROM prices')[0]['cnt']
    dates_cnt = db_query(conn, 'SELECT COUNT(DISTINCT date) as cnt FROM prices')[0]['cnt']
    latest_row = db_query(conn, 'SELECT MAX(date) as md FROM prices')
    latest = latest_row[0]['md'] if latest_row and latest_row[0]['md'] else '-'
    conn.close()
    return jsonify({'total': total, 'products': products, 'dates': dates_cnt, 'latestDate': latest})

# ---- API: Health check ----
@app.route('/api/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok', 'time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')})

# ---- Main ----
if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8000))
    print(f'[报价存档] 启动服务, 端口: {port}')
    app.run(host='0.0.0.0', port=port, debug=False)
