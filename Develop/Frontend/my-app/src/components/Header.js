import React, { useState } from 'react';
import CreateRoomForm from './CreateRoomForm';

const Header = ({ totalPlayers, activeRooms }) => {
  const [showModal, setShowModal] = useState(false);

  const openModal = () => {
    setShowModal(true);
  };

  const closeModal = () => {
    setShowModal(false);
  };

  return (
    <header className="header">
      <img src="/logo.jpeg" alt="Logo" className="logo" />
      <div className="info-panel">
        <span><h1 className='site-header'>Mafia Online </h1><small>Без регистрации и маминой карты.</small></span>
      </div>
      <button className="btn-create" onClick={openModal}>Создать комнату</button>

      {showModal && (
        <div className="modal-container">
          <div className="modal-content">
            <span className="close-modal" onClick={closeModal}>×</span>
            <CreateRoomForm />
          </div>
        </div>
      )}
    </header>
  );
};

export default Header;