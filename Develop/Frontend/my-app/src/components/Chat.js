import React, { useState, useEffect } from 'react';

const Chat = ({ socket, room_id, username }) => {
  const [messages, setMessages] = useState([]);
  const [message, setCurrentMessage] = useState('');

  useEffect(() => {
    if (!socket) return;

    socket.on('new_chat_message', (data) => {
      setMessages(prevMsgs => [...prevMsgs, data]);
    });

    socket.on('new_server_message', (data) => {
      console.log('Серверное сообщение:', data);
      setMessages(prevMsgs => [...prevMsgs, data]);
    });

    return () => {
      socket.off('new_chat_message');
      socket.off('new_server_message');
    };
  }, [socket]);

  const sendMessage = (e) => {
    e.preventDefault();
    if (message.trim()) {
      socket.emit('send_message', {
        room_id: room_id,
        username: username,
        message: message
      });
      setCurrentMessage('');
    }
  };

  return (
    <div className="chat">
      <ul className="messages">
        {messages.map((msg, idx) => (
          <li key={idx} className={`message ${msg.phase}`}>
            <span className="timestamp">
              {new Date(msg.timestamp).toLocaleTimeString()}
            </span>
            <strong> {msg.username} : </strong> {msg.message}
          </li>
        ))}
      </ul>
      <form onSubmit={sendMessage}>
        <input
          type="text"
          value={message}
          onChange={(e) => setCurrentMessage(e.target.value)}
          placeholder="Введите сообщение..."
        />
        <button type="submit">Отправить</button>
      </form>
    </div>
  );
};

export default Chat;
