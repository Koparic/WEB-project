import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import ApiService from '../Services/Api';
import '../styles.css';

const RoomCard = ({ id, name, in_game, player_num, is_closed }) => {
  const navigate = useNavigate();
  const [showModal, setShowModal] = useState(false);
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [responseMessage, setResponseMessage] = useState('');

  const handleJoinRoom = async (event) => {
    event.preventDefault();
    try {
      const data = await ApiService.joinRoom(username, id, password)
      setResponseMessage(data.message);
      if (data.id)
        console.log(data.id, data.message)
        navigate(`/room/${data.id}?username=${encodeURIComponent(username)}`);
    } catch (error) {
      setResponseMessage(error.message);
    }
  };

  const handleCloseModal = () => {
    setShowModal(false);
  };

 return (
  <div>
    <div onClick={() => setShowModal(!in_game)} className="room-card">
      <h3>{name}</h3>
      <p>Игроки: {player_num}</p>
      <p>Открыта: {!is_closed ? 'Да' : 'Нет'}</p>
      <p>В процессе игры: {in_game ? 'Да' : 'Нет'}</p>

      {in_game && (
        <p>Игра в процессе, нельзя подключиться</p>
      )}

    </div>
    
      {showModal && (
        <div className="modal-container">
          <div className="modal-content">
            <span className="close-modal" onClick={handleCloseModal}>×</span>
            <h2>Вход в комнату</h2>
            <div className="container">
            <form onSubmit={handleJoinRoom}>
              <input
                type="text"
                placeholder="Ваш никнейм"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                required
              />
              {is_closed && (
                <input
                  type="password"
                  placeholder="Пароль комнаты"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                />
              )}
              <button type="submit">Присоединиться</button>
              {responseMessage && <p>{responseMessage}</p>}
            </form>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default RoomCard;