importScripts('api.js');

const STUDIO = 'https://www.tiktok.com/tiktokstudio/upload';
let running = false;

async function studioTab(open = true) {
  const win = await chrome.windows.getLastFocused({populate: true,
    windowTypes: ['normal']});
  const localTabs = (win?.tabs || []).filter(t =>
    /^https:\/\/(www\.)?tiktok\.com\//i.test(t.url || ''));
  let tab = localTabs.find(t => /tiktokstudio|creator-center|upload/i.test(t.url || ''));
  if (!tab && open) tab = await chrome.tabs.create({url: STUDIO, active: true,
                                                     windowId: win?.id});
  if (!tab) return null;
  if (open) {
    await chrome.windows.update(tab.windowId, {focused: true});
    await chrome.tabs.update(tab.id, {active: true});
  }
  return tab;
}

async function waitMessage(tabId, message, timeout = 120000) {
  const end = Date.now() + timeout;
  let last;
  while (Date.now() < end) {
    try {
      const answer = await chrome.tabs.sendMessage(tabId, message);
      if (answer) return answer;
    } catch (e) { last = e; }
    await new Promise(r => setTimeout(r, 800));
  }
  throw last || new Error('Không kết nối được với tab TikTok Studio');
}

async function waitTabComplete(tabId, timeout = 90000) {
  const end = Date.now() + timeout;
  while (Date.now() < end) {
    const tab = await chrome.tabs.get(tabId);
    if (tab.status === 'complete') return tab;
    await new Promise(r => setTimeout(r, 500));
  }
  throw new Error('TikTok Studio tải trang quá thời gian');
}

async function verifyConnection(activate = false) {
  const instanceId = await getInstanceId();
  const tab = await studioTab(activate);
  if (!tab) {
    await post('/api/tiktok/connect-status', {instance_id: instanceId,
      studio_reachable: false, logged_in: false, verified: true,
      reason: 'Chưa mở TikTok Studio'});
    return {connected: false};
  }
  const status = await waitMessage(tab.id, {type: 'TT_STATUS'});
  return post('/api/tiktok/connect-status', {instance_id: instanceId,
    studio_reachable: true, logged_in: status.logged_in,
    detected_username: status.detected_username, verified: true,
    reason: status.captcha ? 'TikTok yêu cầu xác minh'
      : (!status.logged_in ? 'TikTok Studio chưa đăng nhập.' : '')});
}

async function setFile(tabId, path) {
  const target = {tabId};
  await chrome.debugger.attach(target, '1.3');
  try {
    await chrome.debugger.sendCommand(target, 'DOM.enable');
    const end = Date.now() + 90000;
    let fileNode = null;
    while (Date.now() < end && !fileNode) {
      const {nodes} = await chrome.debugger.sendCommand(target,
        'DOM.getFlattenedDocument', {depth: -1, pierce: true});
      fileNode = (nodes || []).find(node => {
        if (String(node.nodeName || '').toLowerCase() !== 'input') return false;
        const attrs = node.attributes || [];
        for (let i = 0; i < attrs.length; i += 2) {
          if (String(attrs[i]).toLowerCase() === 'type'
              && String(attrs[i + 1]).toLowerCase() === 'file') return true;
        }
        return false;
      });
      if (!fileNode) await new Promise(r => setTimeout(r, 700));
    }
    if (!fileNode) throw new Error('Không tìm thấy ô chọn video trên TikTok Studio sau 90 giây');
    await chrome.debugger.sendCommand(target, 'DOM.setFileInputFiles', {
      backendNodeId: fileNode.backendNodeId, files: [path]});
  } finally {
    try { await chrome.debugger.detach(target); } catch (_) {}
  }
}

function attrsOf(node) {
  const out = {};
  const attrs = node.attributes || [];
  for (let i = 0; i < attrs.length; i += 2) {
    out[String(attrs[i]).toLowerCase()] = String(attrs[i + 1] || '');
  }
  return out;
}

async function fillCaptionDeep(tabId, value) {
  const target = {tabId};
  await chrome.debugger.attach(target, '1.3');
  try {
    await chrome.debugger.sendCommand(target, 'DOM.enable');
    await chrome.debugger.sendCommand(target, 'Runtime.enable');
    const end = Date.now() + 4 * 60 * 1000;
    let picked = null;
    while (Date.now() < end && !picked) {
      const {nodes} = await chrome.debugger.sendCommand(target,
        'DOM.getFlattenedDocument', {depth: -1, pierce: true});
      const candidates = [];
      for (const node of nodes || []) {
        const attrs = attrsOf(node);
        const name = String(node.nodeName || '').toLowerCase();
        const editable = attrs.contenteditable === 'true';
        const textInput = (name === 'textarea' || name === 'input')
          && /caption|description|mô tả/i.test(
            `${attrs.placeholder || ''} ${attrs['aria-label'] || ''}`);
        if (!editable && !textInput) continue;
        const hint = `${attrs['data-e2e'] || ''} ${attrs['data-testid'] || ''} `
          + `${attrs['aria-label'] || ''} ${attrs.placeholder || ''} ${attrs.class || ''}`;
        let score = /caption|description|mô tả/i.test(hint) ? 20 : 0;
        if (attrs.role === 'textbox') score += 5;
        if (/ProseMirror|DraftEditor/i.test(attrs.class || '')) score += 4;
        candidates.push({node, score});
      }
      candidates.sort((a, b) => b.score - a.score);
      if (candidates[0]?.score > 0 || candidates.length === 1) picked = candidates[0]?.node;
      if (!picked) await new Promise(r => setTimeout(r, 800));
    }
    if (!picked) throw new Error('Không nhận diện được ô caption sau 4 phút');
    const {object} = await chrome.debugger.sendCommand(target, 'DOM.resolveNode',
      {backendNodeId: picked.backendNodeId});
    await chrome.debugger.sendCommand(target, 'Runtime.callFunctionOn', {
      objectId: object.objectId,
      functionDeclaration: `function(value) {
        this.focus();
        if ('value' in this) {
          const proto = this.tagName === 'TEXTAREA' ? HTMLTextAreaElement.prototype
            : HTMLInputElement.prototype;
          const setter = Object.getOwnPropertyDescriptor(proto, 'value')?.set;
          if (setter) setter.call(this, value); else this.value = value;
        } else {
          this.textContent = '';
          document.execCommand('insertText', false, value);
          if (!this.textContent) this.textContent = value;
        }
        this.dispatchEvent(new InputEvent('input', {bubbles:true, inputType:'insertText', data:value}));
        this.dispatchEvent(new Event('change', {bubbles:true}));
        this.blur();
        return true;
      }`,
      arguments: [{value: String(value || '')}],
      returnByValue: true,
      awaitPromise: true
    });
  } finally {
    try { await chrome.debugger.detach(target); } catch (_) {}
  }
}

async function sendResult(job, lease, result) {
  return post('/api/tiktok/result', {job_id: job.id, lease_token: lease,
    status: result.status, error: result.error || ''});
}

async function execute(jobId, action) {
  if (running) throw new Error('Đang xử lý một video khác');
  running = true;
  let claimed;
  try {
    const connection = await verifyConnection(true);
    if (!connection.connection?.connected) throw new Error('Chưa kết nối đúng tài khoản TikTok');
    const instanceId = await getInstanceId();
    const endpoint = action === 'schedule' ? '/api/tiktok/schedule-on-tiktok' : '/api/tiktok/publish-now';
    claimed = await post(endpoint, {job_id: jobId, instance_id: instanceId});
    const {job, lease_token: lease} = claimed;
    const tab = await studioTab(true);
    if (!/tiktokstudio\/upload/i.test(tab.url || '')) {
      await chrome.tabs.update(tab.id, {url: STUDIO});
      await waitTabComplete(tab.id);
      await new Promise(r => setTimeout(r, 1000));
    }
    await post('/api/tiktok/heartbeat', {job_id: job.id, lease_token: lease,
      status: 'opening_studio'});
    await waitMessage(tab.id, {type: 'TT_STATUS'});
    await setFile(tab.id, job.video_path);
    await post('/api/tiktok/heartbeat', {job_id: job.id, lease_token: lease,
      status: 'uploading'});
    await fillCaptionDeep(tab.id, job.caption || job.video_name || '');
    await post('/api/tiktok/heartbeat', {job_id: job.id, lease_token: lease,
      status: action === 'schedule' ? 'scheduling_on_tiktok' : 'processing'});
    const pulse = setInterval(() => post('/api/tiktok/heartbeat', {
      job_id: job.id, lease_token: lease,
      status: action === 'schedule' ? 'scheduling_on_tiktok' : 'processing'
    }).catch(() => {}), 60000);
    try {
      const finished = await waitMessage(tab.id, {type: 'TT_FINISH', job},
                                         16 * 60 * 1000);
      return sendResult(job, lease, finished);
    } finally { clearInterval(pulse); }
  } catch (e) {
    if (claimed) {
      try { await sendResult(claimed.job, claimed.lease_token,
        {status: 'failed_retryable', error: e.message}); } catch (_) {}
    }
    throw e;
  } finally { running = false; }
}

async function checkCommands() {
  if (running) return;
  const data = await api('/api/tiktok/queue');
  const waiting = new Set(['queued', 'failed_retryable', 'manual_action_required',
    'login_required', 'account_mismatch', 'captcha_required']);
  const now = Date.now();
  const job = (data.items || []).find(item => {
    if (!item.requested_action || !waiting.has(item.status)) return false;
    if (item.requested_action === 'publish_now') return true;
    return item.requested_action === 'schedule'
      && Number.isFinite(Date.parse(item.scheduled_at))
      && Date.parse(item.scheduled_at) <= now;
  });
  if (!job) return;
  // Lenh van nam trong backend neu Chrome/TikTok dang disconnect. Khong xoa,
  // khong bao fail; lan poll sau se thu lai khi tai khoan connected.
  if (!data.connection?.connected) {
    // Chỉ khi đã có lệnh đến hạn mới chủ động mở Studio.
    await verifyConnection(true).catch(() => {});
    return;
  }
  // Lịch nằm trên máy: tới giờ mới upload và chọn Now trên TikTok Studio.
  await execute(job.id, 'publish_now');
}

chrome.runtime.onInstalled.addListener(() => {
  chrome.alarms.create('connection', {periodInMinutes: 2});
  chrome.alarms.create('commands', {periodInMinutes: 0.5});
  getInstanceId();
});
chrome.runtime.onStartup.addListener(() => {
  chrome.alarms.create('connection', {periodInMinutes: 2});
  chrome.alarms.create('commands', {periodInMinutes: 0.5});
  checkCommands().catch(() => {});
});
chrome.alarms.onAlarm.addListener(alarm => {
  if (alarm.name === 'connection') verifyConnection(false).catch(() => {});
  if (alarm.name === 'commands') checkCommands().catch(() => {});
});

chrome.runtime.onMessage.addListener((msg, _sender, reply) => {
  (async () => {
    if (msg.type === 'PAIR') {
      const result = await post('/api/tiktok/pair', {code: msg.code});
      await chrome.storage.local.set({publisherToken: result.token});
      return result;
    }
    if (msg.type === 'CONNECT') return verifyConnection(true);
    if (msg.type === 'BIND') return post('/api/tiktok/bind-account', {username: msg.username});
    if (msg.type === 'QUEUE') {
      const data = await api('/api/tiktok/queue');
      checkCommands().catch(() => {});
      return data;
    }
    if (msg.type === 'ARM_SCHEDULE') {
      return post('/api/tiktok/arm-schedule', {job_id: msg.jobId});
    }
    if (msg.type === 'EXECUTE') return execute(msg.jobId, msg.action);
    throw new Error('Lệnh extension không hợp lệ');
  })().then(reply).catch(e => reply({ok: false, error: e.message}));
  return true;
});
