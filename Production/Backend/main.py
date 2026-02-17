from os import getenv
from flask import Flask, render_template
from flask_socketio import SocketIO
from flask_cors import CORS
from lobby import lobby
from game_room import game, register_socketio

app = Flask(__name__, static_folder='static')
app.config['SECRET_KEY'] = getenv('FLASK_SECRET_KEY', 'your-production-secret-key')

cors_resources = { r'/api/*': {'origins': ['*']} }
CORS(app, resources=cors_resources)

# Регистрируем blueprints
app.register_blueprint(lobby)
app.register_blueprint(game)

socketio = SocketIO(app, cors_allowed_origins=["*"])

# Передаём SocketIO в модуль игры
register_socketio(socketio)

@app.route('/')
def index():
    return render_template('index.html')

if __name__ == '__main__':
    socketio.run(app, allow_unsafe_werkzeug=True)