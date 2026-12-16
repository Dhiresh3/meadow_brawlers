from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import os
import sqlite3
from typing import Any, cast

try:
    import mysql.connector
except ImportError:
    mysql = None

try:
    from config import DB_CONFIG
except ImportError:
    DB_CONFIG = {}

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
STATIC_DIR = os.path.join(BASE_DIR, 'static')
SQLITE_PATH = os.path.join(BASE_DIR, 'game_saves.db')

app = Flask(__name__, static_folder=STATIC_DIR)
CORS(app)

def use_mysql() -> bool:
    # Only use MySQL if DB_HOST is explicitly set in environment or non-localhost in config.py
    host = os.environ.get('DB_HOST') or DB_CONFIG.get('host', '')
    return bool(host and host not in ('localhost', '127.0.0.1'))

def get_mysql_connection():
    cfg = {
        'host': os.environ.get('DB_HOST', DB_CONFIG.get('host')),
        'user': os.environ.get('DB_USER', DB_CONFIG.get('user')),
        'password': os.environ.get('DB_PASSWORD', DB_CONFIG.get('password')),
        'database': os.environ.get('DB_NAME', DB_CONFIG.get('database')),
        'port': int(os.environ.get('DB_PORT', DB_CONFIG.get('port', 3306)))
    }
    return mysql.connector.connect(**cfg)

def init_sqlite():
    conn = sqlite3.connect(SQLITE_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS game_state (
            player_id TEXT PRIMARY KEY,
            level INTEGER DEFAULT 1,
            points INTEGER DEFAULT 0,
            coins INTEGER DEFAULT 0,
            sword_level INTEGER DEFAULT 1,
            gun_level INTEGER DEFAULT 0,
            max_health INTEGER DEFAULT 100,
            food_count INTEGER DEFAULT 1,
            weapon TEXT DEFAULT 'sword'
        )
    """)
    conn.commit()
    conn.close()

if not use_mysql():
    init_sqlite()

@app.after_request
def add_no_cache_headers(response):
    response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    return response

@app.route('/')
def index():
    return send_from_directory(STATIC_DIR, 'game.html')

@app.route('/api/health', methods=['GET'])
def health():
    mode = 'mysql' if use_mysql() else 'sqlite'
    try:
        if mode == 'mysql':
            conn = get_mysql_connection()
            conn.close()
        else:
            conn = sqlite3.connect(SQLITE_PATH)
            conn.close()
        return jsonify({'status': 'ok', 'db_mode': mode, 'game_exists': os.path.exists(os.path.join(STATIC_DIR, 'game.html'))})
    except Exception as e:
        return jsonify({'status': 'error', 'db_mode': mode, 'error': str(e)}), 500

@app.route('/api/save', methods=['POST'])
def save_game():
    try:
        data = request.json or {}
        if use_mysql():
            conn = get_mysql_connection()
            cursor = conn.cursor()
            query = """
            INSERT INTO game_state 
            (player_id, level, points, coins, sword_level, gun_level, max_health, food_count, weapon)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
            level = %s, points = %s, coins = %s, sword_level = %s, gun_level = %s,
            max_health = %s, food_count = %s, weapon = %s
            """
            values = (
                data['player_id'], data['level'], data['points'], data['coins'],
                data['sword_level'], data['gun_level'], data['max_health'],
                data['food_count'], data['weapon'],
                data['level'], data['points'], data['coins'],
                data['sword_level'], data['gun_level'], data['max_health'],
                data['food_count'], data['weapon']
            )
            cursor.execute(query, values)
        else:
            conn = sqlite3.connect(SQLITE_PATH)
            cursor = conn.cursor()
            query = """
            INSERT INTO game_state 
            (player_id, level, points, coins, sword_level, gun_level, max_health, food_count, weapon)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(player_id) DO UPDATE SET
            level = excluded.level, points = excluded.points, coins = excluded.coins,
            sword_level = excluded.sword_level, gun_level = excluded.gun_level,
            max_health = excluded.max_health, food_count = excluded.food_count, weapon = excluded.weapon
            """
            values = (
                data['player_id'], data['level'], data['points'], data['coins'],
                data['sword_level'], data['gun_level'], data['max_health'],
                data['food_count'], data['weapon']
            )
            cursor.execute(query, values)

        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({'success': True, 'message': 'Game saved successfully'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/load', methods=['GET'])
def load_game():
    try:
        player_id = request.args.get('player_id', 'default_save')
        if use_mysql():
            conn = get_mysql_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT * FROM game_state WHERE player_id = %s", (player_id,))
            result = cast(dict[str, Any] | None, cursor.fetchone())
        else:
            conn = sqlite3.connect(SQLITE_PATH)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM game_state WHERE player_id = ?", (player_id,))
            row = cursor.fetchone()
            result = dict(row) if row else None

        cursor.close()
        conn.close()

        if result:
            return jsonify({
                'success': True,
                'data': {
                    'level': result['level'],
                    'points': result['points'],
                    'coins': result['coins'],
                    'sword_level': result['sword_level'],
                    'gun_level': result['gun_level'],
                    'max_health': result['max_health'],
                    'food_count': result['food_count'],
                    'weapon': result['weapon']
                }
            })
        return jsonify({'success': False, 'message': 'No save found'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/reset', methods=['POST'])
def reset_game():
    try:
        data = request.json or {}
        player_id = data.get('player_id', 'default_save')
        if use_mysql():
            conn = get_mysql_connection()
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE game_state SET
                level = 1, points = 0, coins = 0, sword_level = 1, gun_level = 0,
                max_health = 100, food_count = 1, weapon = 'sword'
                WHERE player_id = %s
            """, (player_id,))
        else:
            conn = sqlite3.connect(SQLITE_PATH)
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE game_state SET
                level = 1, points = 0, coins = 0, sword_level = 1, gun_level = 0,
                max_health = 100, food_count = 1, weapon = 'sword'
                WHERE player_id = ?
            """, (player_id,))

        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({'success': True, 'message': 'Game reset successfully'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
