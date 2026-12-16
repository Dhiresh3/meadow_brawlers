from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import mysql.connector
import os
from typing import Any, cast
from config import DB_CONFIG

# Get the absolute path to the static folder
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
STATIC_FOLDER = os.path.join(BASE_DIR, '..', 'static')

app = Flask(__name__, static_folder=STATIC_FOLDER)
CORS(app)

def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)

@app.route('/')
def index():
    return send_from_directory(STATIC_FOLDER, 'game.html')

@app.route('/api/save', methods=['POST'])
def save_game():
    try:
        data = request.json
        conn = get_db_connection()
        cursor = conn.cursor()

        # Insert or update game state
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
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        query = "SELECT * FROM game_state WHERE player_id = %s"
        cursor.execute(query, (player_id,))
        result = cursor.fetchone()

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
        else:
            return jsonify({'success': False, 'message': 'No save found'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/reset', methods=['POST'])
def reset_game():
    try:
        data = request.json
        player_id = data.get('player_id', 'default_save')
        conn = get_db_connection()
        cursor = conn.cursor()

        query = """
        UPDATE game_state SET
        level = 1, points = 0, coins = 0, sword_level = 1, gun_level = 0,
        max_health = 100, food_count = 1, weapon = 'sword'
        WHERE player_id = %s
        """
        cursor.execute(query, (player_id,))
        conn.commit()
        cursor.close()
        conn.close()

        return jsonify({'success': True, 'message': 'Game reset successfully'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
