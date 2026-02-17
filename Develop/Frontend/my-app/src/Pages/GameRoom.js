import React, { useState, useEffect } from 'react';
import { useParams, useSearchParams, useNavigate } from 'react-router-dom';
import io from 'socket.io-client';
import Chat from '../components/Chat';
import PlayersList from '../components/PlayersList';

const GameRoom = () => {
  const { id } = useParams();
  const [searchParams] = useSearchParams();
  const username = decodeURIComponent(searchParams.get('username') || '');
  const navigate = useNavigate();

  const [gameStatus, setGameStatus] = useState('Подключение...');
  const [isConnected, setIsConnected] = useState(false);
  const [socket, setSocket] = useState(null);

  useEffect(() => {
    if (!id || !username) {
      setGameStatus('Ошибка: Недостаточно данных');
      return;
    }

    const newSocket = io('http://localhost:5000', {
      query: { room: id, username }
    });

    setSocket(newSocket);

    const handlers = {
      connect: () => {
        console.log('Connected to server!');
        setIsConnected(true);
        setGameStatus('Подготовка...');
      },
      disconnect: (reason) => {
        console.log('Соединение разорвано:', reason);
        setIsConnected(false);
        setGameStatus('Соединение потеряно');
      },
      state_change: (newStage) => setGameStatus(newStage)
    };

    Object.entries(handlers).forEach(([event, handler]) => {
      newSocket.on(event, handler);
    });

    return () => {
      Object.entries(handlers).forEach(([event, handler]) => {
        newSocket.off(event, handler);
      });
      newSocket.disconnect();
    };
  }, [id, username]);

  const handleExit = () => {
    if (socket && isConnected) {
      socket.emit('disconnect_me', {
        room_id: id,
        username: username
      });
    }
    navigate(-1);
  };

  if (!socket) {
    return <div>Ожидание подключения...</div>;
  }

  return (
    <div className="game-room">
      <nav className="navbar">
        <button onClick={handleExit}>← Выйти</button>
        <h2 className="game-status">{gameStatus}</h2>
      </nav>
      <div className="content">
        <div className="chat">
          <Chat socket={socket} room_id={id} username={username} />
        </div>
        <div>
          <PlayersList
            room_id={id}
            socket={socket}
            currentUsername={username}
          />
        </div>
      </div>
    </div>
  );
};

export default GameRoom;