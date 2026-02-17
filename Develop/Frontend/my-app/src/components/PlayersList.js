import React, { useState, useEffect, useCallback } from 'react';

const PlayersList = ({ currentUsername, room_id, socket }) => {
  const [players, setPlayers] = useState([]);
  const [selectedPlayer, setSelectedPlayer] = useState(null);
  const [sortedPlayers, setSortedPlayers] = useState([]);

  // Выделяем обработчик событий заранее
  const handleUpdate = useCallback((newPlayerList) => {
    console.log('Получен список игроков:', newPlayerList);
    setPlayers(newPlayerList);
  }, []);

  useEffect(() => {
    if (Array.isArray(players)) {
      const sorted = [...players].sort((a, b) =>
        a.status === b.status ? 0 : a.status ? -1 : 1
      );
      setSortedPlayers(sorted);
    }
  }, [players]);

  useEffect(() => {
    if (!socket) return;

    socket.on('update_players_list', handleUpdate);

    return () => {
      socket.off('update_players_list', handleUpdate);
    };
  }, [socket, handleUpdate]);

  const handleVote = (votedUsername) => {
    if (!socket || !votedUsername || votedUsername === currentUsername) {
      if (votedUsername === currentUsername) alert('Нельзя голосовать за себя!');
      return;
    }
    socket.emit('vote', {
      username: currentUsername,
      room_id,
      vote_for: votedUsername
    });
  };

  const handlePlayerClick = (player) => {
    if (!player.status || player.username === currentUsername) return;

    if (selectedPlayer?.username === player.username) {
      setSelectedPlayer(null);
    } else {
      setSelectedPlayer(player);
      handleVote(player.username);
    }
  };

  return (
    <div className="players-list">
      <h3>Список игроков</h3>
      {sortedPlayers.length > 0 ? (
        <ul>
          {sortedPlayers.map((player) => (
            <li
              key={player.username}
              onClick={() => handlePlayerClick(player)}
              className={`${!player.status ? 'dead' : ''} ${
                selectedPlayer?.username === player.username ? 'selected' : ''
              }`.trim()}
            >
              {player.username}
            </li>
          ))}
        </ul>
      ) : (
        <p>Игроки не найдены</p>
      )}
    </div>
  );
};

export default PlayersList;