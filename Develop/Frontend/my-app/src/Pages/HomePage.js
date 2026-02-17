import React from 'react';
import Header from '../components/Header';
import RoomList from '../components/RoomList';

const HomePage = () => {
    return (
      <>
        <Header totalPlayers={50} activeRooms={10} />
        <RoomList />
      </>
    );
};

export default HomePage;