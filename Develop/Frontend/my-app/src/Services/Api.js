import axios from 'axios';

const baseUrl = 'http://127.0.0.1:5000/api/';


class ApiService {
  static async createRoom(username, lobbyname, password) {
    try {
      const response = await axios.post(`${baseUrl}create_room`, {
        username,
        lobbyname,
        password: password || undefined
      });
      return response.data;
    } catch (error) {
      throw new Error(error.response?.data?.message || 'Error creating room');
    }
  }

  static async fetchRooms() {
  try {
    const response = await axios.get(`${baseUrl}get_rooms`);
    return response.data;
  } catch (err) {
    console.error(err.message);
    throw err;
  }
  }

  static async joinRoom(username, id, password) {
    try {
      const response = await axios.post(`${baseUrl}join_room/${id}`, {
        username,
        password: password
      });
      return response.data;
    } catch (error) {
      throw new Error(error.response?.data?.message || 'Error creating room');
    }
  }
}

export default ApiService;