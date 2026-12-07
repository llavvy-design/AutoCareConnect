
import axios from 'axios';

const api = axios.create({
  baseURL: 'http://127.0.0.1:8000/api/',
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const checkBackendConnection = async () => {
  const response = await api.get('');
  return response.data;
};

export default api;
