import { io } from 'socket.io-client';
import {
  captureBackendUrlFromQuery,
  getBackendBaseUrl,
  getBackendToken,
} from './backendConfig';

captureBackendUrlFromQuery();

export function createSocket(baseUrl = getBackendBaseUrl(), token = getBackendToken()) {
  const options = {
    autoConnect: true,
    reconnection: true,
    reconnectionAttempts: 20,
    reconnectionDelay: 1000,
    transports: ['websocket', 'polling'],
  };
  if (token) {
    options.auth = { token };
  }
  return io(baseUrl, options);
}

export let socket = createSocket();

export function setActiveSocketInstance(instance) {
  socket = instance;
}
