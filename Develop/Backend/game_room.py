from flask import Blueprint, jsonify, request, session
from flask_socketio import join_room, emit, leave_room
import random
from datetime import datetime
import DataBase
import asyncio

from DataBase import Player

game = Blueprint('game', __name__)
socketio = None

ROLES = {
    'innocent': 0.7,
    'mafia': 0.3,
    # 'sherif': 0.05,
    # 'doctor': 0.05
}

PhaseDurations = {
    'day' : 60 * 2,
    'night' : 60 * 2,
    'off' : 60 * 2
}

def assign_roles(players):
    """Распределение ролей среди игроков"""
    n = len(players)
    if n < 4:
        raise ValueError("Минимум 4 игрока")

    mafia_count = max(1, int(n * ROLES['mafia']))
    # sheriff_count = 1 if n >= 6 else 0
    # doctor_count = 1 if n >= 5 else 0
    civil_count = n - mafia_count # - sheriff_count - doctor_count

    roles = (
            ['Мафия'] * mafia_count +
            # ['sherif'] * sheriff_count +
            # ['doctor'] * doctor_count +
            ['Мирный Житель'] * civil_count
    )
    random.shuffle(roles)

    return dict(zip(players, roles))


def update_player_list(room_id, socketio):
    player_list = DataBase.get_player_list(room_id)
    print("list Uplated")
    socketio.emit('update_players_list', player_list, to=str(room_id))

def start_game(room_id):
    session = DataBase.get_session()
    room = session.query(DataBase.Room).filter_by(id=room_id).first()
    players = [p.nickname for p in room.players]
    room.in_game = True
    role_map = assign_roles(players)
    for player in room.players:
        player.is_alive = True
        player.role = role_map[player.nickname]
        socketio.emit('new_server_message', {'message': f"Игра началась!\nВаша роль: {player.role.capitalize()}\nЖелаем удачи!",'username':'Server',
                                'timestamp': datetime.now().isoformat()
        }, to=player.sid)
    room.current_state = DataBase.GamePhase.DAY
    socketio.emit('state_change', str(DataBase.GamePhase(room.current_state).value), to=str(room_id))
    DataBase.close_session(session)

def run_game_manager(room_id):
    try:
        asyncio.run(game_manager(room_id))
    except Exception as e:
        print("Ошибка в асинхронном менджере", str(e))
