const $ = id => document.getElementById(id);
let snapshot = null;
let busy = false;

function call(message) {
  return chrome.runtime.sendMessage(message).then(r => {
    if (!r || r.ok === false) throw new Error(r?.error || 'Extension không phản hồi');
    return r;
  });
}

function toast(text) {
  $('toast').textContent = text; $('toast').classList.remove('hidden');
  setTimeout(() => $('toast').classList.add('hidden'), 5000);
}

function whenText(value) {
  if (!value) return 'Chưa xếp giờ';
  return new Intl.DateTimeFormat('vi-VN', {timeZone:'Asia/Ho_Chi_Minh',
    weekday:'short', day:'2-digit', month:'2-digit', hour:'2-digit', minute:'2-digit'}).format(new Date(value));
}

function countdownText(value) {
  const ms = Date.parse(value) - Date.now();
  if (!Number.isFinite(ms)) return 'Chưa xếp giờ';
  if (ms <= 0) return 'Đang chờ đăng…';
  const total = Math.ceil(ms / 1000);
  const days = Math.floor(total / 86400);
  const hours = Math.floor(total % 86400 / 3600);
  const mins = Math.floor(total % 3600 / 60);
  const secs = total % 60;
  return days ? `Còn ${days} ngày ${hours} giờ`
    : hours ? `Còn ${hours} giờ ${mins} phút`
    : `Còn ${mins}:${String(secs).padStart(2, '0')}`;
}

function updateCountdowns() {
  for (const el of document.querySelectorAll('[data-scheduled-at]')) {
    el.textContent = countdownText(el.dataset.scheduledAt);
  }
}

const labels = {queued:'Đã xếp giờ', claimed:'Đang chuẩn bị', opening_studio:'Đang mở Studio',
  uploading:'Đang tải video', processing:'TikTok đang xử lý', filling_metadata:'Đang điền nội dung',
  scheduling_on_tiktok:'Đang đặt lịch', publishing:'Đang đăng',
  scheduled_on_tiktok:'Đã lên lịch trên TikTok', published:'Đã đăng',
  failed_retryable:'Đăng lỗi', manual_action_required:'Cần kiểm tra thủ công',
  login_required:'Cần đăng nhập', account_mismatch:'Sai tài khoản', captcha_required:'Cần xác minh'};

function render(data) {
  snapshot = data;
  $('pair').classList.add('hidden');
  const c = data.connection || {};
  const connected = !!c.connected;
  $('dot').className = `dot ${connected ? 'connected' : 'disconnected'}`;
  $('state').textContent = connected ? 'Connected' : 'Disconnected';
  $('username').textContent = connected
    ? (c.detected_username ? `@${c.detected_username}` : 'TikTok Studio đã đăng nhập')
    : '';
  $('connect').classList.toggle('hidden', connected);
  $('bind').classList.add('hidden');
  $('reason').textContent = connected ? '' : (c.reason || 'TikTok Studio chưa đăng nhập.');
  const jobs = data.items || [];
  $('empty').classList.toggle('hidden', jobs.length > 0);
  $('jobs').replaceChildren(...jobs.map(job => {
    const card = document.createElement('section'); card.className = 'job';
    const waiting = ['queued','failed_retryable','manual_action_required','login_required','account_mismatch','captcha_required'].includes(job.status);
    const processing = !waiting;
    const scheduled = job.requested_action === 'schedule';
    card.innerHTML = `<h2></h2><div class="meta"><span class="when"></span><span class="badge"></span></div><p class="caption"></p><div class="actions"><button class="schedule">Đăng lịch</button><div class="schedule-info hidden"><strong class="schedule-time"></strong><small class="countdown"></small></div><button class="now">Đăng luôn</button></div>`;
    card.querySelector('h2').textContent = job.video_name;
    card.querySelector('.when').textContent = whenText(job.scheduled_at);
    card.querySelector('.badge').textContent = job.requested_action
      ? (job.requested_action === 'schedule' ? 'Đã xếp lịch trên máy' : 'Đang chờ đăng luôn')
      : (labels[job.status] || job.status);
    card.querySelector('.caption').textContent = job.caption || '';
    const scheduleBtn = card.querySelector('.schedule');
    const scheduleInfo = card.querySelector('.schedule-info');
    scheduleBtn.classList.toggle('hidden', scheduled);
    scheduleInfo.classList.toggle('hidden', !scheduled);
    scheduleBtn.disabled = busy || processing;
    scheduleBtn.onclick = () => armSchedule(job);
    if (scheduled) {
      scheduleInfo.querySelector('.schedule-time').textContent = whenText(job.scheduled_at);
      const countdown = scheduleInfo.querySelector('.countdown');
      countdown.dataset.scheduledAt = job.scheduled_at || '';
    }
    const nowBtn = card.querySelector('.now');
    nowBtn.disabled = !connected || busy || processing || job.requested_action === 'publish_now';
    nowBtn.onclick = () => run(job, 'publish_now');
    return card;
  }));
  updateCountdowns();
}

async function load() {
  try { render(await call({type:'QUEUE'})); }
  catch (e) {
    if (/pair|401|Failed to fetch|kết nối/i.test(e.message)) $('pair').classList.remove('hidden');
    $('dot').className = 'dot disconnected'; $('state').textContent = 'Disconnected';
    $('connect').classList.remove('hidden'); $('reason').textContent = e.message;
  }
}

async function run(job, action) {
  const text = `Đăng ngay “${job.video_name}” lên TikTok?`;
  if (!confirm(text)) return;
  busy = true; render(snapshot);
  try { await call({type:'EXECUTE', jobId:job.id, action}); toast('TikTok Studio đã nhận thao tác.'); }
  catch (e) { toast(e.message); }
  finally { busy = false; await load(); }
}

async function armSchedule(job) {
  if (!confirm(`Xếp “${job.video_name}” để tự đăng lúc ${whenText(job.scheduled_at)}?`)) return;
  busy = true; render(snapshot);
  try {
    await call({type:'ARM_SCHEDULE', jobId:job.id});
    toast('Đã xếp lịch tự đăng trên máy.');
  } catch (e) { toast(e.message); }
  finally { busy = false; await load(); }
}

$('refresh').onclick = load;
$('pairBtn').onclick = async () => {
  try { await call({type:'PAIR', code:$('code').value.trim()}); await load(); }
  catch (e) { toast(e.message); }
};
$('connect').onclick = async () => {
  try { await call({type:'CONNECT'}); await load(); } catch (e) { toast(e.message); }
};
load();
setInterval(updateCountdowns, 1000);
