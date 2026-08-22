const SERVER = 'http://127.0.0.1:8799';

async function postJSON(path, body) {
  const r = await fetch(SERVER + path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body)
  });
  return r.json();
}

function ping() {
  postJSON('/api/ext-ping', {}).catch(() => {});
}

chrome.runtime.onInstalled.addListener(() => ping());
chrome.runtime.onStartup.addListener(() => ping());

chrome.runtime.onMessage.addListener((msg, sender) => {
  if (!msg || msg.type !== 'grab' || !sender.tab || !msg.gq) return;
  const tid = sender.tab.id;
  (async () => {
    // Day THANG len, khong doc job ra gop o day nua. Hai tab (anh + video)
    // xong gan nhu cung luc, nen doc-roi-ghi o phia extension la mot cu dua:
    // ca hai cung doc truoc khi ai kip ghi thi ban ghi sau xoa mat ket qua
    // cua ban truoc. Server gop, va no chi co mot luong.
    const body = { q: String(msg.gq) };
    if (msg.images) body.images = msg.images;
    if (msg.videos) body.videos = msg.videos;
    try { await postJSON('/api/ext-results', body); ping(); }
    catch (e) {}
    try { await chrome.tabs.remove(tid); } catch (e) {}
  })();
});
