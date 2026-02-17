import React, { useState, useEffect } from 'react';
import RoomCard from './RoomCard';
import ApiService from '../Services/Api';
import '../styles.css';

const RoomList = () => {
  const [rooms, setRooms] = useState([]);

  useEffect(() => {
    ApiService.fetchRooms().then(data => setRooms(data));
  }, []);

  return (
    <section className="room-list">
      {rooms.map((room) => (
        <RoomCard key={room.id} {...room} />
      ))}
    </section>
  );
};

export default RoomList;