import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import HomePage from './Pages/HomePage';
import GameRoom from './Pages/GameRoom';

function App() {
  return (
    <Router>
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/room/:id" element={<GameRoom />} />
      </Routes>
    </Router>
  );
}

export default App;