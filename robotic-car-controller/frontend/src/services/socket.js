import { io } from 'socket.io-client';
import { captureBackendUrlFromQuery, getBackendBaseUrl } from './backendConfig';

captureBackendUrlFromQuery();

export function createSocket(baseUrl = getBackendBaseUrl()) {
  return io(baseUrl, {
    autoConnect: true,
    reconnection: true,
    reconnectionAttempts: 20,
    reconnectionDelay: 1000,
    transports: ['websocket', 'polling'],
  });
}

export let socket = createSocket();

export function setActiveSocketInstance(instance) {
  socket = instance;
}
