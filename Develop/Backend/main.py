import asyncio
from flask import Flask, render_template
from flask_socketio import SocketIO
from flask_cors import CORS
import lobby
import game_room
import DataBase
import threading
import os

def run_cleaner():
    if os.environ.get('WERKZEUG_RUN_MAIN') == 'true':
        asyncio.run(DataBase.empty_room_cleaner())

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key'
CORS(app, resources={r"/api/*": {"origins": "http://localhost:3000"}})

# Регистрируем blueprints
app.register_blueprint(lobby.lobby)
app.register_blueprint(game_room.game)

socketio = SocketIO(app, cors_allowed_origins="*")

# Передаём SocketIO в модуль игры
game_room.register_socketio(socketio)

@app.route('/')
def index():
    return render_template('index.html')

if __name__ == '__main__':
    threading.Thread(target=run_cleaner, daemon=True).start()
    socketio.run(app, debug=True, allow_unsafe_werkzeug=True)
