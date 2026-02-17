from collections import Counter

from enum import Enum as pyEnum
from sqlalchemy import create_engine, Column, Integer, String, ForeignKey, Boolean, DateTime, Enum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker
from werkzeug.security import generate_password_hash

from datetime import datetime, timedelta
import asyncio



Base = declarative_base()

class GamePhase(pyEnum):
    LOBBY = "lobby"
    DAY = "day"
    NIGHT = "night"
    OFF = "off"

class Room(Base):
    __tablename__ = 'rooms'

    id = Column(Integer, primary_key=True, autoincrement=True, nullable=False)
    name = Column(String(50), nullable=False)
    password_hash = Column(String(300))
    is_active = Column(Boolean, default=True)
    in_game = Column(Boolean, default=False)
    opened_at = Column(DateTime, default=datetime.now())
    current_state = Column(Enum(GamePhase, name="game_phase"), default=GamePhase.LOBBY)

    # Связь с игроками
    players = relationship("Player", back_populates="room", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Room(id={self.id}, name='{self.name}', player_count={len(self.players)})>"


class Player(Base):
    __tablename__ = 'players'

    id = Column(Integer, primary_key=True, autoincrement=True, nullable=False)
    nickname = Column(String(100), nullable=False)
    role = Column(String(20))
    sid = Column(String(100))
    is_alive = Column(Boolean, default=True)
    voted_for = Column(String(100))
    # Внешний ключ на комнату
    room_id = Column(Integer, ForeignKey('rooms.id'), nullable=False)
    room = relationship("Room", back_populates="players")

    def __repr__(self):
        return f"<Player(id={self.id}, nickname='{self.nickname}', role='{self.role}, sid={self.sid}')>"


# Создание движка и таблиц
engine = create_engine('sqlite:///active_rooms.db',
    connect_args={"timeout": 20})
Base.metadata.create_all(engine)

# Фабрика сессий
SessionLocal = sessionmaker(bind=engine)

async def empty_room_cleaner():
    print("empty_room_cleaner начал работу")
    while True:
        s = SessionLocal()
        now = datetime.now()
        print(f"[{now}] Запуск проверки комнат...")
        # Логика чистки
        try:
            rooms = s.query(Room).all()
            print(len(rooms))
            for room in rooms:
                if len(room.players) == 0 and (now - room.opened_at) > timedelta(seconds=120):
                    s.delete(room)
            s.commit()
            s.close()
        except Exception as e:
            print(str(e))
        finally:
            s.close()
        # Пауза перед следующей проверкой
        await asyncio.sleep(60)


def get_session():
    """Возвращает новую сессию."""
    print("New session opened!")
    return SessionLocal()


def close_session(session):
    """Закрывает сессию с коммитом."""
    print("Session closed!")
    session.commit()
    session.close()

def create_Room(name, password=None):
    new_room = Room(name=name, opened_at=datetime.now(), password_hash=(generate_password_hash(password.strip()) if password else None))
    session = SessionLocal()
    session.add(new_room)
    session.commit()
    id = new_room.id
    session.close()

    return id

def player_add(name, room_id):
    print("adding player "+name+" in room", room_id)
    new_player = Player(nickname=name, room_id=room_id)
    session = SessionLocal()
    session.add(new_player)
    session.commit()
    session.close()

def update_sid(name, room_id, sid):
    session = SessionLocal()
    player = session.query(Player).filter_by(nickname=name, room_id=room_id).first()
    if player:
        player.sid = sid
        if sid is None:
            player.is_alive=False
        session.commit()
    session.close()

# def player_by_sid(sid):
#     session = SessionLocal()
#     player = session.query(Player).filter_by(sid=sid).first()
#     print(player)
#     session.commit()
#     session.close()
#     return player

def vote_register(room_id, nickname, voting_for):
    session = SessionLocal()
    player = session.query(Player).filter_by(room_id=room_id, nickname=nickname).first()
    if not player:
        raise ValueError(f"Игрок с ID {room_id} не найден")
    # Увеличиваем счётчик голосов (предполагаем, что поле существует)
    player.voted_for = voting_for
    print(f'Был зарегестрирован голос {nickname} за {voting_for}')
    session.commit()
    session.close()

def get_player_list(room_id):
    session = SessionLocal()
    players = session.query(Player).filter_by(room_id=room_id).all()
    players = [
    {
        'id': player.id,
        'username': player.nickname,
        'status': player.is_alive
    } for player in players]
    session.close()
    return players


def calculate_voting_winner(room_id):
    session = SessionLocal()
    try:
        print("Обработка голосования")
        cur_stage = session.query(Room).filter_by(id=room_id).first().current_state
        alive_players = None
        id = session.query(Player).filter_by(room_id=room_id).first().id
        if cur_stage is GamePhase.NIGHT:
            alive_players = (
                session.query(Player)
                .filter_by(room_id=room_id, is_alive=True, role='Мафия')
                .all()
            )
        else:
            alive_players = (
                session.query(Player)
                .filter_by(room_id=room_id, is_alive=True)
                .all()
            )
        votes = []
        for player in alive_players:
            if player.voted_for and player.voted_for.strip():
                votes.append(player.voted_for.strip())
                player.voted_for = None

        if not votes:
            alive_players[0].is_alive = False
            id = alive_players[0].id
            print("результат", alive_players[0])
            session.commit()
            session.close()
            return id

        vote_counts = Counter(votes)
        winner, winner_votes = vote_counts.most_common(1)[0]

        max_votes = winner_votes
        tied_players = [
            player for player, count in vote_counts.items()
            if count == max_votes
        ]

        if len(tied_players) > 1:
            winner = session.query(Player).filter_by(room_id=room_id, nickname=tied_players[0]).first()
            winner.is_alive = False
            id = winner.id
            print("результат", winner)
            session.commit()
            session.close()
            return id

        winner = session.query(Player).filter_by(room_id=room_id, nickname=winner).first()
        winner.is_alive = False
        id = winner.id
        print("результат", winner)
        session.commit()
        session.close()
        return id

    except Exception as e:
        print(f"Неожиданная ошибка при подсчёте голосов: {e}")
        return id
    finally:
        session.close()
