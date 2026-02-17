import React, { useState } from 'react';
import ApiService from '../Services/Api';
import { useNavigate  } from 'react-router-dom';

const CreateRoomForm = () => {
  const navigate = useNavigate();
  const [username, setUsername] = useState('');
  const [lobbyname, setLobbyname] = useState('');
  const [password, setPassword] = useState('');
  const [responseMessage, setResponseMessage] = useState('');

  const handleSubmit = async (event) => {
    event.preventDefault();
    try {
      const data = await ApiService.createRoom(username, lobbyname, password);
      setResponseMessage(data.message);
      try {
        const newData = await ApiService.joinRoom(username, data.id, password)
        setResponseMessage(newData.message);
        navigate(`/room/${newData.id}?username=${encodeURIComponent(username)}`);
      } catch (error) {
        setResponseMessage(error.message);
      }
    } catch (error) {
      setResponseMessage(error.message);
    }
  };

  return (
    <div className="container">
      <h2>Создание комнаты</h2>
      <form onSubmit={handleSubmit}>
        <label htmlFor="username">Имя игрока:</label>
        <input
          type="text"
          id="username"
          value={username}
          onChange={(e) => setUsername(e.target.value)}
          required
        /><br/>

        <label htmlFor="lobbyname">Название комнаты:</label>
        <input
          type="text"
          id="lobbyname"
          value={lobbyname}
          onChange={(e) => setLobbyname(e.target.value)}
          required
        /><br/>

        <label htmlFor="password">Пароль (не обязательно):</label>
        <input
          type="password"
          id="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
        /><br/>

        <button className='btn-create' type="submit">Создать комнату</button>
      </form>

      {responseMessage && <p>{responseMessage}</p>}
    </div>
  );
};

export default CreateRoomForm;