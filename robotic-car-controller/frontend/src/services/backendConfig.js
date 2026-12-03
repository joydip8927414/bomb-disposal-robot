const BACKEND_URL_STORAGE_KEY = 'rover-backend-url';
const BACKEND_TOKEN_STORAGE_KEY = 'rover-backend-token';

export function normalizeBaseUrl(url) {
  return String(url || '').trim().replace(/\/+$/, '');
}

export function isValidHttpUrl(url) {
  return /^https?:\/\/[^\s/$.?#].[^\s]*$/i.test(normalizeBaseUrl(url));
}

export function getDefaultBackendUrl() {
  return normalizeBaseUrl(
    import.meta.env.VITE_API_URL ||
      import.meta.env.VITE_SOCKET_URL ||
      'http://localhost:5000'
  );
}

export function getBackendToken() {
  try {
    return (sessionStorage.getItem(BACKEND_TOKEN_STORAGE_KEY) || '').trim();
  } catch {
    return '';
  }
}

export function setBackendToken(token) {
  const clean = String(token || '').trim();
  try {
    if (clean) {
      sessionStorage.setItem(BACKEND_TOKEN_STORAGE_KEY, clean);
    } else {
      sessionStorage.removeItem(BACKEND_TOKEN_STORAGE_KEY);
    }
  } catch {}
  return clean;
}

export function clearBackendToken() {
  try {
    sessionStorage.removeItem(BACKEND_TOKEN_STORAGE_KEY);
  } catch {}
  return '';
}

export function captureBackendUrlFromQuery() {
  if (typeof window === 'undefined') return null;
  try {
    const params = new URLSearchParams(window.location.search);
    const paramUrl = normalizeBaseUrl(params.get('api') || params.get('backend'));
    const paramToken = String(params.get('token') || '').trim();
    let changed = false;

    if (paramUrl && isValidHttpUrl(paramUrl)) {
      localStorage.setItem(BACKEND_URL_STORAGE_KEY, paramUrl);
      params.delete('api');
      params.delete('backend');
      changed = true;
    }
    if (paramToken) {
      sessionStorage.setItem(BACKEND_TOKEN_STORAGE_KEY, paramToken);
      params.delete('token');
      changed = true;
    }

    if (changed) {
      const nextSearch = params.toString();
      const nextHref = `${window.location.pathname}${nextSearch ? `?${nextSearch}` : ''}${window.location.hash}`;
      window.history.replaceState({}, '', nextHref);
      return paramUrl || getBackendBaseUrl();
    }
  } catch {}
  return null;
}

export function getBackendOverrideUrl() {
  try {
    const override = normalizeBaseUrl(localStorage.getItem(BACKEND_URL_STORAGE_KEY));
    return override && isValidHttpUrl(override) ? override : '';
  } catch {
    return '';
  }
}

export function getBackendBaseUrl() {
  const override = getBackendOverrideUrl();
  return override || getDefaultBackendUrl();
}

export function setBackendOverrideUrl(url) {
  const clean = normalizeBaseUrl(url);
  if (!isValidHttpUrl(clean)) {
    throw new Error('Backend URL must be a valid http:// or https:// URL');
  }
  try {
    localStorage.setItem(BACKEND_URL_STORAGE_KEY, clean);
  } catch {}
  return clean;
}

export function clearBackendOverrideUrl() {
  try {
    localStorage.removeItem(BACKEND_URL_STORAGE_KEY);
  } catch {}
  return getDefaultBackendUrl();
}