# Контроллер смены состояний/обработки голосований
async def game_manager(room_id):
    last_state = DataBase.GamePhase.DAY
    await asyncio.sleep(20)
    socketio.emit('new_server_message', {'message': "Для начала игры, требуется не менее 4 игроков.\nЕсли через 5 минут игроки не наберутся,\nлобби будет расформировано.",'username':'Server',
                                'timestamp': datetime.now().isoformat()},to=str(room_id))
    await asyncio.sleep(60)
    session = DataBase.get_session()
    room = session.query(DataBase.Room).filter_by(id=room_id).first()
    if len(room.players) < 4:
        room.current_state = DataBase.GamePhase.OFF
        DataBase.close_session(session)
    else:
        DataBase.close_session(session)
        start_game(room_id)
        socketio.emit('new_server_message',
                      {'message': f"Все жители расселились и приступили к работе. Начинается день!",
                       'username': 'Server',
                                'timestamp': datetime.now().isoformat()
                       }, to=str(room_id))
        session = DataBase.get_session()
        last_state = session.query(DataBase.Room).filter_by(id=room_id).first().current_state
        DataBase.close_session(session)
        
        await asyncio.sleep(PhaseDurations[DataBase.GamePhase(last_state).value])
        
        session = DataBase.get_session()
        room = session.query(DataBase.Room).filter_by(id=room_id).first()
        room.current_state = DataBase.GamePhase.NIGHT
        last_state = room.current_state
        socketio.emit('state_change', str(DataBase.GamePhase(room.current_state).value), to=str(room_id))
        DataBase.close_session(session)
        socketio.emit('new_server_message', {
            'message': "Наступает ночь, просыпается мафия.\nУ мафии есть 2 минуты, чтобы решить, \nкто будет их следующей жертвой!",
            'username': 'Server',
                                'timestamp': datetime.now().isoformat()}, to=str(room_id))
        
        await asyncio.sleep(PhaseDurations[DataBase.GamePhase(last_state).value])
        
    while True:
        session = DataBase.get_session()
        room = session.query(DataBase.Room).filter_by(id=room_id).first()
        if room.current_state == DataBase.GamePhase.OFF:
            # for player in room.players:
            #     if player.sid:
            #         leave_room(room_id, player.sid)
            socketio.emit('state_change', "Игра отменена", to=str(room_id))
            session.delete(room)
            session.commit()
            session.close()
            return
        elif room.current_state == DataBase.GamePhase.DAY:
            max_voited_player = session.query(DataBase.Player).filter_by(id=DataBase.calculate_voting_winner(room_id)).first()
            print('Результат голосования:', max_voited_player.nickname)
            socketio.emit('new_server_message', {'message':"ВЫ ИЗГНАНЫ\nДалее вы не сможете отправлять сообщения, пока игра не закончится.",'username':'Server',
                                'timestamp': datetime.now().isoformat()}, to=max_voited_player.sid)
            room.current_state = DataBase.GamePhase.NIGHT
            last_state = room.current_state
            socketio.emit('state_change', str(DataBase.GamePhase(room.current_state).value), to=str(room_id))
            socketio.emit('new_server_message', {'message': f"Игрок {max_voited_player.nickname} был изгнан из города!\nНаступает ночь, просыпается мафия.\nУ мафии есть 2 минуты, чтобы решить, \nкто будет их следующей жертвой!",'username':'Server',
                                'timestamp': datetime.now().isoformat()}, to=str(room_id))
            session.commit()
        elif room.current_state == DataBase.GamePhase.NIGHT:
            max_voited_player = session.query(DataBase.Player).filter_by(id=DataBase.calculate_voting_winner(room_id)).first()
            print('Результат голосования:', max_voited_player.nickname)
            socketio.emit('new_server_message', {'message':"ПОМЕР\nДалее вы не сможете отправлять сообщения, пока игра не закончится.",'username':'Server',
                                'timestamp': datetime.now().isoformat()}, to=max_voited_player.sid)
            room.current_state = DataBase.GamePhase.DAY
            last_state = room.current_state
            socketio.emit('state_change', str(DataBase.GamePhase(room.current_state).value), to=str(room_id))
            socketio.emit('new_server_message', {'message': f"Наступает день, город просыпается.\nК сожалению игрок {max_voited_player.nickname} был убит этой ночью!\nУ города есть 5 минут, чтобы решить, кто будет изгнан сегодня.",'username':'Server',
                                'timestamp': datetime.now().isoformat()}, to=str(room_id))
            session.commit()
        mafia_num = 0
        innocent_num = 0
        for player in room.players:
            if player.role == "Мафия" and player.is_alive:
                mafia_num += 1
            elif player.role == "Мирный Житель" and player.is_alive:
                innocent_num += 1
        print('Мафия', mafia_num, 'Мирные', innocent_num)
        if mafia_num >= innocent_num:
            room.current_state = DataBase.GamePhase.OFF
            last_state = room.current_state
            socketio.emit('new_server_message', {'message': "В городе не осталось добропорядочных людей.\nМафия победила!",'username':'Server',
                                'timestamp': datetime.now().isoformat()}, to=str(room_id))
            socketio.emit('state_change', "Победа мафии!!!", to=str(room_id))
        elif mafia_num == 0:
            room.current_state = DataBase.GamePhase.OFF
            last_state = room.current_state
            socketio.emit('new_server_message', {'message': "В городе не осталось мафии.\nМирные жители могут спать спокойно.",'username':'Server',
                                'timestamp': datetime.now().isoformat()}, to=str(room_id))
            socketio.emit('state_change', "Победа!!! Вся мафия была изгнана!", to=str(room_id))
        DataBase.close_session(session)
        update_player_list(room_id, socketio)
        await asyncio.sleep(PhaseDurations[DataBase.GamePhase(last_state).value])


