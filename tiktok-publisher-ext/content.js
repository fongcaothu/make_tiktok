/* Adapter DOM TikTok Studio. Selector nam tap trung o day de de cap nhat khi
   TikTok doi giao dien. Tuyet doi khong doc cookie/token cua trang. */

function visible(el) {
  if (!el) return false;
  const r = el.getBoundingClientRect();
  const s = getComputedStyle(el);
  return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none';
}

function norm(s) { return String(s || '').replace(/\s+/g, ' ').trim(); }

function cleanUsername(value) {
  const text = String(value || '').trim().replace(/^@/, '');
  return /^[A-Za-z0-9._]{2,24}$/.test(text) ? text.toLowerCase() : '';
}

function usernameFromDom() {
  // Khi dang o trang profile, URL la dau vet chac nhat va khong the bi nham
  // voi @mention trong caption/thong bao/noi dung de xuat.
  const current = location.pathname.match(/^\/@([A-Za-z0-9._]{2,24})(?:\/|$)/);
  if (current && cleanUsername(current[1])) return cleanUsername(current[1]);

  const candidates = [
    '[data-e2e="profile-username"]', '[data-e2e="user-unique-id"]',
    '[data-e2e="profile-menu"] a[href^="/@"]',
    '[role="menu"] a[href^="/@"]', '[role="dialog"] a[href^="/@"]'
  ];
  for (const sel of candidates) {
    for (const el of document.querySelectorAll(sel)) {
      const href = el.getAttribute('href') || '';
      const m = href.match(/\/@([A-Za-z0-9._]+)/);
      if (m && cleanUsername(m[1])) return cleanUsername(m[1]);
      for (const value of [el.textContent, el.getAttribute('aria-label'),
                           el.getAttribute('title'), el.getAttribute('alt')]) {
        const t = norm(value).match(/(?:^|\s)@([A-Za-z0-9._]{2,24})(?:\s|$)/);
        if (t && cleanUsername(t[1])) return cleanUsername(t[1]);
      }
    }
  }
  return '';
}

function username() { return usernameFromDom(); }

function avatarButton() {
  const explicit = [
    '[data-e2e*="avatar"]', '[data-e2e*="profile"]',
    'button[aria-label*="profile" i]', 'button[aria-label*="account" i]',
    'button[aria-label*="hồ sơ" i]', 'button[aria-label*="tài khoản" i]'
  ];
  for (const sel of explicit) {
    const el = [...document.querySelectorAll(sel)].find(visible);
    if (el) return el.closest('button,[role="button"]') || el;
  }
  // Fallback cho Studio 2026: avatar la anh tron o goc tren phai, khong co
  // data-e2e/aria-label. Gioi han hinh hoc chat de khong bam logo/banner.
  const images = [...document.images].filter(img => {
    if (!visible(img)) return false;
    const r = img.getBoundingClientRect();
    return r.width >= 24 && r.width <= 72 && r.height >= 24 && r.height <= 72
      && r.left > innerWidth * .72 && r.top < 160;
  });
  const img = images.sort((a, b) => b.getBoundingClientRect().left - a.getBoundingClientRect().left)[0];
  return img ? (img.closest('button,[role="button"],a') || img) : null;
}

async function detectUsername(openMenu = false) {
  let got = username();
  if (got || !openMenu) return got;
  const avatar = avatarButton();
  if (!avatar) return '';
  avatar.click();
  for (let i = 0; i < 12; i++) {
    await new Promise(r => setTimeout(r, 150));
    got = usernameFromDom();
    if (got) return got;
  }
  return '';
}

function hasCaptcha() {
  const text = norm(document.body?.innerText).toLowerCase();
  return /captcha|verify to continue|xác minh để tiếp tục|security check/.test(text);
}

function loginRequired() {
  if (/\/(?:login|signup)(?:\/|$)/i.test(location.pathname)) return true;
  return !!findByText(/^(log in|login|đăng nhập)$/i,
    'button,[role="button"],a[href*="login"]');
}

function findByText(re, selector = 'button,[role="button"]') {
  return [...document.querySelectorAll(selector)].find(
    el => visible(el) && re.test(norm(el.textContent)));
}

function setNativeValue(el, value) {
  const proto = el instanceof HTMLTextAreaElement ? HTMLTextAreaElement.prototype
    : el instanceof HTMLInputElement ? HTMLInputElement.prototype : null;
  if (proto) {
    const setter = Object.getOwnPropertyDescriptor(proto, 'value')?.set;
    if (setter) setter.call(el, value); else el.value = value;
  } else {
    el.focus();
    document.execCommand('selectAll', false);
    document.execCommand('insertText', false, value);
  }
  el.dispatchEvent(new Event('input', {bubbles: true}));
  el.dispatchEvent(new Event('change', {bubbles: true}));
}

