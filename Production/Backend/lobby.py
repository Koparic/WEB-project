from flask import Blueprint, request, jsonify
from sqlalchemy import desc
from werkzeug.security import check_password_hash
import DataBase
from threading import Thread
from game_room import run_game_manager


lobby = Blueprint('lobby', __name__)


@lobby.route("/api/get_rooms", methods=["GET"])
def get_rooms():
    session = DataBase.get_session()
    rooms = session.query(DataBase.Room).order_by(desc(DataBase.Room.opened_at))
    DataBase.close_session(session)
    return jsonify([
        {"id": room.id, "name": room.name, "in_game": room.in_game, "player_num": len(room.players), "is_closed": room.password_hash is not None} for room in rooms.all()
    ]), 200


@lobby.route("/api/join_room/<int:id>", methods=["POST"])
def join_room(id):
    data = request.json
    session = DataBase.get_session()
    room = session.query(DataBase.Room).filter_by(id=id)
    print(id, room.first())
    players = room.first().players
    DataBase.close_session(session)
    room = room.first()
    if room.in_game:
        print("Room is closed")
        return jsonify({"message": "Game is in process!"}), 400
    if 'username' not in data:
        print("Username is required!")
        return jsonify({"message": "Username is required!"}), 400
    if any(data['username'] == player.nickname for player in room.players):
        print("Such username is already exists in this room!", room.players)
        return jsonify({"message": "Such username is already exists in this room!"}), 400
    if room.password_hash is not None and room.password_hash != "":
        if 'password' not in data or not check_password_hash(room.password_hash, data['password'].strip()):
            return jsonify({"message": "Password is incorrect!"}), 400

    DataBase.player_add(data["username"], id)
    return jsonify({"message": "Connection...", "id": id}), 201


@lobby.route("/api/create_room", methods=["POST"])
def create_room():
    data = request.json
    if 'lobbyname' not in data:
        return jsonify({"message": "Lobby name is required!"}), 400
    if 'username' not in data:
        return jsonify({"message": "Username is required!"}), 400
    password = None
    if 'password' in data:
        password = data['password']
    id = DataBase.create_room(data['lobbyname'], password)
    # DataBase.player_add(data['username'], id)
    print('Создаю поток')
    Thread(target=run_game_manager, args=(id,)).start()
    print('Поток работает, функция закрыта')
    return jsonify({"message": "Connection...", "id": id}), 201