# SocketIO-события
def register_socketio(sio):
    global socketio
    socketio = sio

    @sio.on('connect')
    def connect_handler():
        sid = request.sid
        room_id = request.args.get('room')
        username = request.args.get('username')
        join_room(room_id)
        print('connect', username, room_id, sid)
        DataBase.update_sid(username, room_id, sid)
        print(f'{username} появился в городе №{room_id}')
        emit('new_server_message', {'message': f'{username} появился в городе №{room_id}','username':'Server',
                                'timestamp': datetime.now().isoformat()}, to=room_id)
        emit('connected', {'message': 'Welcome'}, to=sid)
        update_player_list(room_id, sio)

    @sio.on('disconnect_me')
    def handle_disconnect_me(data):
        session = DataBase.get_session()
        try:
            player = session.query(Player).filter_by(sid=request.sid).first()
            if not player:
                player = session.query(Player).filter_by(
                    nickname=data['username'], room_id=data['username']
                ).first()

            if player:
                player.is_alive = False
                if player.room.current_state == DataBase.GamePhase.LOBBY:
                    session.delete(player)
                    session.commit()
                DataBase.close_session(session)
                DataBase.update_sid(data['username'], data['username'], None)

                emit('new_server_message', {
                    'username': 'Server',
                    'room_id': data['username'],
                    'message': f'{data['username']} покинул комнату',
                    'timestamp': datetime.now().isoformat()
                }, to=data['room_id'])

                leave_room(data['room_id'], request.sid)
                print(f'{data['username']} покинул комнату')
            DataBase.close_session(session)

        except Exception as e:
            print(str(e))
            session.rollback()
        finally:
            if session:
                session.close()
            update_player_list(data['room_id'], sio)
    #
    # @sio.on('disconnect')
    # def handle_disconnect():
    #     sid = request.sid
    #     session = DataBase.get_session()
    #     player = None
    #     try:
    #         player = DataBase.player_by_sid(sid)
    #         if not player:
    #             return
    #
    #         player.is_alive = False
    #         if player.room.current_state == DataBase.GamePhase.LOBBY:
    #             session.delete(player)
    #         else:
    #             DataBase.update_sid(player.nickname, player.room_id, None)
    #             emit('player_left', {
    #                 'username': player.nickname,
    #                 'room_id': player.room_id,
    #                 'message': f'{player.nickname} покинул комнату'
    #             }, to=player.room_id)
    #             leave_room(player.room_id, sid)
    #     except Exception as e:
    #         print(str(e))
    #     finally:
    #         DataBase.close_session(session)


    @sio.on('vote')
    def handle_vote(data):
        DataBase.update_sid(data['username'], data['room_id'], request.sid)
        DataBase.vote_register(data['room_id'], data['username'], data['vote_for'])

    @sio.on('send_message')
    def handle_send_message(data):
        room_id = data['room_id']
        username = data['username']
        message = data['message'].strip()
        DataBase.update_sid(username, room_id, request.sid)
        session = DataBase.get_session()
        try:
            room = session.query(DataBase.Room).filter_by(id=room_id).first()
            if not room:
                print(f'Комната не найдена')
                emit('error', {'message': 'Комната не найдена'})
                return

            phase = room.current_state
            print(phase, username, message)
            sender = session.query(DataBase.Player).filter_by(nickname=username, room_id=room_id).first()
            sender_role = sender.role
            if not message:
                print(f'no messege in new_chat_message {message}')
                return
            if sender.is_alive:
                if phase is DataBase.GamePhase.NIGHT:
                    # Только мафия может писать в ночной чат
                    if sender_role != 'Мафия':
                        emit('error', {'message': 'Ночью можно писать только мафии'})
                        print(f'mafia exception')
                        return

                    # Отправляем всем мафиям (включая отправителя)
                    for player in room.players:
                        if player.role == 'Мафия' and player.sid:  # проверяем наличие sid
                            emit('new_chat_message', {
                                'username': username,
                                'message': message,
                                'timestamp': datetime.now().isoformat()
                            }, to=player.sid)
                elif phase is DataBase.GamePhase.DAY:
                    print(f'new_chat_message sended')
                    emit('new_chat_message', {
                        'username': username,
                        'message': message,
                        'timestamp': datetime.now().isoformat()
                    }, to=room_id)

            if phase == DataBase.GamePhase.LOBBY or phase is DataBase.GamePhase.OFF:
                print(f'new_chat_message sended')
                emit('new_chat_message', {
                    'username': username,
                    'message': message,
                    'timestamp': datetime.now().isoformat()
                }, to=room_id)

        except Exception as e:
            print(f'Exception {e}')
            emit('error', {'message': f'Ошибка сервера: {str(e)}'})
        session.close()
