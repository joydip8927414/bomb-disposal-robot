const BACKEND_URL_STORAGE_KEY = 'rover-backend-url';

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

export function captureBackendUrlFromQuery() {
  if (typeof window === 'undefined') return null;
  try {
    const params = new URLSearchParams(window.location.search);
    const paramUrl = normalizeBaseUrl(params.get('api') || params.get('backend'));
    if (paramUrl && isValidHttpUrl(paramUrl)) {
      localStorage.setItem(BACKEND_URL_STORAGE_KEY, paramUrl);
      params.delete('api');
      params.delete('backend');
      const nextSearch = params.toString();
      const nextHref = `${window.location.pathname}${nextSearch ? `?${nextSearch}` : ''}${window.location.hash}`;
      window.history.replaceState({}, '', nextHref);
      return paramUrl;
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
