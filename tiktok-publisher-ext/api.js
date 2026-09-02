const SERVER = 'http://127.0.0.1:8799';

async function stored() {
  return chrome.storage.local.get(['publisherToken', 'instanceId']);
}

async function api(path, options = {}) {
  const {publisherToken} = await stored();
  const headers = {'Content-Type': 'application/json', ...(options.headers || {})};
  if (publisherToken) headers.Authorization = `Bearer ${publisherToken}`;
  const response = await fetch(SERVER + path, {...options, headers});
  let body;
  try { body = await response.json(); }
  catch (_) { body = {error: `HTTP ${response.status}`}; }
  if (!response.ok) {
    if (response.status === 404 && path.startsWith('/api/tiktok/')) {
      throw new Error('Server make_tiktok đang chạy bản cũ; hãy khởi động lại server.');
    }
    throw new Error(body.error || `HTTP ${response.status}`);
  }
  return body;
}

async function post(path, body) {
  return api(path, {method: 'POST', body: JSON.stringify(body || {})});
}

async function getInstanceId() {
  let {instanceId} = await stored();
  if (!instanceId) {
    instanceId = crypto.randomUUID();
    await chrome.storage.local.set({instanceId});
  }
  return instanceId;
}