function captionField() {
  const sels = [
    '[data-e2e="caption-editor"] [contenteditable="true"]',
    '[data-e2e*="caption"] [contenteditable="true"]',
    '[data-testid*="caption"] [contenteditable="true"]',
    '.public-DraftEditor-content[contenteditable="true"]',
    '.ProseMirror[contenteditable="true"]',
    '[contenteditable="true"][role="textbox"]',
    'textarea[placeholder*="caption" i]',
    'textarea[placeholder*="mô tả" i]',
    'textarea[placeholder*="description" i]'
  ];
  for (const sel of sels) {
    const el = [...document.querySelectorAll(sel)].find(visible);
    if (el) return el;
  }
  const editors = [...document.querySelectorAll('[contenteditable="true"]')]
    .filter(visible);
  const labelled = editors.find(el => {
    let node = el;
    for (let i = 0; node && i < 5; i++, node = node.parentElement) {
      if (/caption|description|mô tả/i.test(norm(node.textContent).slice(0, 500))) return true;
    }
    return false;
  });
  if (labelled) return labelled;
  if (editors.length === 1) return editors[0];
  return null;
}

async function waitFor(fn, timeout = 180000, step = 700) {
  const end = Date.now() + timeout;
  while (Date.now() < end) {
    const value = fn();
    if (value) return value;
    await new Promise(r => setTimeout(r, step));
  }
  throw new Error('TikTok Studio phản hồi quá thời gian chờ');
}

function dateParts(iso) {
  const d = new Date(iso);
  const parts = new Intl.DateTimeFormat('en-CA', {
    timeZone: 'Asia/Ho_Chi_Minh', year: 'numeric', month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit', hourCycle: 'h23'
  }).formatToParts(d).reduce((a, p) => (a[p.type] = p.value, a), {});
  return {date: `${parts.year}-${parts.month}-${parts.day}`,
          time: `${parts.hour}:${parts.minute}`};
}

async function prepare(job) {
  if (hasCaptcha()) return {ok: false, status: 'captcha_required', error: 'TikTok yêu cầu xác minh'};
  if (loginRequired()) return {ok: false, status: 'login_required', error: 'TikTok chưa đăng nhập'};
  const field = await waitFor(captionField, 240000);
  setNativeValue(field, job.caption || job.video_name || '');
  return {ok: true};
}

async function finish(job) {
  if (job.action === 'schedule') {
    const toggle = findByText(/^(schedule|lên lịch)$/i);
    if (!toggle) return {ok: false, status: 'manual_action_required',
      error: 'Không tìm thấy lựa chọn Lên lịch của TikTok Studio'};
    toggle.click();
    await new Promise(r => setTimeout(r, 700));
    const {date, time} = dateParts(job.scheduled_at);
    const dateInput = [...document.querySelectorAll('input')].find(el =>
      visible(el) && (el.type === 'date' || /date|ngày/i.test(el.getAttribute('aria-label') || '')));
    const timeInput = [...document.querySelectorAll('input')].find(el =>
      visible(el) && (el.type === 'time' || /time|giờ/i.test(el.getAttribute('aria-label') || '')));
    if (!dateInput || !timeInput) return {ok: false, status: 'manual_action_required',
      error: 'TikTok đã mở lịch nhưng không nhận diện được ô ngày/giờ'};
    setNativeValue(dateInput, date);
    setNativeValue(timeInput, time);
    const submit = findByText(/^(schedule|lên lịch)$/i);
    if (!submit) return {ok: false, status: 'manual_action_required',
      error: 'Không tìm thấy nút xác nhận Lên lịch'};
    submit.click();
  } else {
    const submit = await waitFor(() => {
      const btn = findByText(/^(post|đăng|publish)$/i);
      return btn && !btn.disabled && btn.getAttribute('aria-disabled') !== 'true'
        ? btn : null;
    }, 15 * 60 * 1000, 1200).catch(() => null);
    if (!submit) return {ok: false, status: 'manual_action_required',
      error: 'Nút Đăng chưa sẵn sàng sau 15 phút; hãy kiểm tra Content check của TikTok'};
    submit.click();
  }
  const success = await waitFor(() => {
    const text = norm(document.body?.innerText);
    return /(scheduled|đã lên lịch|uploaded|posted|đã đăng|being processed)/i.test(text);
  }, 90000).catch(() => false);
  if (!success) return {ok: false, status: 'manual_action_required',
    error: 'Đã bấm xác nhận nhưng chưa thấy tín hiệu thành công; hãy kiểm tra TikTok trước khi thử lại'};
  return {ok: true, status: job.action === 'schedule' ? 'scheduled_on_tiktok' : 'published'};
}

chrome.runtime.onMessage.addListener((msg, _sender, reply) => {
  if (!msg || !msg.type?.startsWith('TT_')) return;
  (async () => {
    if (msg.type === 'TT_STATUS') {
      return {studio_reachable: true, logged_in: !loginRequired(),
        detected_username: usernameFromDom(), captcha: hasCaptcha(), url: location.href};
    }
    if (msg.type === 'TT_PREPARE') return prepare(msg.job);
    if (msg.type === 'TT_FINISH') return finish(msg.job);
  })().then(reply).catch(e => reply({ok: false, status: 'manual_action_required', error: e.message}));
  return true;
});
