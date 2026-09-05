const $ = id => document.getElementById(id);
const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g,
  c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const base = p => (p || '').split('/').pop();

// ------------------------------------------------------------------ bo icon
// Ve bang inline SVG stroke thay vi ky tu / emoji: an theo currentColor nen tu
// dung mau o moi trang thai (thuong / ro chuot / dang chon / bi khoa), va
// khong phu thuoc bo emoji cua may — ky tu nhu "⧉" hay "♪" moi may render mot
// co khac nhau, co may khong co glyph thi ra o vuong.
//
// LUAT: icon KHONG BAO GIO dung mot minh. Moi nut chi co icon phai co title=
// (va aria-label khi khong co chu nao khac), vi nguoi dung khong doan duoc
// nghia cua mot hinh chua tung gap. Cho nao nghia con mo ho — "Tinh lai
// timing", "Khop giong doc" — thi giu ca chu.
const ICO = {
  warn:   '<path d="M12 4.2 21 19.4H3z"/><path d="M12 10v4.1"/><circle cx="12" cy="16.9" r=".9" fill="currentColor" stroke="none"/>',
  search: '<circle cx="10.7" cy="10.7" r="6.5"/><path d="M15.4 15.4 20.5 20.5"/>',
  img:    '<rect x="3" y="4.5" width="18" height="15" rx="2.5"/><circle cx="8.6" cy="9.6" r="1.5"/><path d="M3.6 17.2 9 12l3.8 3.4 2.9-2.4 4.7 4.2"/>',
  vid:    '<rect x="2.5" y="5" width="19" height="14" rx="2.5"/><path d="M7 5v14M17 5v14M2.5 12h19"/>',
  txt:    '<path d="M5 7.4V5.5h14v1.9M12 5.5v13M9.2 18.5h5.6"/>',
  mic:    '<rect x="9.2" y="2.8" width="5.6" height="10.6" rx="2.8"/><path d="M5.8 11.4a6.2 6.2 0 0 0 12.4 0M12 17.6v3.2M9.2 20.8h5.6"/>',
  music:  '<path d="M9.3 17.4V5.6l9.4-1.9v11.8"/><ellipse cx="6.9" cy="17.6" rx="2.6" ry="2.2"/><ellipse cx="16.3" cy="15.5" rx="2.6" ry="2.2"/>',
  hook:   '<rect x="3" y="5" width="18" height="8.5" rx="2.2"/><path d="M6.2 8.6h8.4M3 17.8h18"/>',
  bg:     '<rect x="3" y="4.5" width="18" height="15" rx="2.5"/><path d="M3.4 15.8 8.2 11l3.4 3.2 2.8-2.3 4.8 4.4"/><circle cx="8.4" cy="8.6" r="1.3"/>',
  layers: '<path d="M12 3.2 3.3 8 12 12.8 20.7 8z"/><path d="M3.3 13.2 12 18l8.7-4.8"/>',
  clock:  '<circle cx="12" cy="12" r="8.6"/><path d="M12 7.3V12l3.2 2"/>',
  crop:   '<path d="M6.4 2.8v14.8h14.8M2.8 6.4h14.8v14.8"/>',
  scale:  '<path d="M4 10V4h6M20 14v6h-6M4 4l5.6 5.6M20 20l-5.6-5.6"/>',
  radius: '<path d="M4 20V10.5A6.5 6.5 0 0 1 10.5 4H20"/><path d="M4 4.2h.01M19.9 19.9h.01"/>',
  motion: '<path d="M3.4 12h6.2M14.4 12h6.2M17.6 8.8 20.8 12l-3.2 3.2M6.4 8.8 3.2 12l3.2 3.2"/><circle cx="12" cy="12" r="2.1"/>',
  fxin:   '<path d="M20 4.5v15M4 12h11.5M12 8.2 15.8 12 12 15.8"/>',
  fxout:  '<path d="M4 4.5v15M8.5 12H20M16.2 8.2 20 12l-3.8 3.8"/>',
  vol:    '<path d="M4.5 9.2h3.4L12.4 5v14l-4.5-4.2H4.5z"/><path d="M15.8 9.4a3.7 3.7 0 0 1 0 5.2M18.4 6.9a7.3 7.3 0 0 1 0 10.2"/>',
  color:  '<path d="M12 3.4c4.8 0 8.6 3.5 8.6 7.8 0 2.6-2 4-4.2 4h-1.6c-1.3 0-2.2.9-2.2 2 0 .5.2 1 .5 1.4.3.4.5.8.5 1.2 0 .9-.7 1.4-1.6 1.4-4.8 0-8.6-3.9-8.6-8.9S7.2 3.4 12 3.4z"/><circle cx="8" cy="10" r="1.1"/><circle cx="12" cy="7.6" r="1.1"/><circle cx="16" cy="10" r="1.1"/>',
  type:   '<path d="M3.6 19 9 5h1.4l5.4 14M5.6 14.4h8.2M18.2 19v-6.4M18.2 14.6c.4-1.4 1.5-2.1 2.6-2.1"/>',
  // Nhan doi va Chep thuoc tinh nam canh nhau tren cung mot thanh: hai hinh
  // "hai to giay chong nhau" trong y het nhau o 15px. Nhan doi mang dau + de
  // phan biet — no tao them mot clip, con Chep chi lay thuoc tinh.
  dup:    '<rect x="8.6" y="8.6" width="11.8" height="11.8" rx="2.4"/><path d="M15.4 5.4H5.9a2.5 2.5 0 0 0-2.5 2.5v9.5"/><path d="M14.5 11.6v5.8M11.6 14.5h5.8"/>',
  copy:   '<rect x="9" y="3.4" width="11.6" height="14" rx="2.3"/><path d="M15.4 20.6H5.9a2.5 2.5 0 0 1-2.5-2.5V7.4"/>',
  paste:  '<path d="M9 4.6H6.8a2.4 2.4 0 0 0-2.4 2.4v11.6a2.4 2.4 0 0 0 2.4 2.4h10.4a2.4 2.4 0 0 0 2.4-2.4V7a2.4 2.4 0 0 0-2.4-2.4H15"/><rect x="9" y="2.6" width="6" height="4" rx="1.4"/><path d="M8.4 13.4h7.2M8.4 17h5"/>',
  trash:  '<path d="M4.4 6.6h15.2M9.4 6.6V4.4h5.2v2.2M6.6 6.6l.9 13a1.6 1.6 0 0 0 1.6 1.5h5.8a1.6 1.6 0 0 0 1.6-1.5l.9-13"/>',
  capcut: '<path d="M3.2 5.2 20.8 18.8M20.8 5.2 3.2 18.8"/><path d="M4 7.8h16v8.4H4z"/>',
  plus:   '<path d="M12 5.2v13.6M5.2 12h13.6"/>',
  refresh:'<path d="M20.2 12a8.2 8.2 0 1 1-2.6-6"/><path d="M20.4 4.4v5.2h-5.2"/>',
  home:   '<path d="M3.5 10.7 12 3.8l8.5 6.9"/><path d="M5.5 9.8v10.4h13V9.8M9.4 20.2v-6.4h5.2v6.4"/>',
  link:   '<path d="M10.2 13.8a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1.5 1.5"/><path d="M13.8 10.2a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1.5-1.5"/>',
  wand:   '<path d="M5 19 16.4 7.6M14.4 5.6l4 4M9 3.4l.6 1.8 1.8.6-1.8.6L9 8.2l-.6-1.8-1.8-.6 1.8-.6zM18.8 14l.5 1.5 1.5.5-1.5.5-.5 1.5-.5-1.5-1.5-.5 1.5-.5z"/>',
  // Tach nen: mot chu the dac nam trong khung NET DUT — khung dut la phan nen
  // bi bo di. Phai khac han `img` (khung dac co nui) va `crop` (hai goc ke
  // nhau) vi ca ba deu la "cai gi do hinh chu nhat" o 15px.
  cutout: '<rect x="2.8" y="2.8" width="18.4" height="18.4" rx="2.4" stroke-dasharray="3.2 2.8" opacity=".55"/><circle cx="12" cy="9.5" r="3.1"/><path d="M6.7 18.8a5.6 5.6 0 0 1 10.6 0"/>',
  fitvoice:'<path d="M4 12h2.2M17.8 12H20M8.4 7.2v9.6M12 4.4v15.2M15.6 8.4v7.2"/>',
  // To bao: khoi anh + hai dong chu. Dung cho "Tu bai bao…".
  news:   '<rect x="3.2" y="4.6" width="17.6" height="14.8" rx="2.2"/><path d="M6.4 8.4h5.8v4.6H6.4zM15.2 8.4h2.8M15.2 11.6h2.8M6.4 16.2h11.4"/>',
  // Tinh lai timing: ba khoi BANG NHAU duoi mot vach — "chia deu lai".
  retime: '<path d="M2.8 3.6h18.4"/><rect x="2.8" y="7.2" width="5.4" height="10.4" rx="1.6"/><rect x="9.3" y="7.2" width="5.4" height="10.4" rx="1.6"/><rect x="15.8" y="7.2" width="5.4" height="10.4" rx="1.6"/>',
  // Goi y bien tap: bong den. Phai khac han ba nut ben canh (to bao, ba khoi,
  // song tieng) va khac ca `wand` cua nut AI viet lai — o 15px thi mot ngoi
  // sao lap lanh voi mot cay dua than trong gan nhu nhau.
  bulb:   '<path d="M12 3.2a5.9 5.9 0 0 0-3.4 10.7c.6.5 1 1.2 1 2h4.8c0-.8.4-1.5 1-2A5.9 5.9 0 0 0 12 3.2z"/><path d="M9.6 18.4h4.8M10.6 21h2.8"/>',
  zin:    '<circle cx="10.8" cy="10.8" r="6.6"/><path d="M15.6 15.6 20.6 20.6M8.4 10.8h4.8M10.8 8.4v4.8"/>',
  zout:   '<circle cx="10.8" cy="10.8" r="6.6"/><path d="M15.6 15.6 20.6 20.6M8.4 10.8h4.8"/>',
  zfit:   '<path d="M3.4 8.6V4.4h4.2M20.6 8.6V4.4h-4.2M3.4 15.4v4.2h4.2M20.6 15.4v4.2h-4.2M7.6 12h8.8"/>',
  // Bon goc + bon mui ten. `full` mui ten CHI RA (banh khung ra), `unfull` chi
  // VAO — hai hinh phai nguoc chieu nhau, khong duoc chi khac o sac do: xem
  // luat "hai icon canh nhau phai phan biet duoc o 15px" o muc Icon.
  full:   '<path d="M9.2 3.6H3.6v5.6M14.8 3.6h5.6v5.6M9.2 20.4H3.6v-5.6M14.8 20.4h5.6v-5.6"/>'
        + '<path d="M3.9 3.9 9.6 9.6M20.1 3.9 14.4 9.6M3.9 20.1 9.6 14.4M20.1 20.1 14.4 14.4"/>',
  unfull: '<path d="M3.6 9.2h5.6V3.6M20.4 9.2h-5.6V3.6M3.6 14.8h5.6v5.6M20.4 14.8h-5.6v5.6"/>'
        + '<path d="M9.2 9.2 3.6 3.6M14.8 9.2l5.6-5.6M9.2 14.8l-5.6 5.6M14.8 14.8l5.6 5.6"/>',
  stop:   '<rect x="6.4" y="6.4" width="11.2" height="11.2" rx="2.2"/>',
  folder: '<path d="M3.4 7.4a2 2 0 0 1 2-2h3.4l2 2.4h7.8a2 2 0 0 1 2 2v7.8a2 2 0 0 1-2 2H5.4a2 2 0 0 1-2-2z"/>',
  rec:    '<circle cx="12" cy="12" r="6.4"/>',
  chevD:  '<path d="M6 9.4 12 15.2l6-5.8"/>',
  chevU:  '<path d="M6 14.6 12 8.8l6 5.8"/>',
  chevL:  '<path d="M14.6 6 8.8 12l5.8 6"/>',
  chevR:  '<path d="M9.4 6 15.2 12l-5.8 6"/>',
  alnL:   '<path d="M3.6 3.4v17.2"/><rect x="6.6" y="6" width="12.6" height="4.4" rx="1.3"/><rect x="6.6" y="13.6" width="8.2" height="4.4" rx="1.3"/>',
  alnCH:  '<path d="M12 3.4v17.2"/><rect x="4.4" y="6" width="15.2" height="4.4" rx="1.3"/><rect x="7.8" y="13.6" width="8.4" height="4.4" rx="1.3"/>',
  alnR:   '<path d="M20.4 3.4v17.2"/><rect x="4.8" y="6" width="12.6" height="4.4" rx="1.3"/><rect x="9.2" y="13.6" width="8.2" height="4.4" rx="1.3"/>',
  alnT:   '<path d="M3.4 3.6h17.2"/><rect x="6" y="6.6" width="4.4" height="12.6" rx="1.3"/><rect x="13.6" y="6.6" width="4.4" height="8.2" rx="1.3"/>',
  alnMV:  '<path d="M3.4 12h17.2"/><rect x="6" y="4.4" width="4.4" height="15.2" rx="1.3"/><rect x="13.6" y="7.8" width="4.4" height="8.4" rx="1.3"/>',
  alnB:   '<path d="M3.4 20.4h17.2"/><rect x="6" y="4.8" width="4.4" height="12.6" rx="1.3"/><rect x="13.6" y="9.2" width="4.4" height="8.2" rx="1.3"/>',
  // Can deu: BA khoi cach deu nhau giua hai vach bien — khac han bo can le o
  // tren (hai khoi, mot vach). Phai khac tu mang khoi thi o 15px moi doc ra
  // duoc la mot viec khac, dung bai hoc cua ba nut cat.
  dstH:   '<path d="M2.6 4.2v15.6"/><path d="M21.4 4.2v15.6"/><rect x="5.2" y="8" width="3.4" height="8" rx="1.1"/><rect x="10.3" y="8" width="3.4" height="8" rx="1.1"/><rect x="15.4" y="8" width="3.4" height="8" rx="1.1"/>',
  dstV:   '<path d="M4.2 2.6h15.6"/><path d="M4.2 21.4h15.6"/><rect x="8" y="5.2" width="8" height="3.4" rx="1.1"/><rect x="8" y="10.3" width="8" height="3.4" rx="1.1"/><rect x="8" y="15.4" width="8" height="3.4" rx="1.1"/>',
  frame:  '<rect x="4.4" y="2.8" width="15.2" height="18.4" rx="2.2"/>',
  play:   '<path d="M8.4 5.4 18.6 12 8.4 18.6z"/>',
  // Con nguoi DAC chu khong phai mot vong tron rong: o 13px mot vong tron
  // mong nam trong mot hinh thoi mong nua trong ra hai net cong chong nhau,
  // khong doc ra la con mat. Ban gach cheo vi vay cung nhin ra ngay.
  eye:    '<path d="M1.9 12S5.7 5.4 12 5.4 22.1 12 22.1 12 18.3 18.6 12 18.6 1.9 12 1.9 12z"/><circle cx="12" cy="12" r="2.6" fill="currentColor" stroke="none"/>',
  eyeoff: '<path d="M9.6 6a8.6 8.6 0 0 1 2.4-.3c6.3 0 10.1 6.3 10.1 6.3a17 17 0 0 1-2.8 3.5M6.1 7.9A17 17 0 0 0 1.9 12S5.7 18.3 12 18.3c1.5 0 2.8-.3 4-.8"/><path d="M10 10a2.9 2.9 0 0 0 4 4"/><path d="M3.6 3.6 20.4 20.4" stroke-width="2.4"/>',
  lock:   '<rect x="4.4" y="10.2" width="15.2" height="10.4" rx="2.4"/><path d="M8 10.2V7.6a4 4 0 0 1 8 0v2.6"/>',
  unlock: '<rect x="4.4" y="10.2" width="15.2" height="10.4" rx="2.4"/><path d="M8 10.2V7.6a4 4 0 0 1 7.7-1.4"/>',
  // Ba nut cat: mot clip bi mot vach cat doi. Nua MO la nua se bi vut.
  // Truoc day ve bang hai ky tu "]" va "[": hai ngoac deo, ke sat nhau va chi
  // khac nhau o do dam cua mot nua — o 32px ba nut trong gan nhu y het.
  // Hai khoi chu nhat thi khac nhau ngay tu hinh khoi, khong can nhin ky.
  cutL:   '<rect x="2.6" y="5.4" width="8" height="13.2" rx="1.8" opacity=".28"/><rect x="13.4" y="5.4" width="8" height="13.2" rx="1.8"/><path d="M12 2.6v18.8" opacity=".6"/>',
  cutS:   '<rect x="2.6" y="5.4" width="8" height="13.2" rx="1.8"/><rect x="13.4" y="5.4" width="8" height="13.2" rx="1.8"/><path d="M12 2.6v18.8" opacity=".6"/>',
  cutR:   '<rect x="2.6" y="5.4" width="8" height="13.2" rx="1.8"/><rect x="13.4" y="5.4" width="8" height="13.2" rx="1.8" opacity=".28"/><path d="M12 2.6v18.8" opacity=".6"/>',
  undo:   '<path d="M4.2 9.4h9.2a5.6 5.6 0 1 1 0 11.2H7"/><path d="M8 5 3.9 9.4 8 13.8"/>',
};
const ic = (n, cls) => `<svg class="ic${cls ? ' ' + cls : ''}" viewBox="0 0 24 24"`
  + ` aria-hidden="true">${ICO[n] || ''}</svg>`;

// Ten mien cua mot URL, bo "www.". Dung cho hang video trong popup nhap bai:
// URL day du dai ca tram ky tu, ma cai duy nhat nguoi dung can nhin la video
// den tu dau. URL day du van con o thuoc tinh title.
const shortHost = u => { try { return new URL(u).hostname.replace(/^www\./, ''); }
                         catch (e) { return (u || '').slice(0, 40); } };
// Mot loi goi API. `r.json()` thang tay thi khi server tra ve HTML (trang loi
// cua Python sau mot cu lech khung keep-alive, hay mot proxy dung giua) nguoi
// dung chi nhan duoc `Unexpected token '<', "<!DOCTYPE "...` — cau do khong chi
// ra duoc cho nao ma cung khong noi duoc phai lam gi.
const apiOnce = (u, o) => fetch(u, o).then(async r => {
  const t = await r.text();
  let j;
  try { j = JSON.parse(t); }
  catch (parseErr) {
    const e = new Error('server trả về HTTP ' + r.status + ' không phải JSON'
      + (t.trim().startsWith('<') ? ' (một trang HTML)' : '')
      + ' — tải lại trang rồi thử lại');
    e.notJson = true;
    throw e;
  }
  if (!r.ok) throw new Error(j.error || r.statusText);
  return j;
});
// Thu lai DUNG MOT LAN, va chi voi request khong doi trang thai (GET) khi loi
// la "khong phai JSON". Ket noi vua lech khung thi Python dong no lai
// (`Connection: close`), nen lan goi sau mo ket noi moi va sach — nguoi dung
// khong con thay mot loi thoang qua nua. POST thi KHONG duoc thu lai: no co
// the da chay xong o server (tao job, xoa voice) roi moi hong o duong ve.
const api = async (u, o) => {
  try { return await apiOnce(u, o); }
  catch (e) {
    const get = !o || !o.method || String(o.method).toUpperCase() === 'GET';
    if (!get || !e.notJson) throw e;
    return apiOnce(u, o);
  }
};
const fileURL = p => '/api/file?path=' + encodeURIComponent(p);
// Project moi co the dung lai cung path + ten file (video-doi-thu/goc-1.mp4)
// sau khi project cu vao Thung rac. Them revision cua lan nap plan de the
// <video> khong giu decoder/frame cua file cu co URL giong het.
const srcURL = n => fileURL(cur + '/' + n) + '&t=' + WKEY;
// HTMLMediaElement.volume chi nhan 0..1. Danh san 6 dB headroom de muc 0 dB
// con duong tang that len +6 dB trong preview: 0 dB ~= .501, +6 dB = 1.
// Render cuoi van dung gain dB day du trong ffmpeg, ham nay chi cho trinh duyet.
const PREVIEW_HEADROOM_DB = 6;
const previewGain = db => {
  const n = Number.isFinite(+db) ? +db : 0;
  return Math.max(0, Math.min(1,
    Math.pow(10, (n - PREVIEW_HEADROOM_DB) / 20)));
};

let cur = null, curInfo = null, jobId = null, timer = null, readyDirs = [];
let BROWSE_PATH = null, BROWSE_PROJECT = false, START_PATH = '';
let PUBLIC_WEB = false, DESKTOP_PATH = '';
// Moi lan browse/select tang so nay. Request cu ve cham khong duoc phep lam
// song lai workspace cua folder truoc sau khi nguoi dung da di noi khac.
let NAVSEQ = 0;
let JOB_KIND = null, JOB_FOLDER = null, JOB_PROGRESS = 0, LAST_RENDER = null;
let COMP_ENTERED = false;   // job giai ma doi thu: da nap plan khi media_done chua
// Moi thay doi timeline tang mot revision. Job render chup revision luc bam
// Tao clip; neu nguoi dung sua tiep trong luc job chay thi output do la snapshot
// cu, khong duoc tiep tuc gan nhan "da tao clip" cho timeline hien tai.
let PLAN_REV = 0, RENDER_REV = null;
let AUTLOCK = false, PROJECT_EVENTS = null, PROJECT_EVENT_REV = null;
let PROJECT_EVENT_BUSY = false, PROJECT_EVENT_TIMER = null;
let AUTOMATION_MARKER_LOCK = null;
let TTS = null, HOOK = null, MUSIC = [], MUSICDIR = '', MUSICDB = -9, VOICEDB = 0;
let NGUON = null, NGTEXT = '', NGBO = 'Gear1news';    // lop nguon
let AI = null;                                        // viet lai bang OpenAI
let YTDLP = false;
let FBC = null;    // {ready, why, ai, ai_why, ...} — nhập bài Facebook
// Bo tach nen b-roll (Vision cua macOS, xem cutout_status() ben server). Nut
// van hien khi khong chay duoc — chi bi khoa va noi ro ly do, dung nep cua
// tts.ready / ytdlp.
let CUTOUT = {ready: false, why: 'chưa đọc được trạng thái'};
// motion dung khung letterbox: chi nhung canh nay moi lo vien de thay anh nen
const USES_FIT = new Set(['zoom_in','zoom_out','drift_l2r','drift_r2l','drift_up','still']);
const PAN_H = ['pan_lr', 'pan_rl'];
const PAN_V = ['pan_ud', 'pan_du'];
// Nhac nen mac dinh la mot tam nen phu het video: timeline dai ra thi no dai
// theo. Chi khi nguoi dung tu cat/keo nhac moi thoi tu dong (MUAUTO = false).
let MUAUTO = true;
let PLAN = null, MENUS = {}, ALLM = [], VIDS = {}, ZOOM = {};
// Container Remotion chi ton tai sau khi nguoi dung khoi tao track. REM=null
// nghia la khong duoc goi Node/Remotion o bat ky duong nao cua workspace.
let REM = null, REM_BUSY = false;
// Do dai cua b-roll la VIDEO, khoa la duong dan tuong doi (_broll/x.mp4).
// Co trong day = phai ve bang the <video>, khong phai <img>.
let BVIDS = {};
let HTEXT = '', HTPL = '', SEL = 0,
    MIN_SEG = 0.6, lastBrowse = null;
// Clip: at = dat tai giay nao, in = cat tu giay nao trong file, dur = dai.
// Track giong va nhac chua NHIEU clip — cat va doi cho duoc nhu CapCut.
let HK = {at: 0, in: 0, dur: 5}, VO = [], MU = [];
// Layer B-roll va layer Chu: CUNG mot co che clip (cat, keo, doi cho, hieu ung
// vao/ra), khac nhau duy nhat o cho lay hinh — b-roll la file anh, the chu la
// PNG do server ve. Moi cho xu ly chung deu di qua ovArr()/ovKinds().
let BR = [], TX = [];
let TEXTC = null;                     // {ready, why, fonts, def, anims}
let SEARCHC = null;                   // {engine, label, images, why}
let EXTC = null;                      // {ready, why} — extension tim Google
let CROPS = [''];                      // ti le crop b-roll, nap tu /api/init
// Chuyen canh. TRC = thu vien doc tu /api/init (ten lay thang tu ffmpeg cua
// may nay). TRSEL = chi so canh BEN PHAI cua ranh gioi dang chon — mot chuyen
// canh nam giua canh i-1 va i duoc luu o PLAN[i].tr, tuc "chuyen canh di VAO
// canh nay"; neo vao canh phai thi keo doi cho / cat / xoa canh no van bam
// dung cho, khac han mot mang rieng theo chi so ranh gioi.
let TRC = null, TRSEL = -1, TRQ = '', TRDRAG = null;
// TAM AN tab Chuyen canh (2026-08-14, theo yeu cau nguoi dung: thu vien chua
// dung duoc). Doi mot chu nay thanh `true` la tab hien lai nguyen ven — KHONG
// go gi khac:
//   - engine van doc khoa `tr` trong _plan.json va van render chuyen canh
//   - khung xem thu chinh van ve chuyen canh cua plan da co (paintDeck/trPaint)
//   - the chuyen canh van hien tren timeline
// tuc mot project da dat chuyen canh tu truoc khong mat gi trong luc tab an.
const TRTAB = false;
const TRDEF = 0.5, TRMIN = 0.08, TRMAX = 2.0;
let SELKIND = 'scene', SELI = 0;      // scene | hook | voice | music | broll | text
let WKEY = 0, VTOTAL = 0, MTOTAL = 0, PXS = 0, ZFIT = true;
                                           // PXS = pixel moi giay; ZFIT = tu vua khung
// Thu gon layer la tuy chon bo cuc cua may dang dung, khong phai du lieu video,
// nen nho bang localStorage thay vi ghi vao _plan.json.
let FOLDED = new Set();
try { FOLDED = new Set(JSON.parse(localStorage.getItem('make_tiktok_folded') || '[]')); }
catch (_) { FOLDED = new Set(); }

// Dien thoai: mac dinh THU GON moi layer tru Canh chinh — mo het bay layer
// tren mot dai cao ~250px thi track nao cung con hon 20px, khong bam trung
// duoc gi. Van thu gon / mo rong tung layer y het ban may.
//
// Nhung phai la MOT BO NHO RIENG, khong dung chung FOLDED: FOLDED ghi vao
// localStorage, dung chung thi mo lai tren may la bay layer van dang thu gon
// theo cai da bam o dien thoai. Bo nay chi song trong phien, khong ghi dau ca.
// isPhone() phai trung dung moc 700px cua khoi @media, khong thi bo cuc mot
// dang ma trang thai thu gon mot neo.
const isPhone = () => matchMedia('(max-width:700px)').matches;
const MFOLD = new Set(['hook', 'text', 'remotion', 'broll', 'bg', 'audio']);
const foldSet = () => isPhone() ? MFOLD : FOLDED;

// ================================================== mat / khoa cua tung layer
// LAYS[<data-t>] = {off: true, lock: true}. Luu trong _plan.json (khong phai
// localStorage nhu FOLDED): "thu gon" la thoi quen nhin cua nguoi dung, con
// "tat layer" va "khoa layer" la trang thai CUA DU AN — mo lai project ma
// layer da tat lai bat len thi video xuat ra khac han cai vua xem.
//
//   off  = an khoi CA khung xem thu LAN video xuat ra
//   lock = khong chon / keo / cat / xoa / tha file vao layer do duoc nua;
//          thuan tuy la rao chan thao tac, khong dinh gi toi ban render
let LAYS = {};
const layOff  = k => !!(LAYS[k] && LAYS[k].off);
const layLock = k => !!(LAYS[k] && LAYS[k].lock);
// Layer cua mot loai clip. Giong va nhac chung mot track Audio.
const KIND_LAY = {scene: 'src', broll: 'broll', text: 'text',
                  voice: 'audio', music: 'audio', hook: 'hook',
                  nguon: 'hook', bg: 'bg', remotion: 'remotion'};
const kindLock = k => layLock(KIND_LAY[k] || k);
const kindOff  = k => layOff(KIND_LAY[k] || k);

// MOI layer deu tat mat duoc, ke ca Canh chinh va Nen. Truoc day hai layer do
// bi loai ra vi "tat Canh chinh thi video khong con hinh" — nhung do dung la
// viec nguoi dung muon lam khi dung mot clip chi co chu tren nen den, va tat
// tam thoi de nhin ro layer khac la thao tac hang ngay. Ca hai deu co duong
// render tuong ung: 'src' -> plan rong, 'bg' -> --no-bg (ve lai vien blur).
const CAN_HIDE = new Set(['hook', 'text', 'remotion', 'broll', 'audio', 'src', 'bg']);

function setLay(k, key, on) {
  const o = LAYS[k] = LAYS[k] || {};
  if (on) o[key] = true; else delete o[key];
  if (!Object.keys(o).length) delete LAYS[k];
}

function toggleLay(e, k, key) {
  e.preventDefault(); e.stopPropagation();
  const on = !(LAYS[k] && LAYS[k][key]);
  setLay(k, key, on);
  if (key === 'lock' && on) {
    // Clip dang chon nam trong layer vua khoa thi phai bo chon — khong thi
    // Delete van xoa duoc no du timeline da khong bam vao duoc nua.
    MULTI = MULTI.filter(x => !kindLock(x.k));
    if (kindLock(SELKIND)) {
      if (MULTI.length) setPrimary(MULTI[MULTI.length - 1].k,
                                   MULTI[MULTI.length - 1].c);
      else { SELKIND = 'scene'; SELI = 0; }
    }
  }
  applyLayerFolds();
  ovSig = '';                     // lop phu phai dung lai theo trang thai moi
  buildOverlayEls();
  redraw();
}

function applyLayerFolds() {
  document.querySelectorAll('.trk[data-t]').forEach(t => {
    const k = t.dataset.t;
    const folded = foldSet().has(k);
    t.classList.toggle('compact', folded);
    t.classList.toggle('layoff', layOff(k));
    t.classList.toggle('laylock', layLock(k));
    const box = t.querySelector('.labtools');
    if (!box) return;
    const off = layOff(k), lock = layLock(k);
    // Ve lai ca cum moi lan: ba nut deu doi hinh theo trang thai, va cum nay
    // rat nho nen dung lai node khong dang gia bang viec giu code mot duong.
    box.innerHTML =
      (CAN_HIDE.has(k)
        ? `<button class="ltog eye${off ? ' on' : ''}" data-lay="${k}" data-key="off"
             title="${off ? 'Bật lại layer' : 'Ẩn layer khỏi preview và video xuất ra'}"
             aria-label="${off ? 'Bật lại layer' : 'Ẩn layer'}"
             >${ic(off ? 'eyeoff' : 'eye', 'sm')}</button>` : '')
      + `<button class="ltog lk${lock ? ' on' : ''}" data-lay="${k}" data-key="lock"
           title="${lock ? 'Mở khoá layer' : 'Khoá layer — không sửa được clip trong đó'}"
           aria-label="${lock ? 'Mở khoá layer' : 'Khoá layer'}"
           >${ic(lock ? 'lock' : 'unlock', 'sm')}</button>`
      + `<button class="fold" data-fold="${k}"
           title="${folded ? 'Mở rộng layer' : 'Thu gọn layer'}"
           aria-label="${folded ? 'Mở rộng layer' : 'Thu gọn layer'}"
           >${ic(folded ? 'chevD' : 'chevU', 'sm')}</button>`;
    box.querySelectorAll('[data-key]').forEach(b => {
      b.onclick = e => toggleLay(e, b.dataset.lay, b.dataset.key);
    });
    box.querySelector('[data-fold]').onclick = e => toggleLayer(e, k);
  });
}
function toggleLayer(e, kind) {
  e.preventDefault(); e.stopPropagation();
  const S = foldSet();
  const folding = !S.has(kind);
  folding ? S.add(kind) : S.delete(kind);
  if (folding) {
    // Moi loai clip thuoc ve layer nao thi tra bang KIND_LAY — dung viet tay
    // lai o day: track Canh chinh mang data-t="src" trong khi clip cua no la
    // SELKIND 'scene', tu goi ten thi thu gon xong clip van con dang chon.
    const locked = new Set(Object.keys(KIND_LAY)
                                 .filter(x => KIND_LAY[x] === kind));
    // Bo ca primary selection lan vung chon nhieu. Neu khong, clip da chon
    // truoc luc thu gon van co the bi xoa bang Delete du khong con bam duoc.
    MULTI = MULTI.filter(x => !locked.has(x.k));
    if (locked.has(SELKIND)) {
      if (MULTI.length) setPrimary(MULTI[MULTI.length - 1].k,
                                   MULTI[MULTI.length - 1].c);
      else SELKIND = 'scene';
    }
  }
  // Chi ghi khi dang sua bo cua ban may. Bo cua dien thoai (MFOLD) co y khong
  // ghi: no la cach nhin cua mot phien tren mot man hinh hep, khong phai thoi
  // quen cua nguoi dung tren may.
  if (S === FOLDED) {
    try { localStorage.setItem('make_tiktok_folded', JSON.stringify([...FOLDED])); }
    catch (_) {}
  }
  applyLayerFolds();
  if (kind === 'text' || kind === 'broll') drawOvTrack(kind);
  if (kind === 'remotion') drawRemotionTrack();
  if (kind === 'audio') { drawVoiceTrack(); drawMusicTrack(); }
  redrawSelection();
}
const scenesTotal = () => PLAN && PLAN.length ? PLAN.reduce((s, x) => s + x.dur, 0) : 0;
// Do dai video = layer DAI NHAT (hook / nguon / giong), tru khi tu dat tong.
const clipEnd = c => (c.at || 0) + (c.dur || 0);
const trackEnd = arr => arr.reduce((m, c) => Math.max(m, clipEnd(c)), 0);
const remotionFps = () => Math.max(1, +(REM && REM.fps) || 30);
const remotionArr = () => (REM && Array.isArray(REM.layers)) ? REM.layers : [];
// Do dai layer = clip cuoi ket thuc o dau — dung ham chung voi b-roll/the chu.
const remotionTotal = () => trackEnd(remotionArr());
const audioList = kind => (curInfo && (kind === 'voice' ? curInfo.voices : curInfo.musics)) || [];
function audioMeta(kind, c) {
  const all = audioList(kind);
  return all.find(x => x.src === (c && c.src)) || all[0] || null;
}
const audioLen = (kind, c) => (audioMeta(kind, c) || {}).dur || 0;
const audioPath = (kind, c) => (audioMeta(kind, c) || {}).path || '';

// Clip khong the dai hon phan con lai cua file nguon
function clampClip(c, srcLen) {
  if (!srcLen) { c.in = 0; c.dur = c.dur || 0; return; }
  c.in = Math.max(0, Math.min(c.in || 0, Math.max(0, srcLen - MIN_SEG)));
  c.dur = Math.min(c.dur || srcLen, srcLen - c.in);
  if (c.dur < MIN_SEG) c.dur = Math.min(srcLen, MIN_SEG);
  c.at = Math.max(0, c.at || 0);
}
// Keo tam nen nhac cho phu het video. Goi truoc moi lan ve lai — timeline dai
// ra (them canh, keo canh, doi tong) ma nhac dung yen thi doan cuoi cut tieng.
function fitMusicBed() {
  if (!MUAUTO || !curInfo || MU.length !== 1) return;
  const full = audioLen('music', MU[0]);
  if (!full) return;
  const c = MU[0], want = Math.max(MIN_SEG, planTotal() - (c.at || 0));
  const cap = full - (c.in || 0);              // khong vuot qua do dai bai nhac
  const dur = Math.round(Math.min(want, cap) * 100) / 100;
  if (Math.abs(dur - c.dur) > 0.01) c.dur = dur;
}

// ============================================ layer b-roll + chu: dung chung
// Ten hieu ung = "<kieu>_<huong>", huong LUON la huong di chuyen. Danh sach va
// cong thuc easing phai khop y het ov_anim/ov_expr ben make_tiktok.py, neu
// khong xem thu mot dang ma render ra mot neo.
const OV_DX = 0.14, OV_DY = 0.06;     // bien do truot, ty le voi khung
const OV_VEC = {l2r: [1, 0], r2l: [-1, 0], b2t: [0, -1], t2b: [0, 1]};
// Thu vien hieu ung — PHAI trung y het OV_FX ben make_tiktok.py:
//   v = huong di chuyen, k = he so bien do, e = duong cong.
// Muoi muc dau la bo goc; nhom sau tuned rieng cho LAYER CHU (bien do lon hon
// va duong cong dut khoat hon — chu la mot khoi nho, truot 14% khung gan nhu
// khong nhin ra, va no can dung lai han de doc duoc ngay).
const OV_FX = {
  none:     {},
  fade:     {fade: 1},
  move_l2r: {v: [1, 0]},
  move_r2l: {v: [-1, 0]},
  move_b2t: {v: [0, -1]},
  move_t2b: {v: [0, 1]},
  fade_l2r: {fade: 1, v: [1, 0]},
  fade_r2l: {fade: 1, v: [-1, 0]},
  fade_b2t: {fade: 1, v: [0, -1]},
  fade_t2b: {fade: 1, v: [0, 1]},
  rise:     {fade: 1, v: [0, -1], k: 2.6, e: 'quint'},
  drop:     {fade: 1, v: [0, 1], k: 2.6, e: 'quint'},
  slam_l2r: {fade: 1, v: [1, 0], k: 3.4, e: 'quint'},
  slam_r2l: {fade: 1, v: [-1, 0], k: 3.4, e: 'quint'},
  back_b2t: {fade: 1, v: [0, -1], k: 1.8, e: 'back'},
  back_t2b: {fade: 1, v: [0, 1], k: 1.8, e: 'back'},
  back_l2r: {fade: 1, v: [1, 0], k: 1.4, e: 'back'},
  back_r2l: {fade: 1, v: [-1, 0], k: 1.4, e: 'back'},
};
// q = 0 la dang o dung cho, q = 1 la lech han mot doan. 'back' co doan AM,
// tuc vuot qua dich mot chut roi lui ve.
const OV_EASE = {
  cubic: q => q * q * q,
  quint: q => q * q * q * q * q,
  back:  q => 2.70158 * q * q * q - 1.70158 * q * q,
};
const ANIM_LBL = {
  none: 'không', fade: 'mờ dần',
  move_l2r: 'trượt →', move_r2l: 'trượt ←',
  move_b2t: 'trượt ↑', move_t2b: 'trượt ↓',
  fade_l2r: 'mờ + trượt →', fade_r2l: 'mờ + trượt ←',
  fade_b2t: 'mờ + trượt ↑', fade_t2b: 'mờ + trượt ↓',
  rise: 'vươn lên', drop: 'buông xuống',
  slam_l2r: 'lao vào →', slam_r2l: 'lao vào ←',
  back_b2t: 'nhún lên ↑', back_t2b: 'nhún xuống ↓',
  back_l2r: 'nhún sang →', back_r2l: 'nhún sang ←'};
// Nhom thu hai trong o chon: hieu ung sinh ra cho layer Chu. Van dung duoc cho
// b-roll — chung khac bo goc o do manh chu khong o co che.
const ANIM_TEXT = new Set(['rise', 'drop', 'slam_l2r', 'slam_r2l',
                           'back_b2t', 'back_t2b', 'back_l2r', 'back_r2l']);
const ANIMS = () => (TEXTC && TEXTC.anims) || Object.keys(ANIM_LBL);

// O chon hieu ung, dung chung cho Canh chinh / B-roll / The chu. Chia hai
// optgroup: mot danh sach 18 muc phang thi khong con doc ra dau la "truot nhe"
// dau la "lao vao".
function animOptions(sel) {
  const opt = a => `<option value="${a}" ${a === (sel || 'none') ? 'selected' : ''
    }>${esc(ANIM_LBL[a] || a)}</option>`;
  const all = ANIMS();
  const basic = all.filter(a => !ANIM_TEXT.has(a));
  const tuned = all.filter(a => ANIM_TEXT.has(a));
  return basic.map(opt).join('')
    + (tuned.length ? `<optgroup label="Cho chữ / mạnh hơn">${
        tuned.map(opt).join('')}</optgroup>` : '');
}

// Ten chuyen dong trong plan la khoa cua ENGINE.MOTIONS ("drift_l2r"), khong
// phai chu cho nguoi doc. Truoc day o "Chuyen dong" hien thang khoa do — muon
// biet "drift_r2l" khac "pan_rl" cho nao thi phai thu tung cai. Bang nay chi
// doi NHAN hien ra; gia tri gui di van la khoa goc.
const MOTION_LBL = {
  still:     'Đứng yên',
  zoom_in:   'Phóng to dần',
  zoom_out:  'Thu nhỏ dần',
  drift_l2r: 'Trôi sang phải + phóng',
  drift_r2l: 'Trôi sang trái + phóng',
  drift_up:  'Trôi lên + phóng',
  pan_lr:    'Lia ngang → (kín khung)',
  pan_rl:    'Lia ngang ← (kín khung)',
  pan_ud:    'Lia dọc ↓ (kín khung)',
  pan_du:    'Lia dọc ↑ (kín khung)',
};
const motionLbl = m => MOTION_LBL[m] || m;

function animOf(name) {               // -> {fade, v:[vx,vy], k, ease}
  const fx = OV_FX[name || 'none'];
  if (!fx) return {fade: false, v: [0, 0], k: 1, ease: OV_EASE.cubic};
  return {fade: !!fx.fade, v: fx.v || [0, 0], k: fx.k == null ? 1 : fx.k,
          ease: OV_EASE[fx.e || 'cubic']};
}

// Remotion di chung duong voi b-roll va the chu o MOI cho keo/chon/can le.
const OV_KINDS = new Set(['broll', 'text', 'remotion']);
const ovArr = k => k === 'text' ? TX : k === 'remotion' ? remotionArr() : BR;
const animDur = c => Math.max(0.05, Math.min(c.adur == null ? 0.5 : c.adur,
                                             (c.dur || 0) / 2));

// Trang thai mot lop phu tai giay t. null = chua toi luot no.
// alpha TUYEN TINH (bo loc fade cua ffmpeg chi noi suy tuyen tinh), con vi tri
// dung ease bac 3 — dung hai cong thuc trong ov_expr().
function ovAt(c, t, atOverride = null) {
  const at = atOverride == null ? (c.at || 0) : atOverride;
  const dur = c.dur || 0;
  if (!(dur > 0) || t < at - 0.001 || t >= at + dur) return null;
  const ad = animDur(c);
  const cl = x => Math.max(0, Math.min(1, x));
  const pi = cl((t - at) / ad), po = cl((t - (at + dur - ad)) / ad);
  const ai = animOf(c.anim_in), ao = animOf(c.anim_out);
  // q = 1 la lech han, q = 0 la dung cho. Cong thuc trung y het ov_expr().
  const qi = ai.ease(1 - pi), qo = ao.ease(po);
  return {
    alpha: (ai.fade ? pi : 1) * (ao.fade ? 1 - po : 1),
    dx: -ai.v[0] * OV_DX * ai.k * qi + ao.v[0] * OV_DX * ao.k * qo,
    dy: -ai.v[1] * OV_DY * ai.k * qi + ao.v[1] * OV_DY * ao.k * qo};
}

const textURL = (c, part) => {
  const st = textStyle(c);
  // Lop nen chi phu thuoc preset + do duc — PHAI cat goi giong het
  // render_text_png() ben server, khong thi hai ben ra hai khoa cache khac
  // nhau va sua mot chu la tai lai ca tam gradient.
  const j = part === 'bg' ? {fx: st.fx, fxop: st.fxop, text: 'x'} : st;
  return '/api/text-preview?j=' + encodeURIComponent(JSON.stringify(j))
    + (part ? '&part=' + part : '');
};

// ------------------------------------------- preset hieu ung dong cua the chu
// Mot the chu thuong la MOT tam PNG voi MOT cap hieu ung vao/ra. Preset thi no
// ra NHIEU lop phu — nen gradient, vach mau, chu — moi lop mot tam PNG va mot
// gio VAO lech nhau, nhung deu KET THUC cung luc voi clip goc.
//
// Bang `stage` doc thang tu server (khai o text_render.py), khong chep tay:
// ensure_texts() ben server dung dung bang do de dung plan cho engine, nen
// khung xem thu va ban render khong the lech nhip nhau.
const TEXTFX = () => (TEXTC && TEXTC.fx) || {};
const fxOf = c => TEXTFX()[String((c && c.fx) || '').trim()] || null;
const fxStages = c => { const f = fxOf(c); return f ? f.stage : null; };

// Clip AO cua mot lop: cung diem ket thuc voi clip goc, nhung vao tre `lag`
// nhip. Dung lai moi frame — ba object nho mot frame la khong dang ke, con
// giu san thi phai dong bo lai moi lan keo clip.
const FX_PART_LBL = {bg: 'nền', line: 'vạch', text: 'chữ'};

const fxOptions = sel => ['', ...Object.keys(TEXTFX())].map(k =>
  `<option value="${k}" ${k === (sel || '') ? 'selected' : ''}>${
    k ? esc(TEXTFX()[k].label) : 'Không dùng preset'}</option>`).join('');

// Chon mot preset la GHI THANG bo kieu chu cua no vao clip, khong phai ep luc
// ve. Nho vay moi con so (co chu, mau, be ngang o wrap, cho dat) van sua duoc
// nhu mot the chu thuong sau do — preset chi la mot diem xuat phat, va rieng
// phan nen + vach thi van do `fx` quyet dinh.
//
// KHONG dung mot preset khac de "tra ve mac dinh": bo `fx` di thi clip tro lai
// mot the chu binh thuong nhung GIU nguyen kieu chu dang co, dung nhu nguoi
// dung vua nhin thay — doi luon ca font va co chu ve mac dinh la mat het phan
// da chinh tay.
function applyFx(c, name) {
  const f = TEXTFX()[name];
  c.fx = f ? name : '';
  if (f) {
    Object.assign(c, f.style);
    if (c.fxop == null) c.fxop = textStyle(c).fxop;
    // `anim_in` cua clip khong con duong nao hien ra nua (moi lop tu mang hieu
    // ung rieng). De nguyen thi bo `fx` di la no bat lai — dung, do la gia tri
    // nguoi dung chon truoc do.
  }
  ovSig = '';                         // so lop thay doi -> dung lai the <img>
  TXWCACHE[textWKey(c)] = undefined;
  // Box cua preset CU khong con nghia gi — giu lai la ba lop nam theo bo cuc
  // cua preset vua bo cho toi khi so moi ve.
  FXLAST.delete(c);
  redraw();
}

// Mep trai va be ngang cua vach, tinh bang % khung. PHAI ra cung so voi
// `line_x()` trong text_render.py — cung cong thuc, va hai hang so `line_w`
// / `line_gap` deu doc tu CUNG MOT bang `FX` (server day sang qua /api/init),
// nen khong co hai bo so de ma lech nhau.
//
// Rieng o wrap thi khi `w = 0` (tu dong) chi Pillow moi biet — textWrapW()
// lo viec do, va no cung hoi chinh server.
// Cho dat cua tung lop, lay THANG tu bo ve — khong ben nao tinh lai.
// `card` co the tu co theo so dong chu, ma so dong thi chi Pillow moi biet;
// tinh lai ben JS la som muon hai ben lech nhau, dung cai bay da ghi o muc
// "18 hiệu ứng". Cung cach giai nhu textWrapW(): hoi mot lan roi cache theo
// chinh chu ky cua tam PNG.
const FXBOX = {};
// Bo box gan nhat cua TUNG clip. Trong luc doi so moi, giu nguyen cho cu thay
// vi tra null: null la ca ba lop bung ra phu kin khung roi thu lai: keo mot
// the chu la no chop lien tuc. Giu cho cu thi lop chi hoi tre mot nhip, dung
// nhu tam PNG chu von da tre 180ms.
const FXLAST = new WeakMap();

function fxBoxes(c) {
  if (!fxOf(c)) return null;
  const k = textKey(c);
  if (FXBOX[k]) { FXLAST.set(c, FXBOX[k]); return FXBOX[k]; }
  if (FXBOX[k] === undefined) {
    FXBOX[k] = null;                             // dang hoi — khong hoi lai
    api('/api/text-fx?j=' + encodeURIComponent(k))
      .then(r => {
        FXBOX[k] = r.boxes || {};
        FXLAST.set(c, FXBOX[k]);
        ovSig = '';                              // co lop doi -> dung lai the
        buildOverlayEls(); paintStage(PVT); paintOvEdit();
      })
      .catch(() => { FXBOX[k] = {}; });
  }
  return FXLAST.get(c) || null;
}

// Box (px khung 1080x1920) -> style tuyet doi theo % cua khung xem thu.
const fxBoxCss = b => `left:${(b[0] / 1080 * 100).toFixed(4)}%;top:${
  (b[1] / 1920 * 100).toFixed(4)}%;width:${(b[2] / 1080 * 100).toFixed(4)}%;height:${
  (b[3] / 1920 * 100).toFixed(4)}%`;

function fxPartClip(c, st) {
  const ad = animDur(c), off = Math.min(st.lag * ad, Math.max(0, (c.dur || 0) - 0.05));
  return {at: (c.at || 0) + off, dur: (c.dur || 0) - off,
          adur: c.adur, anim_in: st.ain, anim_out: c.anim_out};
}

// Chi phan quyet dinh HINH DANG tam PNG moi di theo URL — them 'at'/'dur' vao
// day la moi lan keo clip lai ve lai anh, va cache ben server thanh vo dung.
function textStyle(c) {
  const d = (TEXTC && TEXTC.def) || {};
  const o = {};
  for (const k in d) o[k] = (c && c[k] != null) ? c[k] : d[k];
  return o;
}

// ------------------------------------------------ be ngang o wrap cua the chu
// `w = 0` nghia la TU DONG: text_render.py xuong dong o gan het khung roi thu
// o lai bang dung dong dai nhat, tuc o wrap om sat chu. Khung chon tren khung
// xem thu dung chinh so do, nen no bang do dai chu that su — va keo hai tay
// nam vao la chu xuong dong ngay.
//
// Be ngang do chi Pillow moi biet (phu thuoc font, do dam, co chu), nen phai
// hoi server. Cache theo dung chu ky cua tam PNG; server cung cache san goi do
// cung tam PNG nen lan hoi nay khong ve lai anh lan hai.
const TXWCACHE = {};
const textKey = c => JSON.stringify(textStyle(c));

// Khoa cache be ngang o wrap PHAI BO x/y ra. Be ngang khong phu thuoc cho dat:
// Pillow xuong dong o 94% khung roi thu o lai bang dong dai nhat — do duoc,
// cung mot the chu o x = 20 / 50 / 80 deu ra w = 10,19. Nhung textStyle() co
// ca x lan y, nen lay ca goi lam khoa thi MOI LAN keo hay can le la mot lan
// cache miss, va textWrapW() tra ve so tam 60 trong luc doi server.
//
// Voi mot the chu rong ~10% thi hop bi bao rong gap sau, tuc can le / can deu
// ngang tinh tren mot hop sai han. Van gui `textKey` (co x/y) len server —
// day dung la khoa cua tam PNG ma the <img> se xin ngay sau do, nen mot lan
// goi lam am ca hai.
const textWKey = c => {
  const {x, y, ...rest} = textStyle(c);
  return JSON.stringify(rest);
};

function textWrapW(c) {
  const st = textStyle(c);
  if (+st.w > 0) return +st.w;
  const k = textWKey(c);
  if (TXWCACHE[k] != null) return TXWCACHE[k];
  if (TXWCACHE[k] === undefined) {
    TXWCACHE[k] = null;               // dang hoi — khong hoi lai lan nua
    api('/api/text-measure?j=' + encodeURIComponent(textKey(c)))
      .then(m => { TXWCACHE[k] = +m.w > 0 ? +m.w : 60; paintOvEdit(); })
      .catch(() => { TXWCACHE[k] = 60; });
  }
  return 60;                          // so tam trong luc doi
}

const autoTotal = () => Math.max(hookReady() ? clipEnd(HK) : 0, scenesTotal(),
                                 trackEnd(VO), trackEnd(MU),
                                 trackEnd(BR), trackEnd(TX), remotionTotal());
const hasAnyLayer = () => !!(hookReady() || (PLAN && PLAN.length)
  || VO.length || MU.length || BR.length || TX.length
  || (REM && REM.layers && REM.layers.length)
  || (curInfo && curInfo.bgimg) || NGTEXT.trim());
// Nen / vach nguon khong co do dai rieng. Neu day la noi dung duy nhat, dung
// 5 giay de van co mot timeline/render hop le. Project hoan toan rong van bi
// khoa bang hasAnyLayer().
const planTotal = () => autoTotal() || ((curInfo && curInfo.bgimg) || NGTEXT.trim() ? 5 : 0);
// Be ngang cua mot TRACK (het do dai video). Doi ten tu ten cu vi "lane"
// gio mang nghia khac: cac TANG chong nhau ben trong track b-roll / chu.
// Be ngang cua mot track. Toi thieu la vua het khung nhin: luc "Vua khung"
// tren video ngan hon FIT_MIN, phan sau video la khoang trong — track ma dung
// ngay o cuoi video thi nua khung ben phai tron rong, khong co vach thoi gian
// va cung khong keo clip ra do duoc.
// Be ngang cot nhan doc lai TU DOM, khong chep cung con so: no khai o CSS
// (--labw) va con thu hep o man hinh nho. Lech mot pixel la playhead lech
// khoi vach thoi gian va "vua khung" tinh sai.
let LABW = 180;                  // = --labw; syncLabW() doc lai so that luc chay
function syncLabW() {
  const el = document.querySelector('.trk.rul>.lab');
  if (el && el.offsetWidth) LABW = el.offsetWidth;
}
const viewW = () => ($('tracks').clientWidth || 900) - LABW - 2;
const trackW = () => Math.max(120, planTotal() * PXS, viewW());

// "Vua khung" luon cho nhin thay it nhat bay nhieu giay. Video ngan hon thi
// van giu muc thu nho nay chu khong phong to het co — clip that thuong tren
// 60s, de no tu dong nhay ve muc rat to o video ngan roi lai phai thu nho tay
// khi video dai ra la doi zoom lien tuc.
const FIT_MIN = 40;

function fitZoom() {
  // tru cot nhan, vien va cho cho nut + o cuoi track nguon
  const w = ($('tracks').clientWidth || 900) - LABW - 2 - 62;
  const t = Math.max(planTotal(), FIT_MIN);
  PXS = t > 0 ? Math.max(0.02, w / t) : 20;
}
// Phong to het co thi khung van con nhin thay bay nhieu giay. Chan o day de
// timeline khong bao gio dai hon khung nhin voi video co do dai thuong gap —
// thanh cuon ngang duoi day bang dung la thu kho chiu nhat khi dung.
const ZOOM_SPAN = 20;
const zoomMax = () => viewW() / ZOOM_SPAN;

function setZoom(f) {
  const t = planTotal(); if (!t) return;
  ZFIT = false;                    // da tu zoom -> cho phep cuon ngang
  const box = $('tracks'), mid = (box.scrollLeft + box.clientWidth / 2 - LABW) / PXS;
  PXS = Math.max(2, Math.min(zoomMax(), PXS * f));
  drawAll();
  box.scrollLeft = Math.max(0, mid * PXS + LABW - box.clientWidth / 2);
}

// Zoom neo vao MOT DIEM tren man hinh thay vi vao giua khung — giay dang nam
// duoi diem do phai o nguyen cho khi phong to. Day la thu chum / toa hai ngon
// can: neo vao giua hai ngon thi cam giac dung nhu keo giay cao su.
// Ve lai bang redrawTracks() chu khong drawAll(): mot cu chum ban ra hang chuc
// frame, ma drawAll() con dong bo the <video>/<audio> va ve lai kho source.
// drawAll() chay dung mot lan luc nhac tay (pinchEnd).
function zoomAt(f, clientX) {
  const t = planTotal(); if (!t) return false;
  const box = $('tracks'), r = box.getBoundingClientRect();
  const px = Math.max(LABW, clientX - r.left);      // diem neo, tinh trong khung
  const at = (box.scrollLeft + px - LABW) / PXS;    // giay dang o duoi hai ngon
  const next = Math.max(2, Math.min(zoomMax(), PXS * f));
  if (Math.abs(next - PXS) < 1e-4) return false;
  ZFIT = false; PXS = next;
  redrawTracks();
  box.scrollLeft = Math.max(0, at * PXS + LABW - px);
  return true;
}

// ==================================================================== modal
// KHONG dong popup khi bam ra ngoai. Popup nhap bai chua tieu de, ten nguon,
// lua chon anh va ca loi doc da sua tay — mot cu bam truot ra nen la mat sach,
// khong hoi lai duoc. Muon dong thi co nut Dong/Huy va phim Esc, ca hai deu la
// thao tac co chu dich.
//
// MODAL_BUSY: dang co job chay trong popup (tai anh, doc giong). Luc do Esc
// cung khong dong — dong roi thi vong hoi tien do mat cho ghi, ma job van chay
// tiep o server, khong ai tat duoc nua.
let MODAL_BUSY = false;

function closeModal(force) {
  if (MODAL_BUSY && !force) return;
  MODAL_BUSY = false;
  // Kho source o dien thoai duoc MUON vao popup (di chuyen han node, khong
  // clone) — de moi handler da gan trong initSourceBox() con nguyen. Phai tra
  // no ve cho cu TRUOC khi don ruot modalroot, khong thi ca bang bi xoa han
  // va lan mo sau khong con gi.
  srcRestore();
  // Nghe thu trong kho nhac phat bang doi tuong Audio roi — dong popup ma
  // khong tat thi bai van keu trong khi khong con nut nao de dung.
  mlStop();
  $('modalroot').innerHTML = '';
}

function modalBusy(on) { MODAL_BUSY = !!on; }

function openModal(title, bodyHTML, footHTML) {
  MODAL_BUSY = false;
  $('modalroot').innerHTML = `<div class="mask" id="mask">
    <div class="modal"><h3>${esc(title)}</h3>
      <div class="mb">${bodyHTML}</div>
      <div class="mf">${footHTML}</div></div></div>`;
  document.onkeydown = e => { if (e.key === 'Escape') closeModal(); };
}

// -------------------------------------------------- trinh duyet file trong may
function openBrowser({title, kinds, start, multi, onPick, extraFoot}) {
  let picked = [];
  openModal(title,
    `<div class="crumbs" id="fbcrumbs" style="border:none;padding:0 0 9px"></div>
     <div class="fb" id="fblist"></div>
     <div class="hint" id="fbnote" style="margin-top:9px"></div>`,
    `${extraFoot || ''}<span class="sp"></span>
     <button onclick="closeModal()">Đóng</button>
     <button class="go" id="fbok" disabled>Chọn</button>`);

  async function go(p) {
    const d = await api('/api/files?path=' + encodeURIComponent(p)
                        + '&kinds=' + encodeURIComponent(kinds));
    lastBrowse = d.path;
    $('fbcrumbs').innerHTML = '';
    d.crumbs.forEach((c, i) => {
      if (i) $('fbcrumbs').insertAdjacentHTML('beforeend', '<s>/</s>');
      const a = document.createElement('a');
      a.textContent = c.name; a.onclick = () => go(c.path);
      $('fbcrumbs').appendChild(a);
    });
    const rows = d.dirs.map(x =>
      `<div class="it" data-dir="${esc(x.path)}"><span class="k">DIR</span>
        <span class="nm">${esc(x.name)}</span></div>`).join('')
      + d.files.map(x => {
        const inFolder = x.path === cur + '/' + x.name;   // da nam trong folder
        return `<div class="it" data-file="${esc(x.path)}"><span class="k">${x.kind}</span>
        <span class="nm">${esc(x.name)}</span>
        ${inFolder ? '<span class="hint" style="color:var(--phos)">đã có</span>' : ''}
        <span class="hint">${(x.size / 1048576).toFixed(1)}M</span></div>`;
      }).join('');
    $('fblist').innerHTML = rows || '<div class="empty">Không có file phù hợp.</div>';
    $('fblist').querySelectorAll('[data-dir]').forEach(el => {
      el.onclick = () => { picked = []; go(el.dataset.dir); };
    });
    $('fblist').querySelectorAll('[data-file]').forEach(el => {
      el.onclick = () => {
        const f = el.dataset.file;
        if (multi) {
          const i = picked.indexOf(f);
          if (i < 0) picked.push(f); else picked.splice(i, 1);
        } else picked = [f];
        $('fblist').querySelectorAll('[data-file]').forEach(x =>
          x.classList.toggle('pick', picked.includes(x.dataset.file)));
        $('fbok').disabled = !picked.length;
        $('fbnote').textContent = picked.length ? picked.length + ' file' : '';
      };
    });
    $('fbok').disabled = !picked.length;
  }
  $('fbok').onclick = () => onPick(picked);
  go(start);
}

// ==================================================================== thu muc
// Trang thai bien tap chi song trong phien WebUI, tach khoi _plan.json: di ra
// breadcrumb roi quay lai project phai tiep tuc dung clip/playhead dang lam.
// MULTI tren timeline giu THAM CHIEU object, nhung loadPlan() tao object moi;
// vi vay cache chi so roi noi lai tham chieu sau khi plan da nap xong.
const PROJECT_VIEW = new Map();

function viewArr(kind) {
  return kind === 'scene' ? PLAN : kind === 'broll' ? BR : kind === 'text' ? TX
       : kind === 'voice' ? VO : kind === 'music' ? MU
       : kind === 'remotion' ? remotionArr() : null;
}

function rememberProjectView() {
  if (!cur || !curInfo || !PLAN) return;
  const multi = MULTI.map(x => {
    const a = viewArr(x.k), i = a ? a.indexOf(x.c) : -1;
    return i >= 0 ? {k: x.k, i} : null;
  }).filter(Boolean);
  PROJECT_VIEW.set(cur, {
    kind: SELKIND,
    index: SELKIND === 'scene' ? SEL : SELI,
    multi,
    time: PVT
  });
}

function restoreProjectView(path) {
  const s = PROJECT_VIEW.get(path);
  if (!s) { PVT = 0; return false; }
  const a = viewArr(s.kind);
  if (a) {
    if (!a.length) {
      SELKIND = 'scene'; SEL = 0; SELI = 0;
    } else {
      const i = Math.max(0, Math.min(a.length - 1, Number(s.index) || 0));
      SELKIND = s.kind;
      if (s.kind === 'scene') SEL = i; else SELI = i;
    }
  } else {
    // Hook / Nguon / Nen khong nam trong mang clip nhung van la selection hop le.
    SELKIND = s.kind || 'scene'; SEL = 0; SELI = 0;
  }
  MULTI = (s.multi || []).map(x => {
    const clips = viewArr(x.k), c = clips && clips[x.i];
    return c ? {k: x.k, c} : null;
  }).filter(Boolean);
  PVT = Math.max(0, Math.min(planTotal(), Number(s.time) || 0));
  return true;
}

function setAutomationLock(lock) {
  AUTLOCK = !!(lock && lock.locked);
  document.body.classList.toggle('automation-locked', AUTLOCK);
  if (AUTLOCK) {
    clearTimeout(saveTimer); savePend = false;
  }
  paintAutomationMarker(AUTLOCK ? lock : null);
}

function automationTarget(area) {
  const choices = {
    source: ['#sourcecol', '.trk[data-t="src"]'],
    voice: ['#t-voice', '.trk[data-t="audio"]'],
    timeline: ['.trk[data-t="src"]', '#tracks'],
    render: ['.renderdock', '.stagectl']
  };
  for (const sel of (choices[area] || choices.timeline)) {
    const el = document.querySelector(sel);
    if (el && el.getClientRects().length) return el;
  }
  return $('tracks') || $('deckwrap');
}

function paintAutomationMarker(lock=AUTOMATION_MARKER_LOCK) {
  AUTOMATION_MARKER_LOCK = lock;
  let tip = $('automationMarker');
  if (!lock || !lock.locked || !$('deckwrap') || $('deckwrap').style.display === 'none') {
    if (tip) tip.remove();
    return;
  }
  if (!tip) {
    tip = document.createElement('div');
    tip.id = 'automationMarker'; tip.className = 'automation-marker';
    document.body.appendChild(tip);
  }
  const area = lock.area || 'timeline';
  tip.dataset.area = area;
  tip.innerHTML = `<i></i><span>${esc(lock.stage || 'Hệ thống đang xử lý')}</span>`
    + `<b>${Math.max(0, Math.min(100, Number(lock.progress) || 0))}%</b>`;
  const target = automationTarget(area), r = target.getBoundingClientRect();
  const tw = tip.offsetWidth || 250, th = tip.offsetHeight || 38;
  let left = r.left + Math.min(r.width - tw - 8, Math.max(8, r.width * .5 - tw * .5));
  let top = r.top + 8;
  if (area === 'source') { left = r.left + 8; top = r.top + 52; }
  if (area === 'render') { left = r.right - tw; top = r.top - th - 8; }
  tip.style.left = Math.max(8, Math.min(innerWidth - tw - 8, left)) + 'px';
  tip.style.top = Math.max(8, Math.min(innerHeight - th - 8, top)) + 'px';
}
addEventListener('resize', () => paintAutomationMarker(), {passive: true});
addEventListener('scroll', () => paintAutomationMarker(), {passive: true, capture: true});

function stopProjectEvents() {
  clearTimeout(PROJECT_EVENT_TIMER); PROJECT_EVENT_TIMER = null;
  if (PROJECT_EVENTS) PROJECT_EVENTS.close();
  PROJECT_EVENTS = null; PROJECT_EVENT_REV = null; PROJECT_EVENT_BUSY = false;
  setAutomationLock(null);
}

async function reloadAutomationRevision(path) {
  if (PROJECT_EVENT_BUSY || path !== cur) return;
  PROJECT_EVENT_BUSY = true;
  try {
    rememberProjectView();
    curInfo = await api('/api/folder?path=' + encodeURIComponent(path));
    if (path !== cur) return;
    await loadPlan(false, false);
    if (path !== cur) return;
    restoreProjectView(path);
    drawAll(); tickPlayhead(); histReset();
  } catch (e) {
    console.warn('realtime timeline:', e);
  } finally { PROJECT_EVENT_BUSY = false; }
}

function startProjectEvents(path) {
  stopProjectEvents();
  const es = new EventSource('/api/project-events?path=' + encodeURIComponent(path));
  PROJECT_EVENTS = es;
  es.addEventListener('project', e => {
    if (path !== cur || es !== PROJECT_EVENTS) return;
    let d; try { d = JSON.parse(e.data); } catch (_) { return; }
    const wasLocked = AUTLOCK;
    setAutomationLock(d.lock);
    if (PROJECT_EVENT_REV === null) { PROJECT_EVENT_REV = d.revision; return; }
    if (d.revision !== PROJECT_EVENT_REV) {
      PROJECT_EVENT_REV = d.revision;
      if (AUTLOCK || wasLocked) {
        clearTimeout(PROJECT_EVENT_TIMER);
        PROJECT_EVENT_TIMER = setTimeout(() => reloadAutomationRevision(path), 180);
      }
    }
  });
}

function clearWorkspace(note='Chọn một project chấm xanh để mở Bàn dựng.') {
  // Phai ghi not folder cu TRUOC khi bo cur/PLAN; planDoc() doc hai bien nay.
  rememberProjectView();
  flushPlan();
  stopProjectEvents();
  HINTS = null; HINTASK = 0; hintClose();  // ra khoi project thi goi y khong con nghia
  VTL = null; vselExit();
  pvStop();
  setRenderOutput(null);
  cur = null; curInfo = null; PLAN = null;
  MENUS = {}; ALLM = []; VIDS = {}; ZOOM = {}; BVIDS = {};
  HTEXT = ''; HTPL = ''; NGTEXT = '';
  HK = {at: 0, in: 0, dur: 5}; VO = []; MU = []; BR = []; TX = []; REM = null;
  MUAUTO = true; VTOTAL = 0; MTOTAL = 0; PXS = 0; ZFIT = true;
  SEL = 0; SELI = 0; SELKIND = 'scene'; MULTI = [];
  SRCSIG = null;                 // project khac -> bang source phai ve lai
  document.body.classList.remove('home-open', 'project-open');
  $('decktitle').textContent = 'Bàn dựng';
  $('deckrefresh').title = 'Làm mới source từ folder dự án';
  $('deckinfo').textContent = '';
  $('deckwrap').style.display = 'none';
  $('deckhome').style.display = 'none';
  $('deckempty').style.display = '';
  $('deckempty').textContent = note;
  histReset();
  updateProjectCreateUI();
}

function updateProjectCreateUI() {
  const b = $('newproj'); if (!b) return;
  b.disabled = false;
  b.title = 'Tạo project mới trên Desktop';
}

async function browse(path) {
  const nav = ++NAVSEQ;
  // Breadcrumb/rail da sang folder khac thi workspace cung phai bo project
  // cu ngay. Truoc day browse() chi ve lai thanh folder, con cur/PLAN van giu
  // nguyen nen folder rong lai hien canh cua project vua mo.
  clearWorkspace('Folder này chưa mở project. Chọn project chấm xanh hoặc tạo project mới.');
  let d;
  try { d = await api('/api/ls?path=' + encodeURIComponent(path)); }
  catch (e) {
    if (nav === NAVSEQ) $('deckempty').textContent = e.message;
    return;
  }
  if (nav !== NAVSEQ) return;
  BROWSE_PATH = d.path; BROWSE_PROJECT = !!d.inside_project;
  updateProjectCreateUI();
  $('crumbs').innerHTML = '';
  d.crumbs.forEach((c, i) => {
    const a = document.createElement('a');
    // Dau / thuoc luon hitbox cua cap ke tiep, khong con mot ky tu dung rieng
    // cao 16px ma nguoi dung bam vao lai khong co phan hoi.
    a.textContent = (i ? '/ ' : '') + c.name;
    a.onclick = () => browse(c.path);
    $('crumbs').appendChild(a);
  });
  readyDirs = d.dirs.filter(x => x.ready).map(x => x.path);
  const ul = $('dirs'); ul.innerHTML = '';
  if (!d.dirs.length) ul.innerHTML = '<li class="empty">Không có thư mục con.</li>';
  d.dirs.forEach(x => {
    const li = document.createElement('li');
    li.className = x.ready ? 'project' : 'folder';
    li.innerHTML = x.ready
      ? `<span class="dot ok"></span><span class="nm">${esc(x.name)}</span>`
      : `<span class="nm">${esc(x.name)}</span>`;
    li.tabIndex = 0;
    li.setAttribute('role', 'button');
    li.title = x.ready
      ? 'Bấm để mở project'
      : 'Bấm để mở thư mục';
    const open = async () => {
      // Cham xanh = project dung duoc, mot click mo ban dung. Cham xam = thu
      // muc thuong, mot click di vao; truoc day bat nhay dup nen rat de tuong
      // click bi hong.
      if (!x.ready) { browse(x.path); return; }
      // Project dang mo la diem den hien tai, khong phai nut refresh. Goi lai
      // select() se nap lai plan va lam mat SEL/SELI/MULTI, playhead, inspector.
      // Khoa ca click va Enter/Space nhung van giu the trong tab order de nguoi
      // dung nhan biet ro project nao dang active.
      if (x.path === cur && curInfo) return;
      [...ul.children].forEach(n => {
        n.classList.remove('sel');
        n.removeAttribute('aria-current');
        n.removeAttribute('aria-disabled');
        if (n.classList.contains('project')) n.title = 'Bấm để mở project';
      });
      li.classList.add('sel', 'loading');
      try {
        await select(x.path);
        if (x.path === cur && curInfo) {
          li.classList.add('sel');
          li.setAttribute('aria-current', 'page');
          li.setAttribute('aria-disabled', 'true');
          li.title = 'Project đang mở — click lại không tải lại timeline';
        }
      }
      finally { li.classList.remove('loading'); }
    };
    li.onclick = open;
    li.onkeydown = e => {
      if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); open(); }
    };
    ul.appendChild(li);
  });
  $('ndir').textContent = readyDirs.length + ' san sang';
  // Neu chinh path nay la project (vi du vua tao xong) thi mo timeline. API
  // khong tra folder con cua project, nen day la diem cuoi cua dieu huong.
  if (d.project && nav === NAVSEQ) await select(path);
}

async function select(path) {
  const nav = ++NAVSEQ;
  HOMESEQ++;                         // response quet Home cu khong duoc ve chen UI
  document.body.classList.remove('home-open');
  document.body.classList.add('project-open');
  $('decktitle').textContent = 'Bàn dựng';
  $('deckrefresh').title = 'Làm mới source từ folder dự án';
  $('deckhome').style.display = 'none';
  // Ghi not sua doi cua folder DANG mo truoc khi doi sang folder khac —
  // planDoc() doc cur/PLAN nen phai chay khi hai bien do con tro dung cho.
  rememberProjectView();
  flushPlan();
  // doi folder thi nap lai chu hook; con lam moi chinh folder nay (doi nhac,
  // tao voice xong...) thi giu nguyen chu dang go
  const same = (path === cur);
  // Goi y bam theo voice.wav cua DUNG mot project — mang sang folder khac la
  // sai het moc. Lam moi chinh folder dang mo thi giu nguyen.
  if (!same) { HINTS = null; HINTASK = 0; hintClose(); VTL = null; vselExit(); }
  if (!same) setRenderOutput(null);
  cur = path; curInfo = null; PLAN = null;
  SEL = 0; SELI = 0; SELKIND = 'scene'; MULTI = [];
  updateProjectCreateUI();
  if (!same) { HTEXT = ''; HTPL = ''; }
  $('deckempty').style.display = ''; $('deckwrap').style.display = 'none';
  $('deckempty').textContent = 'Đang đọc...';
  let info;
  try { info = await api('/api/folder?path=' + encodeURIComponent(path)); }
  catch (e) {
    if (nav === NAVSEQ) $('deckempty').textContent = e.message;
    return;
  }
  if (nav !== NAVSEQ) return;
  curInfo = info;
  $('deckempty').style.display = 'none'; $('deckwrap').style.display = '';
  if (!await loadPlan(false, same, nav)) return;
  if (nav !== NAVSEQ) return;
  await ensureBrandPngs();
  if (nav !== NAVSEQ) return;
  restoreProjectView(path);
  await reattachJob();   // folder nay con job chay do (tai lai trang) thi bat lai
  if (nav !== NAVSEQ) return;
  drawAll();
  tickPlayhead();
  histReset();           // lich su hoan tac rieng cho tung folder
  peekHints();           // khong await: chi de hien hang hoi o cuoi timeline
  startProjectEvents(path);
}

// Doc lai folder ma KHONG nap lai nguyen _plan.json. Day la nut danh cho luc
// nguoi dung them/xoa source truc tiep trong Finder: canh cu va moi layer dang
// bien tap phai giu nguyen, chi doi phan file that su da thay doi tren dia.
async function refreshProject() {
  if (!cur || !curInfo) return;
  const btn = $('deckrefresh'), oldInfo = curInfo;
  btn.disabled = true; btn.textContent = '…';
  try {
    // Ghi chac dot sua dang do truoc khi soi dia. flushPlan() khong await fetch,
    // nen o day goi thang endpoint de nut refresh khong dua voi auto-save.
    clearTimeout(saveTimer); savePend = false;
    if (canSave()) {
      commitHist();
      await api('/api/plan-save', {method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(planDoc())});
    }

    const before = new Set((oldInfo.sources || []).map(base));
    const freshInfo = await api('/api/folder?path=' + encodeURIComponent(cur));
    const after = new Set((freshInfo.sources || []).map(base));
    const added = [...after].filter(n => !before.has(n));
    const removed = [...before].filter(n => !after.has(n));

    // /api/plan con cung cap menu motion, do dai video va zoom-room moi. Chi
    // lay metadata do; KHONG lay d.scenes vi mot file vua bi xoa se lam server
    // roi ve auto_plan(), de lai toan bo timing dang bien tap.
    curInfo = freshInfo;
    const railCount = $('dirs').querySelector('li.sel .ct');
    if (railCount) railCount.textContent = freshInfo.sources.length || '';
    const d = await api('/api/plan?path=' + encodeURIComponent(cur));
    MENUS = d.menus; ALLM = d.all; VIDS = d.vids || {}; ZOOM = d.zoom || {}; BVIDS = d.bvids || {};
    const vset = new Set((curInfo.voices || []).map(x => x.src));
    const mset = new Set((curInfo.musics || []).map(x => x.src));
    VO = VO.filter(c => vset.has(c.src)); MU = MU.filter(c => mset.has(c.src));
    VO.forEach(c => clampClip(c, audioLen('voice', c)));
    MU.forEach(c => clampClip(c, audioLen('music', c)));
    laneFix(VO); laneFix(MU);
    VTOTAL = trackEnd(VO);
    MTOTAL = Math.max(0, ...(curInfo.musics || []).map(x => x.dur || 0));
    WKEY = Date.now();

    const oldPlan = PLAN || [];
    const kept = oldPlan.filter(s => after.has(s.src));
    const droppedScenes = oldPlan.length - kept.length;
    PLAN = kept;
    // Source moi noi vao CUOI timeline. Source cu dang khong duoc dung van giu
    // nguyen la khong dung; doi chieu voi danh sach folder cu chu khong doi
    // chieu voi PLAN, neu khong moi lan refresh no lai tu chen vao timeline.
    for (const n of added) {
      const vd = VIDS[n];
      PLAN.push({src: n, in: 0,
                 dur: vd ? Math.round(vd * 100) / 100 : 4,
                 motion: vd ? 'still' : ((MENUS[n] || ['still'])[0])});
    }
    PLAN.forEach(s => { s.dur = capDur(s, s.dur); });

    MULTI = []; SELKIND = 'scene';
    SEL = Math.min(SEL, Math.max(0, (PLAN || []).length - 1));
    PXS = 0; ZFIT = true;
    fixMotions();
    $('deckempty').style.display = 'none'; $('deckwrap').style.display = '';
    drawAll(); savePlanSoon();
    const bits = [];
    if (added.length) bits.push(`thêm ${added.length} source`);
    if (removed.length) bits.push(`bỏ ${removed.length} source`);
    if (droppedScenes && droppedScenes !== removed.length)
      bits.push(`gỡ ${droppedScenes} cảnh khỏi timeline`);
    toast(bits.length ? `Đã làm mới: ${bits.join(' · ')}` : 'Folder không có thay đổi');
    histReset();
  } catch (e) {
    toast('Không làm mới được: ' + e.message);
  } finally {
    btn.disabled = false; btn.textContent = '↻';
  }
}

async function loadPlan(reset, keepHook, nav=0) {
  // timeline khong con doi phai co giong doc moi ton tai
  {
    const folder = cur;
    const d = await api('/api/plan?path=' + encodeURIComponent(folder)
                        + (reset ? '&reset=1' : ''));
    if (nav && nav !== NAVSEQ) return false;
    PLAN = Array.isArray(d.scenes) ? d.scenes : []; MENUS = d.menus; ALLM = d.all;
    VIDS = d.vids || {}; ZOOM = d.zoom || {}; BVIDS = d.bvids || {};
    VTOTAL = d.voice_total || 0; PXS = 0;
    // Plan cu (luu hoi chua chan) co the co canh video dai hon ca file
    PLAN.forEach(s => { s.dur = capDur(s, s.dur); });
    MTOTAL = Math.max(0, ...(curInfo.musics || []).map(x => x.dur || 0)); WKEY = Date.now();
    if (!reset && !keepHook) {
      HTEXT = (d.hook || {}).text || ''; HTPL = (d.hook || {}).template || '';
      NGTEXT = (d.nguon || {}).text || '';
      NGBO = (d.nguon || {}).bo || NGBO;
      MUAUTO = (d.music_auto !== false);
    }
    // Reset timing van phai nap volume vua duoc job Nhap bai ghi vao plan.
    // Neu de trong khoi !reset, loadPlan(true) se giu gia tri cu tren UI roi
    // autosave de nguoc len +6 dB moi cua backend.
    VOICEDB = Number.isFinite(+d.voice_db)
      ? Math.max(-12, Math.min(6, +d.voice_db)) : 0;
    HK = Object.assign({at: 0, in: 0, dur: 5}, d.hook || {});
    const asArr = x => !x ? [] : (Array.isArray(x) ? x : [x]);
    // _plan.json co the con mang clip cu sau khi file tieng bi xoa ngoai UI.
    // Khong co file that thi ep track rong, khong de clip ma mo khoa Tao clip.
    const voices = curInfo.voices || [], musics = curInfo.musics || [];
    VO = voices.length ? asArr(d.voice) : [];
    MU = musics.length ? asArr(d.music) : [];
    // Plan cu chua gan src: noi tung clip voi file duy nhat truoc day.
    // Chi tu sinh clip khi khoa track CHUA TON TAI; [] la nguoi dung da xoa
    // het clip co chu dich va phai duoc giu rong.
    if (d.voice == null && voices.length)
      VO = [{src: voices[0].src, at: 0, in: 0, dur: voices[0].dur || 0}];
    VO.forEach(c => { if (!c.src && voices[0]) c.src = voices[0].src; });
    MU.forEach(c => { if (!c.src && musics[0]) c.src = musics[0].src; });
    VO = VO.filter(c => voices.some(x => x.src === c.src));
    MU = MU.filter(c => musics.some(x => x.src === c.src));
    VO.forEach(c => clampClip(c, audioLen('voice', c)));
    if (d.music == null && !MU.length && musics.length) { // nhac nen tu plan cu
      const need = Math.max(scenesTotal(), trackEnd(VO), HK.dur, 1);
      MU = [{src: musics[0].src, at: 0, in: 0,
             dur: Math.min(musics[0].dur || 0, need)}];
      MUAUTO = true;
    }
    MU.forEach(c => clampClip(c, audioLen('music', c)));
    laneFix(VO); laneFix(MU);
    VTOTAL = trackEnd(VO); MTOTAL = Math.max(0, ...musics.map(x => x.dur || 0));
    // Hai layer phu: khong co file nguon nen khong clampClip, chi sap theo
    // thoi gian de clipBounds() hieu dung "clip truoc / clip sau".
    BR = asArr(d.broll); TX = asArr(d.text);
    REM = d.remotion && typeof d.remotion === 'object' ? d.remotion : null;
    // laneFix chu khong chi sort: plan cu deu lan 0, va plan lam hoi con cho
    // chong lan co the co hai clip de len nhau — day cai sau xuong lan duoi
    // ngay luc nap, de moi thu tren timeline dung luat "mot lan khong chong".
    laneFix(BR); laneFix(TX);
  }
  if (HOOK && HOOK.ready) {
    const ts = HOOK.templates || [];
    if (HTPL && !ts.some(t => t.id === HTPL))   // id cu ("news") -> "dieucay:news"
      HTPL = (ts.find(t => t.id.endsWith(':' + HTPL)) || {}).id || '';
    if (!HTPL)                                   // mac dinh la bo cua kenh
      HTPL = (ts.find(t => t.id.startsWith(NGBO + ':')) || ts[0] || {}).id || '';
  }
  return true;
}

// ============================================================== ve 4 layer
function drawAll() {
  fixMotions();
  fitMusicBed();
  // PHAI dong bo be ngang cot nhan TRUOC fitZoom: viewW() tru di LABW, va
  // playhead dat theo chinh no. Thieu dong nay thi lan mo folder dau tien
  // LABW van giu gia tri khoi tao, va vach thoi gian lech khoi clip dung bang
  // chenh lech giua hai so — chi nhin thi tuong "clip bi lech", rat kho tim.
  syncLabW();
  if (ZFIT || !PXS) fitZoom();
  syncMedia();
  drawRuler();
  drawHookTrack(); drawOvTrack('text'); drawRemotionTrack(); drawOvTrack('broll');
  drawBgTrack(); drawSrcTrack(); drawVoiceTrack(); drawMusicTrack();
  drawSourceBox();
  // Cum mắt / khoá / thu gọn do applyLayerFolds() do ruot. Thieu dong nay thi
  // lan MO FOLDER dau tien cot nhan khong co nut nao ca — chung chi hien ra sau
  // lan redrawTracks() dau tien (tuc sau khi nguoi dung sua mot thu gi do).
  applyLayerFolds();
  drawInspector(); updateBar(); showTotal(); syncPh();
  pvReset();
  buildOverlayEls();
  refreshHookImg();
  paintStage(PVT);
}

function refreshHookImg() {
  const el = $('pvhook');
  if (curInfo.hook) el.src = fileURL(curInfo.hook) + '&t=' + Date.now();
  else if (HTEXT.trim() && HOOK && HOOK.ready)
    el.src = '/api/hook-preview?text=' + encodeURIComponent(HTEXT.trim())
           + '&template=' + encodeURIComponent(HTPL);
  else el.removeAttribute('src');

  // Vach nguon la component thu hai cua layer Hook nen tat theo cung mot mat.
  const ng = $('pvnguon'), u = layOff('hook') ? '' : nguonImgURL();
  if (u) { ng.src = u; ng.style.opacity = 1; }
  else { ng.removeAttribute('src'); ng.style.opacity = 0; }
}

function hookReady() {
  return !!(curInfo && (curInfo.hook || (HTEXT.trim() && HOOK && HOOK.ready)));
}

async function ensureBrandPngs() {
  if (!cur || !curInfo) return;
  try {
    if (HTEXT.trim() && HOOK && HOOK.ready && !curInfo.hook) {
      const r = await api('/api/hook-set', {method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({folder: cur, text: HTEXT.trim(), template: HTPL})});
      curInfo.hook = r.path;
    }
    if (NGTEXT.trim() && NGUON && NGUON.ready && !curInfo.nguon) {
      const r = await api('/api/nguon-set', {method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({folder: cur, text: NGTEXT.trim(), bo: NGBO})});
      curInfo.nguon = r.path;
    }
  } catch (e) { toast('Không tạo được PNG thương hiệu: ' + e.message); }
}

async function applyNguon(text, bo) {
  const t = (text || '').trim(), b = bo || NGBO;
  const changed = t !== NGTEXT || b !== NGBO;
  NGTEXT = t; NGBO = b;
  if (changed && curInfo) {
    try {
      const r = await api(t ? '/api/nguon-set' : '/api/nguon-clear', {method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({folder: cur, text: t, bo: b})});
      curInfo.nguon = t ? r.path : null;
      WKEY = Date.now();
    } catch (e) { toast('Không tạo được ảnh nguồn: ' + e.message); }
  }
  redraw();
}

async function applyHook(text, tpl) {
  const t = (text || '').trim(), changed = (t !== HTEXT || tpl !== HTPL);
  HTEXT = t; HTPL = tpl;
  if (changed && curInfo) {
    try {
      const r = await api(t ? '/api/hook-set' : '/api/hook-clear', {method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({folder: cur, text: t, template: tpl})});
      curInfo.hook = t ? r.path : null;
      WKEY = Date.now();
    } catch (e) { toast('Không tạo được ảnh hook: ' + e.message); }
  }
  redraw();
}

const fmtT = (t, step) => t < 60
  ? (step < 1 ? t.toFixed(1) : String(Math.round(t))) + 's'
  : Math.floor(t / 60) + ':' + String(Math.round(t % 60)).padStart(2, '0');

function drawRuler() {
  const b = $('t-rul'), total = planTotal();
  const w = trackW();
  b.style.width = w + 'px';
  if (!total) { b.innerHTML = ''; return; }
  const het = w / PXS;              // ke het be ngang track, khong dung o total
  // buoc chia thua theo muc zoom, du cho nhan khong dinh vao nhau
  const step = [0.5, 1, 2, 5, 10, 15, 30, 60, 120, 300, 600]
    .find(s => s * PXS >= 54) || 900;
  let html = '';
  for (let t = 0; t <= het + 1e-6; t += step) {
    const x = t * PXS;
    html += `<div class="tick maj" style="left:${x}px"></div>`
          + `<div class="tlab" style="left:${x}px">${fmtT(t, step)}</div>`;
    const h = t + step / 2;                 // vach phu giua hai moc
    if (step / 2 * PXS >= 13 && h <= het) {
      html += `<div class="tick" style="left:${h * PXS}px"></div>`;
    }
  }
  b.innerHTML = html;
  b.onmousedown = e => {                    // keo tha tren thuoc de tua
    e.preventDefault();
    const move = ev => seekAt(ev, b);
    move(e);
    const up = () => {
      document.removeEventListener('mousemove', move);
      document.removeEventListener('mouseup', up);
    };
    document.addEventListener('mousemove', move);
    document.addEventListener('mouseup', up);
  };
}

// Keo clip: 'head' doi diem vao, 'tail' doi do dai, 'move' doi cho dat.
// Gioi han cua mot clip tren track: khong duoc lan sang clip ben canh. Mot
// track la MOT duong tieng — hai clip chong nhau thi khi render amix se phat
// ca hai cung luc (chong tieng), ma tren timeline lai khong nhin ra.
function clipBounds(arr, k) {
  if (!arr || arr.length < 2 || k == null) return {lo: 0, hi: Infinity};
  return {lo: k > 0 ? clipEnd(arr[k - 1]) : 0,
          hi: k < arr.length - 1 ? (arr[k + 1].at || 0) : Infinity};
}

// ------------------------------------------------------------------ lan
// B-roll va the chu co nhieu LAN (lane) chong len nhau trong cung mot track:
// lan 0 duoi cung, lan cao ve de len tren — dung thu tu ma engine chong overlay.
// Clip khong khai `lane` (plan cu) coi nhu lan 0.
//
// TRONG MOT LAN thi van khong duoc chong nhau: nhin ra ngay clip nao dai bao
// nhieu, va thu tu de len nhau con ro rang. Muon hai clip cung hien mot luc thi
// tach chung ra hai lan — do moi la cho de lam viec do.
const LANE_H = {broll: 40, text: 36, remotion: 34, voice: 44, music: 32};
const laneOf = c => Math.max(0, Math.round(c.lane || 0));
const laneCount = arr => arr.reduce((m, c) => Math.max(m, laneOf(c) + 1), 1);
const laneKind = arr => arr === BR ? 'broll' : arr === TX ? 'text'
                         : arr === VO ? 'voice' : arr === MU ? 'music' : null;

// Bo lan rong o giua sau khi keo/xoa, de khong con hang trong lo lung
function laneCompact(arr) {
  const used = [...new Set(arr.map(laneOf))].sort((a, b) => a - b);
  const map = new Map(used.map((v, i) => [v, i]));
  arr.forEach(c => { c.lane = map.get(laneOf(c)); });
}

// Hai clip co dam vao nhau khong (chi xet thoi gian, khong xet lan)
const hitAt = (o, at, dur) => at < clipEnd(o) - 0.001
                              && (o.at || 0) < at + dur - 0.001;

// Lan `ln` co con cho cho mot clip dai `dur` dat tai `at` khong
const laneFree = (arr, c, ln, at, dur) =>
  !arr.some(o => o !== c && laneOf(o) === ln && hitAt(o, at, dur));

// Khe trong dang CHUA clip `c`, dung cho keo hai dau (resize).
function laneWindow(arr, c) {
  const ln = laneOf(c), at = c.at || 0;
  let lo = 0, hi = Infinity;
  for (const o of arr) {
    if (o === c || laneOf(o) !== ln) continue;
    const s = o.at || 0, e = clipEnd(o);
    if (e <= at + 0.001) lo = Math.max(lo, e);
    if (s >= at + c.dur - 0.001) hi = Math.min(hi, s);
  }
  return {lo, hi};
}

// Cho dat hop le GAN con tro nhat tren cung mot lan. Khac laneWindow(), ham
// nay xet TAT CA khe trong, nen keo qua tam hang xom thi clip nhay sang khe
// truoc/sau no. Ket qua van khong chong nhau khi tha.
function laneMoveAt(arr, c, ln, want, dur) {
  const others = arr.filter(o => o !== c && laneOf(o) === ln)
                    .sort((a, b) => (a.at || 0) - (b.at || 0));
  let lo = 0, best = null, dist = Infinity;
  const take = hi => {
    if (hi < lo - 0.001) return;
    const at = Math.max(lo, Math.min(want, hi));
    const d = Math.abs(at - want);
    if (d < dist - 0.0001 || (Math.abs(d - dist) < 0.0001 && at > (best ?? -1))) {
      best = at; dist = d;
    }
  };
  for (const o of others) {
    take((o.at || 0) - dur);
    lo = Math.max(lo, clipEnd(o));
  }
  take(Infinity);
  return Math.max(0, best == null ? want : best);
}

// Cho dat cho mot clip moi: uu tien ngay tai thanh trang, lan nao con trong o
// do thi dung lan do, het lan thi mo lan moi. Truoc day khong co lan nen cho
// ban la phai day ra cuoi timeline — dat hai the chu cung mot thoi diem la
// khong lam duoc.
function freeSlotAt(arr, dur, at=PVT) {
  at = Math.round(Math.max(0, at || 0) * 100) / 100;
  const n = laneCount(arr);
  for (let ln = 0; ln < n; ln++)
    if (laneFree(arr, null, ln, at, dur)) return {at, lane: ln};
  return {at, lane: n};
}

const freeSlot = (arr, dur) => freeSlotAt(arr, dur, PVT);

// Plan cu, hoac plan lam trong luc con cho chong lan, co the co hai clip de len
// nhau cung mot lan. Day cai sau xuong lan trong gan nhat de dua ve dung luat.
function laneFix(arr) {
  arr.sort(byLaneAt);
  const placed = [];
  for (const c of arr) {
    let ln = laneOf(c);
    while (placed.some(o => laneOf(o) === ln && hitAt(o, c.at || 0, c.dur))) ln++;
    c.lane = ln;
    placed.push(c);
  }
  laneCompact(arr);
  arr.sort(byLaneAt);
}

function clipDrag(e, clip, mode, srcLen, arr, k) {
  e.preventDefault(); e.stopPropagation();
  // B-roll va the chu khong co "diem cat trong file nguon": mot tam anh tinh
  // thi keo dau clip chi la doi cho bat dau, khong phai tua vao trong file.
  const noIn = (arr === BR || arr === TX);
  const lanek = laneKind(arr);
  const ovk = arr === BR ? 'broll' : arr === TX ? 'text' : null;
  // Audio nam trong hai .audlane con cua cung mot .body. Tinh Y theo chinh
  // lane con; neu lay .body cha thi lane Nhac bi lech ca chieu cao track Voice.
  const dragBody = e.currentTarget.closest('.audlane') || e.currentTarget.closest('.body');
  const r = dragBody.getBoundingClientRect();
  const at0 = clip.at || 0, in0 = clip.in || 0, end = at0 + clip.dur;
  const cap = srcLen || Infinity, x0 = e.clientX, y0 = e.clientY;
  // B-roll / the chu: hang xom la nhung clip CUNG LAN, ma lan lai doi duoc ngay
  // giua luc keo — nen phai tinh lai moi frame, khong chot mot lan luc bam.
  const bounds = () => laneWindow(arr, clip);
  // Hut vao mep clip ben canh trong pham vi 6px de noi lien duoc de dang. Moc
  // hut khac nhau theo kieu keo: keo dau/duoi thi bat mep dang keo, con keo ca
  // clip thi phai bat CA HAI dau (hi - dur = luc duoi clip cham clip sau).
  const snapTo = (t, targets) => {
    const d = 6 / (PXS || 1);
    for (const m of targets) if (isFinite(m) && Math.abs(t - m) < d) return m;
    return t;
  };
  let toSrc = false, lastX = x0, moved = false;
  // Lan dich vao dang duoc nham toi. Ve SAU moi lan draw* (cac ham do ghi de
  // innerHTML nen mot the them truoc do se bi vut ngay frame ke tiep).
  const laneHL = () => {
    if (!lanek || mode !== 'move') return;
    const body = $(lanek === 'text' ? 't-txt' : lanek === 'broll' ? 't-br' : '');
    if (!body) return;
    const h = LANE_H[lanek], ln = laneOf(clip);
    const alone = !arr.some(o => o !== clip && laneOf(o) === ln);
    body.insertAdjacentHTML('beforeend',
      `<div class="lanehl${alone ? ' new' : ''}" style="top:${ln * h}px;height:${h}px"></div>`);
  };
  const move = ev => {
    lastX = ev.clientX;
    if (!moved) {
      if (Math.abs(ev.clientX - x0) < 3 && Math.abs(ev.clientY - y0) < 3) return;
      moved = true;
      if (arr === MU) MUAUTO = false; // chi click chon khong tat nhac tu bam
    }
    // B-roll keo XUONG track Canh chinh = doi vai tro. Trong luc con lo lung o
    // do thi dung han moi thay doi vi tri: keo nguoc len lai la clip tro ve
    // dung cho cu, khong bi xe dich mot cach kho hieu.
    if (ovk === 'broll') {
      const t = trkAt(ev.clientX, ev.clientY);
      // Mot khoang cao bang mot lane ngay duoi B-roll duoc danh cho viec mo
      // lane moi. Neu vua qua mep da doi thanh Canh chinh thi B-roll mot lane
      // khong bao gio tao duoc lane thu hai (track Canh nam ngay ben duoi).
      toSrc = !!(t && t.classList.contains('src')
        && ev.clientY >= r.bottom + LANE_H.broll);
      dropHint(toSrc ? t : null);
      if (toSrc) {
        dragTag('Thả xuống: đổi thành Cảnh chính', 'img');
        return;
      }
    }
    // Doi lan TRUOC khi kep theo thoi gian: lan moi co hang xom khac, kep theo
    // lan cu roi moi nhay lan la clip giat mot cai roi moi vao dung cho.
    // Keo qua khoi lan cuoi mot bac thi mo lan moi — do la cach duy nhat de tao
    // lan, nen phai voi toi duoc. Lan da co clip chan ngay cho nay thi khong
    // nhan, o lai lan cu.
    if (lanek && mode === 'move') {
      const want = Math.max(0, Math.min(laneCount(arr),
        Math.floor((ev.clientY - r.top) / LANE_H[lanek])));
      if (want !== laneOf(clip)
          && laneFree(arr, clip, want, clip.at || 0, clip.dur))
        clip.lane = want;
    }
    const {lo, hi} = bounds();
    const raw = Math.max(0, (ev.clientX - r.left) / PXS);
    const t = snapTo(raw, mode === 'head' ? [lo] : mode === 'tail' ? [hi] : []);
    if (mode === 'head') {
      const at = Math.max(noIn ? lo : Math.max(lo, at0 - in0),
                          Math.min(end - MIN_SEG, t));
      clip.at = Math.round(at * 100) / 100;
      if (!noIn) clip.in = Math.round(Math.max(0, in0 + (at - at0)) * 100) / 100;
      clip.dur = Math.round((end - at) * 100) / 100;
    } else if (mode === 'tail') {
      clip.dur = Math.round(Math.min(cap - (clip.in || 0), hi - at0,
        Math.max(MIN_SEG, t - at0)) * 100) / 100;
    } else {                              // move ca clip, giu nguyen in/dur
      const want = Math.max(0, at0 + (ev.clientX - x0) / PXS);
      clip.at = r2(laneMoveAt(arr, clip, laneOf(clip), want, clip.dur));
    }
    // Dang keo track nao chi ve lai track do. redrawTracks() o day tung pha
    // huy va tao lai ca cac <video> thumbnail Canh chinh moi mousemove -> nhay.
    if (ovk) drawOvTrack(ovk);
    else if (arr === VO) drawVoiceTrack();
    else if (arr === MU) drawMusicTrack();
    else if (clip === HK) drawHookTrack();
    laneHL();
    // Con so dang doi phai doc duoc NGAY o cho dang nhin — con tro — chu khong
    // phai o mot goc man hinh khac. Day cung la cho duy nhat con hien so giay
    // cua clip, vi ban dung khong con o nhap thoi gian nao.
    dragTag(mode === 'tail' ? `Dài ${clip.dur.toFixed(1)}s`
          : mode === 'head' ? `Bắt đầu ${(clip.at || 0).toFixed(1)}s · dài ${
              clip.dur.toFixed(1)}s`
          : (lanek ? `Lớp ${laneOf(clip) + 1} · ` : '')
            + `${(clip.at || 0).toFixed(1)}s`,
          mode === 'move' ? null : 'clock');
    showTotal(); updateBar();
  };
  const up = () => {
    document.removeEventListener('mousemove', move);
    document.removeEventListener('mouseup', up);
    dropHint(null); dragTag(null);
    document.querySelectorAll('.lanehl').forEach(x => x.remove());
    if (!moved) { redrawSelection(); return; }
    if (toSrc) { brollToScene(k, timeAtX($('t-src'), lastX)); return; }
    if (lanek) {
      laneCompact(arr); arr.sort(byLaneAt);
      // Sort doi chi so; selection phai bam theo chinh clip vua thao tac.
      SELKIND = lanek;
      SELI = Math.max(0, arr.indexOf(clip));
    }
    redraw();
  };
  document.addEventListener('mousemove', move);
  document.addEventListener('mouseup', up);
}

// Ve mot track gom nhieu clip.
// laneH != 0 -> track co nhieu lan: clip va hai tay nam cua no deu bi ep vao
// dung dai cua lan minh, khong con keo cao het track. Co vay moi bam trung tay
// nam cua clip lan duoi khi no nam ngay duoi clip lan tren.
function drawClips(body, arr, cls, inner, kind, srcLen, onOpen, laneH) {
  body.innerHTML = arr.map((c, k) => {
    const L = (c.at || 0) * PXS, W = Math.max(24, c.dur * PXS);
    const on = (SELKIND === kind && SELI === k) || inMulti(kind, c);
    // Hai clip chong nhau tren cung mot lan: cai dang chon phai noi len tren,
    // khong thi chon xong lai bi cai kia che mat. Van duoi .grip (z-index 5).
    const inset = laneH ? Math.min(4, laneH * .18) : 0;
    const pos = laneH
      ? `top:${laneOf(c) * laneH + inset}px;height:${Math.max(2, laneH - inset * 2)}px;bottom:auto;`
        + `z-index:${on ? 4 : 1}`
      : '';
    const gpos = laneH
      ? `top:${laneOf(c) * laneH}px;height:${laneH}px;bottom:auto`
      : '';
    const del = `<button class="blkdel" data-del="${k}" title="Bỏ clip">✕</button>`;
    // Tay nam cua clip DANG CHON duoc danh dau rieng (.selg): ca timeline chi
    // sang len dung hai vach cua clip nguoi dung sap keo, thay vi hang chuc
    // vach mo giong het nhau o moi ranh gioi.
    const g = on ? ' selg' : '';
    return `<div class="${cls} ${on ? 'on' : ''}" data-k="${k}"
                style="left:${L}px;width:${W}px;${pos}"
                title="Kéo để đổi chỗ · kéo hai đầu để đổi độ dài · nháy đúp để chia tại con trỏ">${inner(c, k)}${del}
            </div>
            <div class="grip hd${g}" data-h="${k}" style="left:${L}px;${gpos}"
                 title="Kéo để đổi điểm bắt đầu"></div>
            <div class="grip${g}" data-t="${k}" style="left:${L + W}px;${gpos}"
                 title="Kéo để đổi độ dài"></div>`;
  }).join('');
  body.querySelectorAll('[data-k]').forEach(el => {
    const k = +el.dataset.k;
    el.onmousedown = e => {
      if (e.target.closest('.blkdel')) return;
      if (hitSel(e, kind, arr[k])) return;
      const clip = arr[k];
      SELKIND = kind; SELI = k;
      if (OV_KINDS.has(kind)) ovFocus(kind);
      redrawSelection();
      const full = typeof srcLen === 'function' ? srcLen(clip) : srcLen;
      clipDrag(e, clip, 'move', full, arr, k);
    };
    // Double-click chuot trai cat ngay tai diem con tro. Hook cung ve qua
    // drawClips() nhung khong nam trong nam loai clip duoc phep cat cach nay.
    if (kind !== 'hook') el.ondblclick = e => splitAtPointer(e, kind, arr[k], body);
  });
  body.querySelectorAll('[data-h]').forEach(el => {
    el.onmousedown = e => { const k = +el.dataset.h; SELKIND = kind; SELI = k;
                            const full = typeof srcLen === 'function' ? srcLen(arr[k]) : srcLen;
                            clipDrag(e, arr[k], 'head', full, arr, k); };
  });
  body.querySelectorAll('[data-t]').forEach(el => {
    const k = +el.dataset.t;
    el.onmousedown = e => { SELKIND = kind; SELI = k;
                            const full = typeof srcLen === 'function' ? srcLen(arr[k]) : srcLen;
                            clipDrag(e, arr[k], 'tail', full, arr, k); };
    const full = typeof srcLen === 'function' ? srcLen(arr[k]) : srcLen;
    if (full && (arr[k].in || 0) + arr[k].dur >= full - 0.02)
      el.classList.add('endmax');
  });
  body.querySelectorAll('[data-del]').forEach(el => {
    el.onclick = e => {
      e.stopPropagation();
      // Dau X tren mot clip DANG nam trong vung chon nhieu = xoa ca vung chon
      if (MULTI.length > 1 && inMulti(kind, arr[+el.dataset.del]))
        return void delSel();
      arr.splice(+el.dataset.del, 1);
      if (laneKind(arr)) laneCompact(arr);              // don lan rong
      SELKIND = 'scene'; redraw();
    };
  });
}

const hookImgURL = () => curInfo.hook
  ? fileURL(curInfo.hook) + '&t=' + WKEY
  : (HTEXT.trim() && HOOK && HOOK.ready
      ? '/api/hook-preview?text=' + encodeURIComponent(HTEXT.trim())
        + '&template=' + encodeURIComponent(HTPL) : '');

const nguonImgURL = () => curInfo.nguon
  ? fileURL(curInfo.nguon) + '&t=' + WKEY
  : (NGTEXT.trim() && NGUON && NGUON.ready
      ? '/api/nguon-preview?text=' + encodeURIComponent(NGTEXT.trim())
        + '&bo=' + encodeURIComponent(NGBO) : '');

// Layer hook = 2 component tren cung mot track:
//   tang tren  the hook  — keo dai/doi cho duoc, chi hien vai giay dau
//   tang duoi  vach nguon — khong keo duoc, luon phu tu 0 den het video
function drawHookTrack() {
  const b = $('t-hook');
  b.style.width = trackW() + 'px';
  b.innerHTML = '';
  if (!hookReady()) {
    b.insertAdjacentHTML('beforeend',
      '<button class="addbtn" onclick="openHook()">' + ic('plus') + ic('hook') + ' Tạo ảnh hook</button>');
  } else {
    const img = hookImgURL();
    drawClips(b, [HK], 'hkblk',
      () => `${img ? `<img src="${img}">` : ''}
       <span>${esc(HTEXT.trim() || base(curInfo.hook) || 'hook')} · ${
         HK.dur.toFixed(1)}s</span>`,
      'hook', 0, openHook);
    const hd = b.querySelector('.blkdel');
    if (hd) {
      hd.title = 'Bỏ ảnh hook';
      hd.onclick = e => { e.stopPropagation(); dropHook(); };
    }
  }
  drawNguonBlock(b);
}

async function dropHook() {
  // Xoa ca file PNG lan chu hook dang giu tren UI, neu khong hook ao se lap
  // tuc xuat hien lai.
  try {
    await api('/api/hook-clear', {method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({folder: cur})});
    HTEXT = ''; curInfo.hook = null; SELKIND = 'scene';
    redraw();
    // Ghi hook:null ngay, khong doi debounce 700ms: F5 lien sau khi bam X
    // cung khong duoc hoi sinh chu hook tu content_data.txt.
    clearTimeout(saveTimer); savePend = false;
    if (canSave()) await api('/api/plan-save', {method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(planDoc())});
  } catch (e) { alert('Không bỏ được ảnh hook: ' + e.message); }
}

function drawNguonBlock(b) {
  const W = Math.max(24, planTotal() * PXS);
  const on = SELKIND === 'nguon' ? ' on' : '';
  const nm = NGTEXT.trim();
  const img = nguonImgURL();
  const lbl = NGTEXT.trim() ? `Theo: ${esc(NGTEXT.trim())}` : 'ảnh nguồn';
  b.insertAdjacentHTML('beforeend', nm
    ? `<div class="ngblk${on}" id="ngblk" style="left:0;width:${W}px">
         ${img ? `<img src="${img}">` : ''}
         <span>${lbl} · cả video</span>
         <button class="blkdel" id="ngdel" title="Bỏ vạch nguồn">✕</button></div>`
    : `<button class="addbtn ng" id="ngadd">${ic('plus')}${ic('link')} Thông tin nguồn</button>`);
  const pick = () => {
    SELKIND = 'nguon'; redraw();
    const el = $('ngtx');                 // chinh thang tren hang duoi, khong popup
    if (el) { el.focus(); el.select(); }
  };
  if ($('ngadd')) $('ngadd').onclick = pick;
  if ($('ngblk')) $('ngblk').onclick = pick;
  if ($('ngdel')) $('ngdel').onclick = e => {
    e.stopPropagation(); SELKIND = 'scene'; applyNguon('', NGBO);
  };
  $('nhook').textContent = (hookReady() ? HK.dur.toFixed(1) + 's' : '')
    + (nm ? ' + nguồn' : '');
}

// Hai track duoi day ve bang CUNG mot ham: chung co che clip nen chung ca cach
// hien. Chi khac phan ruot cua block (anh nho vs doan chu) va mau CSS.
function drawOvTrack(kind) {
  const b = $(kind === 'text' ? 't-txt' : 't-br');
  const arr = ovArr(kind), isTx = kind === 'text';
  const n = arr.length ? laneCount(arr) : 1;
  const compact = b.closest('.trk').classList.contains('compact');
  const h = compact ? 18 / n : LANE_H[kind];
  b.style.width = trackW() + 'px';
  b.style.height = (compact ? 18 : n * h) + 'px';
  b.innerHTML = '';
  if (!arr.length) {
    b.innerHTML = `<button class="addbtn" onclick="${
      isTx ? 'addText()' : 'addBroll()'}">${ic('plus')}${ic(isTx ? 'txt' : 'layers')} ${
      isTx ? 'Thêm thẻ chữ' : 'Thêm ảnh B-roll'}</button>`;
  } else {
    drawClips(b, arr, isTx ? 'txblk' : 'brblk', (c, k) => isTx
      ? `<span>${esc((c.text || '').split('\n')[0] || 'chữ')} · ${
          c.dur.toFixed(1)}s</span>`
      : `${BVIDS[c.src]
          ? `<video src="${fileURL(cur + '/' + c.src)}#t=${(c.in || 0).toFixed(2)}"
                    preload="metadata" muted></video>`
          : `<img src="${fileURL(cur + '/' + c.src)}">`}
         <span>${esc(base(c.src))} · ${c.dur.toFixed(1)}s</span>`,
      kind, 0, null, h);
    // vet sang o hai dau clip cho biet clip do co hieu ung vao / ra
    b.querySelectorAll('[data-k]').forEach(el => {
      const c = arr[+el.dataset.k];
      // Clip dung preset khong doc `anim_in` cua chinh no — hieu ung vao nam o
      // lop DAU TIEN cua preset. Lay nham la vet sang dau clip khong bao gio
      // hien trong khi clip ro rang co hieu ung vao.
      const sts = isTx && fxStages(c);
      const ain = sts ? sts[0].ain : c.anim_in;
      el.classList.toggle('ain', animOf(ain).fade || animOf(ain).v[0]
                                 || animOf(ain).v[1] ? true : false);
      el.classList.toggle('aout', animOf(c.anim_out).fade || animOf(c.anim_out).v[0]
                                  || animOf(c.anim_out).v[1] ? true : false);
    });
    // Vach ngan giua cac lan — them SAU drawClips vi ham do ghi de innerHTML
    for (let i = 1; i < n; i++)
      b.insertAdjacentHTML('beforeend',
        `<div class="lanesep" style="top:${i * h}px"></div>`);
  }
  $(isTx ? 'ntxt' : 'nbr').textContent = !arr.length ? ''
    : arr.length + ' clip' + (n > 1 ? ' · ' + n + ' lớp' : '');
  // Ghost goi y ve o DAY chu khong o cho goi. Ham nay ghi de innerHTML, ma no
  // duoc goi tu BON cho khac nhau (redrawTracks, toggleLayer, ovFocus,
  // drawAll) — va da sup dung nhu vay: mo rong layer Chu la ghost bien mat.
  // De trong ruot ham thi moi duong goi deu duoc, khong sot cho nao.
  if (isTx) drawHintGhosts();
}

// ======================================================== layer Remotion
// Mot container tuy chon trong timeline V1, ve bang Remotion roi ghep vao nhu
// mot lop phu co alpha. Clip cua no dung DUNG bo truong cua b-roll va the chu —
// at/dur (giay), lane, x/y/scale/round (% khung), anim_in/adur — nen no dung
// chung gan het duong code cua hai layer kia: drawClips, clipDrag, lan, khung
// chon tren khung xem thu, keo/phong, can le. Khac duy nhat la THU VIEN HIEU
// UNG: 14 preset cua Remotion, khong phai 18 hieu ung cua V1.
//
// Node chi duoc danh thuc trong initRemotion(); mo app hay mo project thuong
// khong goi route do.
const REM_TYPE_LABEL = {image: 'Ảnh', video: 'Video', text: 'Chữ',
                        element: 'Element'};
// Danh sach preset KHONG chep tay o day: /api/init day thang REMOTION_MOTIONS
// cua server sang (server lai la ban sao cua union MotionName ben types.ts).
// Gia tri duoi chi la luoi chan cho lan ve dau tien, truoc khi /api/init ve.
let REM_MOTIONS = ['none', 'fade'];
let REM_MOTION_LBL = {none: 'Không', fade: 'Mờ dần vào'};
let REM_ELEMENTS = [];                 // thu vien element, nap tu /api/init

const remEl = slug => REM_ELEMENTS.find(x => x.slug === slug) || null;

async function initRemotion(after=null) {
  if (REM_BUSY) return;
  if (REM) { if (after) after(); return; }
  REM_BUSY = true;
  drawRemotionTrack();
  try {
    const d = await api('/api/remotion-init', {method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({folder: cur, total: Math.max(planTotal(), 5)})});
    REM = d.remotion;
    redraw();
    toast('Remotion đã sẵn sàng — chỉ project này mới bật engine');
    if (after) after();
  } catch (e) {
    toast(e.message);
  } finally {
    REM_BUSY = false;
    drawRemotionTrack();
  }
}

// Bam nhan track = THEM clip, dung nep cua moi layer khac (Chu -> them the chu,
// B-roll -> chon anh). Lan dau bam thi phai danh thuc engine truoc.
function remotionLayerClick() {
  if (layLock('remotion')) { toast('Layer Remotion đang khoá'); return; }
  if (!REM) { initRemotion(() => openElementLib()); return; }
  openElementLib();
}

// Mot clip moi luon dat NGAY TAI thanh trang va tim lan con trong — y het
// freeSlot() cua b-roll / the chu.
function remotionClip(type, extra={}) {
  const dur = extra.dur || 3;
  const slot = freeSlotAt(remotionArr(), dur, PVT);
  return Object.assign({
    id: `${type}-${remotionArr().length + 1}`,
    type, at: slot.at, dur, lane: slot.lane,
    x: 50, y: 50, scale: 60, round: 0,
    anim_in: 'fade', adur: 0.5,
  }, type === 'text' ? {text: 'REMOTION', color: '#ffffff', fontSize: 90,
                        fontWeight: 700, textAlign: 'center'}
   : type === 'element' ? {}
   : {src: '', fit: 'contain'}, extra);
}

function addRemotionClip(c) {
  if (layLock('remotion')) { toast('Layer Remotion đang khoá'); return; }
  if (!REM) { initRemotion(() => addRemotionClip(c)); return; }
  REM.layers.push(c);
  ovSort('remotion');
  MULTI = []; SELKIND = 'remotion'; SELI = remotionArr().indexOf(c);
  setTime(c.at + c.dur / 2);
  redraw();
}

function drawRemotionTrack() {
  const b = $('t-remotion'); if (!b) return;
  const arr = remotionArr();
  const n = arr.length ? laneCount(arr) : 1;
  const compact = b.closest('.trk').classList.contains('compact');
  const h = compact ? 18 / n : LANE_H.remotion;
  b.style.width = trackW() + 'px';
  b.style.height = (compact ? 18 : n * h) + 'px';
  b.innerHTML = '';
  if (!REM || !arr.length) {
    b.innerHTML = `<button class="addbtn" ${REM_BUSY ? 'disabled' : ''} id="remInit">${
      ic('plus')}${ic('layers')} ${REM_BUSY ? 'Đang gọi Remotion…'
        : REM ? 'Thêm clip Remotion' : 'Khởi tạo Remotion'}</button>`;
    $('nrem').textContent = REM_BUSY ? 'đang mở' : REM ? '' : 'chưa khởi tạo';
    if ($('remInit')) $('remInit').onclick = () => remotionLayerClick();
    return;
  }
  drawClips(b, arr, 'remblk', c => {
    const el = c.type === 'element' ? remEl(c.el) : null;
    const thumb = c.type === 'element' && el && el.poster
      ? `<img src="${esc(el.poster)}" draggable="false">`
      : c.type === 'image' || c.type === 'video'
        ? (c.src ? `<img src="${fileURL(cur + '/' + c.src)}" draggable="false">` : '')
        : '';
    const name = c.type === 'element' ? (el ? el.title : c.el)
      : c.type === 'text' ? (String(c.text || '').split('\n')[0] || 'chữ')
      : (c.src ? base(c.src) : 'chưa chọn source');
    return `${thumb}<span>${esc(name)} · ${c.dur.toFixed(1)}s</span>`;
  }, 'remotion', 0, null, h);
  // Vet sang dau clip cho biet clip co hieu ung vao — cung dau hieu voi b-roll.
  b.querySelectorAll('[data-k]').forEach(el => {
    const c = arr[+el.dataset.k];
    el.classList.toggle('ain', (c.anim_in || 'none') !== 'none');
    el.classList.add(`rt-${c.type}`);
  });
  for (let i = 1; i < n; i++)
    b.insertAdjacentHTML('beforeend', `<div class="lanesep" style="top:${i * h}px"></div>`);
  $('nrem').textContent = arr.length + ' clip' + (n > 1 ? ' · ' + n + ' lớp' : '');
}

function drawBgTrack() {
  const b = $('t-bg');
  b.style.width = trackW() + 'px';
  if (!curInfo.bgimg) {
    $('nbg').textContent = 'blur';
    b.innerHTML = '<button class="addbtn" onclick="pickBg()">' + ic('plus') + ic('bg')
      + ' Ảnh nền (mặc định: viền blur)</button>';
    return;
  }
  $('nbg').textContent = 'ảnh';
  b.innerHTML = `<div class="bgblk${SELKIND === 'bg' ? ' on' : ''}"
      style="left:0;width:${Math.max(24, planTotal()*PXS)}px">
      <img src="${fileURL(curInfo.bgimg)}">
      <span>${esc(base(curInfo.bgimg))} · cả video</span>
      <button class="blkdel" id="bgdel" title="Về viền blur">✕</button></div>`;
  b.querySelector('.bgblk').onclick = pickBg;
  $('bgdel').onclick = e => { e.stopPropagation(); dropBg(); };
}

// Bam vao layer nen = CHON no, giong het cac layer khac. Doi/xoa nam o hang
// property ben duoi, khong lam gi pha huy ngay tren cu click.
function pickBg() {
  if (!curInfo.bgimg) { swapBg(); return; }
  SELKIND = 'bg';
  redraw();
  const b = $('insp'); if (b) b.scrollIntoView({block: 'nearest', behavior: 'smooth'});
}

function swapBg() {
  openBrowser({
    title: 'Chọn ảnh nền', kinds: 'img', multi: false, start: lastBrowse || cur,
    onPick: async ps => {
      closeModal();
      try {
        await api('/api/bg-set', {method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({folder: cur, path: ps[0]})});
        SELKIND = 'bg';
        await select(cur);
      } catch (e) { alert('Lỗi: ' + e.message); }
    }
  });
}

async function dropBg() {
  // Khong hoi lai: chi la quay ve vien blur mac dinh, va file cu van nam
  // trong _bg_backup/ nen lay lai duoc.
  try {
    await api('/api/bg-clear', {method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({folder: cur})});
    SELKIND = 'scene';
    await select(cur);
  } catch (e) { alert('Lỗi: ' + e.message); }
}

// Vach giua hai canh keo do dai cua canh BEN TRAI no. Canh video da dai het
// file thi lam mo vach di — keo nua cung khong nhuc nhich, giong het dau hieu
// 'endmax' cua clip giong / nhac. Vach cham vao canh dang chon duoc danh dau
// .selg: canh nao dang sua thi chi hai vach cua chinh no sang len.
//
// Tach khoi drawSrcTrack() vi o "can them source" ve bang mot nhanh rieng ma
// van phai co dung cai vach nay — chep thanh hai ban thi sua mot ben la quen
// ben kia.
function srcGrip(i, left) {
  const s = PLAN[i], p = PLAN[i - 1];
  const het = VIDS[p.src] && p.dur >= maxDur(p) - 0.005;
  const sg = SELKIND === 'scene' && (i === SEL || i - 1 === SEL) ? ' selg' : '';
  let h = `<div class="grip ${het ? 'endmax' : ''}${sg}" data-g="${i}"
             style="left:${left}px"
             title="Kéo: cảnh ${i} dài ra bao nhiêu thì cảnh ${i + 1} ngắn đi bấy nhiêu&#10;Bấm: chọn vạch này để đặt chuyển cảnh"></div>`;
  // Chuyen canh cua ranh gioi nay. Vet mo ben phai vach la doan hai canh that
  // su chong len nhau khi render — nguoi dung phai nhin ra no dai bao nhieu,
  // khong thi con so "0,50 s" trong bang chi la mot con so.
  if (s.tr) {
    h += `<div class="txspan" style="left:${left}px;width:${
      Math.max(2, s.tr.dur * PXS)}px"></div>`;
    h += `<div class="txb${TRSEL === i ? ' on' : ''}" data-tx="${i}"
      style="left:${left}px"
      title="${esc(trLbl(s.tr.fx))} · ${s.tr.dur.toFixed(2)}s — bấm để sửa"
      ><b>${esc(trLbl(s.tr.fx))}</b><i>${s.tr.dur.toFixed(2)}s</i></div>`;
  }
  return h;
}

function drawSrcTrack() {
  const b = $('t-src');
  // trFix() nam O DAY chu khong o redrawKeepInsp(): track nay con duoc ve lai
  // thang tu cac vong keo (redrawTracks) va tu drawAll() luc mo folder — de o
  // mot cho tren thi keo vach lam canh ngan lai ma chuyen canh khong bi kep
  // theo, va plan cu nap len van giu mot kieu ffmpeg khong co that.
  trFix();
  b.style.width = trackW() + 'px';
  if (!PLAN) $('nsrc').textContent = (curInfo.n_img + curInfo.n_vid) + ' file';
  if (!PLAN || !PLAN.length) {
    b.innerHTML = '<button class="addbtn" onclick="pickSrc()">' + ic('plus') + ic('img') + ' Thêm cảnh</button>';
    return;
  }
  if (!PLAN) {                       // chua co giong -> chua chia duoc thoi luong
    b.innerHTML = curInfo.sources.map((s, i) => {
      const n = base(s), w = 100 / curInfo.sources.length;
      return `<div class="blk" style="left:${i * w}%;width:${w}%;
        background-image:url('${srcURL(n)}')"><b>${i + 1}</b><i>${esc(n)}</i></div>`;
    }).join('') + '<button class="addbtn" style="left:auto;right:9px" '
      + 'onclick="pickSrc()">+ Thêm</button>';
    return;
  }
  let acc = 0, html = '';
  PLAN.forEach((s, i) => {
    const left = acc * PXS, w = s.dur * PXS, vd = VIDS[s.src];
    const onSel = (SELKIND === 'scene' && i === SEL) || inMulti('scene', s);
    if (s.need) {
      // Bam vao la mo popup di tim anh — day la duong vao duy nhat, nen chinh
      // o phai noi ra dieu do chu khong chi doi mau.
      html += `<div class="blk need ${onSel ? 'on' : ''}" data-i="${i}"
        style="left:${left}px;width:${w}px"
        title="Cảnh ${i + 1} chưa có ảnh/video — bấm để tìm thêm source">
        <b>${i + 1}</b><span class="needlbl">${ic('warn')} cần thêm source</span>
        <i>${s.dur.toFixed(1)}s</i>
        <button class="blkdel" data-del="${i}" title="Bỏ ô này">✕</button></div>`;
      if (i) html += srcGrip(i, left);
      acc += s.dur;
      return;
    }
    html += `<div class="blk ${onSel ? 'on' : ''}" data-i="${i}"
      style="left:${left}px;width:${w}px${vd ? '' : `;background-image:url('${srcURL(s.src)}')`}"
      title="${esc(base(s.src))} — kéo để đổi chỗ, kéo vạch hai bên để đổi độ dài, nháy đúp để chia tại con trỏ">
      ${vd ? `<video src="${srcURL(s.src)}#t=${(s.in || 0).toFixed(2)}"
                     preload="metadata" muted></video>` : ''}
      <b>${i + 1}</b><i>${s.dur.toFixed(1)}s${vd ? ' · ' + (s.in || 0).toFixed(1) : ''}</i>
      <button class="blkdel" data-del="${i}" title="Bỏ cảnh này">✕</button></div>`;
    if (i) html += srcGrip(i, left);
    acc += s.dur;
  });
  // Layer khac dai hon nguon -> canh cuoi se duoc noi dai khi render.
  // Ve ra cho thay, khong de UI mot dang render mot neo.
  const gap = planTotal() - acc;
  if (gap > 0.05) {
    html += `<div class="fill" style="left:${acc * PXS}px;width:${gap * PXS}px"
               title="Cảnh cuối tự nối dài cho đủ độ dài video">
               <i>+${gap.toFixed(1)}s</i></div>`;
  }
  const last = PLAN[PLAN.length - 1];
  const lastHet = last && VIDS[last.src] && last.dur >= maxDur(last) - 0.005;
  const lastSg = SELKIND === 'scene' && SEL === PLAN.length - 1 ? ' selg' : '';
  html += `<div class="grip ${lastHet ? 'endmax' : ''}${lastSg}" data-g="end"
             style="left:${acc * PXS}px"
             title="Kéo để kéo dài cảnh cuối (tổng video dài ra)"></div>`;
  // Khong con nut nao o duoi track: them nguon bam vao NHAN "Nguon" ben trai,
  // giong het cach them clip cua Chu / B-roll / Giong / Nhac.
  b.innerHTML = html;
  b.style.width = Math.max(trackW(), (acc + Math.max(0, gap)) * PXS) + 'px';
  b.querySelectorAll('[data-i]').forEach(el => {
    const i = +el.dataset.i;
    el.onmousedown = e => sceneDrag(e, i);
    // O do khong co anh de nhin, nen bam vao no phai LAM mot viec: mo popup
    // di tim source. Do lai quang duong chuot truoc — keo o do sang cho khac
    // van la mot thao tac hop le, khong duoc bien thanh mo popup.
    if (!PLAN[i] || !PLAN[i].need) {
      el.ondblclick = e => splitAtPointer(e, 'scene', PLAN[i], b);
      return;
    }
    let x0 = 0, y0 = 0;
    el.addEventListener('mousedown', e => { x0 = e.clientX; y0 = e.clientY; });
    el.onclick = e => {
      if (e.target.closest('[data-del]')) return;
      if (Math.abs(e.clientX - x0) > 4 || Math.abs(e.clientY - y0) > 4) return;
      findSource(+el.dataset.i);
    };
  });
  b.querySelectorAll('[data-del]').forEach(el => {
    el.onclick = e => { e.stopPropagation(); dropScene(+el.dataset.del); };
  });
  b.querySelectorAll('[data-g]').forEach(el => { el.onmousedown = startDrag; });
  b.querySelectorAll('[data-tx]').forEach(el => {
    el.onmousedown = e => e.stopPropagation();   // khong keo vach o duoi
    el.onclick = e => {
      e.stopPropagation();
      // Tab dang an ma project van co chuyen canh (dat tu truoc, hoac plan
      // chep tay): the van hien va van render dung — nhung khong con cho nao
      // de sua. Noi ro ra, dung de mot cu bam im lang.
      if (!TRTAB) { toast('Tab Chuyển cảnh đang tạm ẩn — clip vẫn render đúng'); return; }
      trPick(+el.dataset.tx);
    };
  });
}

// ==================================================== kho SOURCE (cot trai)
// Track Canh chinh chi ke duoc "canh nao dang tren timeline". Cau hoi con lai
// — "project nay dang co nhung file gi" — truoc day khong cho nao tra loi:
// mot tam vua tai ve de danh, mot tam da bo khoi timeline nhung con nam trong
// folder, deu vo hinh. Bang nay la danh sach that cua folder (curInfo.sources,
// tuc dung thu collect() xep vao nhom source), kem so canh dang dung tung file.
//
// `null` chu KHONG phai '': mot folder khong co source nao cho ra chu ky ''.
// De sentinel la '' thi hai thu do bang nhau va drawSourceBox() bo qua lan ve
// — bang giu nguyen luoi thumbnail cua project TRUOC do. Da sup dung nhu vay:
// mo mot project co 6 anh -> bam Home (clearWorkspace dat SRCSIG='') -> bam
// "Tao project" -> project moi rong tinh nhung cot Source van hien "6 FILE" va
// 6 tam anh cu, ma `srcURL()` thi ghep voi `cur` moi. Bam vao mot o do la
// appendSrc() day mot canh tro toi file khong co tren dia.
let SRCSIG = null;

const srcUsed = name => (PLAN || []).reduce((n, s) => n + (s.src === name), 0);

// Huy hieu goc trai cua o vuong. Bo ten file di thi day la thu duy nhat con
// noi duoc "tam nay la anh hay clip" — ma o luoi thumbnail thi khong phan biet
// duoc bang mat: khung dau cua mot video trong y het mot tam anh.
// Hom nay collect() chi xep anh/video vao nhom source (voice*/music* di loi
// khac, file tieng khong tien to thi bi bo qua han), nen hai nhanh tieng ben
// duoi chua bao gio chay — de day de bang khong noi doi neu collect() nhan
// them loai file, thay vi dan nham nhan "anh" len mot file mp3.
function srcIcon(name) {
  if (VIDS[name]) return 'vid';
  const k = extKind(name);
  if (k === 'aud') return /^voice/i.test(name) ? 'mic' : 'music';
  return k === 'vid' ? 'vid' : 'img';
}

const SRC_KIND_LBL = {img: 'ảnh', vid: 'video', mic: 'giọng đọc', music: 'nhạc'};

function drawSourceBox(force) {
  const box = $('srclist');
  if (!box || !curInfo) return;
  const names = (curInfo.sources || []).map(base);
  const used = names.map(srcUsed);
  // Ve lai ca danh sach la tai lai tung tam thumbnail. redrawTracks() chay
  // theo TUNG FRAME CHUOT trong luc keo clip, ve lai o do thi anh nhap nhay
  // suot ca cu keo. Chu ky nay chi doi khi danh sach file hoac so lan dung
  // that su doi — keo mot clip khong lam no doi.
  //
  // `cur` phai nam trong chu ky: `srcURL()` ghep ten file voi folder dang mo,
  // nen hai project khac nhau ma trung danh sach ten (rat de xay ra: cung mot
  // bai bao nhap hai lan) van phai ve lai, khong thi tung tam <img> tro sang
  // folder cu.
  const sig = cur + '\n' + names.map((n, i) => n + ':' + used[i]).join('|');
  if (!force && sig === SRCSIG) return;
  SRCSIG = sig;
  $('srccount').textContent = names.length ? names.length + ' FILE' : '';
  // Nhan doc cho luc thu gon: mot dai 42px trong tron khong noi duoc no la
  // cai gi, ma mo ra lai mat cho cua preview chi de doc mot chu.
  const pan = document.querySelector('.srcpanel');
  if (pan) pan.dataset.lab = names.length ? 'SOURCE · ' + names.length + ' FILE'
                                          : 'SOURCE';
  if (!names.length) {
    box.innerHTML = `<div class="srcempty">Chưa có file nguồn nào.<br>
      Kéo thả, dán, hoặc bấm “Thêm file”.</div>`;
    return;
  }
  box.innerHTML = names.map((n, i) => {
    const vid = !!VIDS[n], u = used[i], k = srcIcon(n);
    // Ten file khong con hien ra nhung van phai doc duoc: `title` la cho duy
    // nhat con lai de biet o vuong nay la file nao.
    const tip = `${n} · ${SRC_KIND_LBL[k]} · ${u ? u + ' cảnh' : 'chưa dùng'}`
              + ' — bấm để nối thành cảnh cuối timeline,'
              + ' kéo thả lên một clip để thay nguồn của clip đó';
    // draggable="false" cho chinh tam thumbnail: anh/video la thu keo duoc san
    // cua trinh duyet, de nguyen thi cu keo bat lay tam anh (keo ra mot URL
    // anh) thay vi bat lay o vuong, va dataTransfer khong mang ten file.
    return `<div class="srcrow${u ? '' : ' unused'}" data-n="${esc(n)}"
        draggable="true" title="${esc(tip)}">
      ${vid ? `<video class="srcthumb" src="${srcURL(n)}#t=0.1" muted playsinline
                      preload="metadata" draggable="false"></video>`
            : `<img class="srcthumb" src="${srcURL(n)}" alt="" loading="lazy"
                    draggable="false">`}
      <span class="srckind">${ic(k, 'sm')}</span>
      ${u ? `<span class="srcuse">${u}</span>` : ''}
      <button class="srcdel" title="Bỏ file này khỏi project"
              aria-label="Bỏ ${esc(n)} khỏi project">${ic('trash', 'sm')}</button>
    </div>`;
  }).join('');
}

async function delSource(name) {
  const u = srcUsed(name);
  // Bo mot file dang duoc dung la xoa canh khoi track Canh chinh — dung viec
  // ma o khoa cua layer do sinh ra de chan. File chua dung thi khong dung toi
  // timeline nen bo luc nao cung duoc.
  if (u && layLock('src')) {
    toast('Layer Cảnh chính đang khoá — mở khoá rồi bỏ file');
    return;
  }
  if (!confirm(`Bỏ “${name}” khỏi project?\n`
    + (u ? `\n${u} cảnh đang dùng file này sẽ bị xoá khỏi timeline.\n` : '')
    + '\nFile chuyển vào _src_backup/ nên lấy lại được.')) return;
  try {
    const r = await api('/api/src-delete', {method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({folder: cur, names: [name]})});
    if (!(r.deleted || []).length) { toast('Không bỏ được file này'); return; }
  } catch (e) { toast('Lỗi: ' + e.message); return; }
  // File khong con tren dia thi canh tro toi no cung khong con gi de phat —
  // de lai la render chet dung o canh do. Bo luon khoi timeline.
  if (PLAN) {
    PLAN = PLAN.filter(s => s.src !== name);
    SEL = Math.max(0, Math.min(SEL, PLAN.length - 1));
    MULTI = [];                      // giu tham chieu toi clip vua bo thi hong
  }
  curInfo = await api('/api/folder?path=' + encodeURIComponent(cur));
  drawAll();                       // drawSourceBox() ve lai trong day
  savePlanSoon();
  toast('Đã bỏ ' + name);
}

// Thu gon kho source thanh mot dai 42px. Doi be ngang cot la doi ca khung
// preview lan be ngang track, nen phai do lai het — dung dung mot duong voi
// su kien resize cua cua so.
function srcFold(on) {
  document.body.classList.toggle('srcfold', !!on);
  try { localStorage.setItem('srcfold', on ? '1' : ''); } catch (e) {}
  const t = $('srctog');
  if (t) t.innerHTML = ic(on ? 'chevR' : 'chevL');
  relayout();
}

// ------------------------------------------- kho source o man hinh dien thoai
// O dien thoai khong con cho cho mot cot ben canh preview, nen bang nay bi an
// khoi bo cuc va chi mo ra trong mot popup. Node duoc DI CHUYEN vao popup roi
// tra ve cho cu luc dong — clone thi moi handler gan trong initSourceBox()
// (bam dong, keo tha, nut Them file) deu roi mat.
function srcRestore() {
  const col = $('sourcecol');
  document.body.classList.remove('srcmodal');
  if (!col || col.closest('.editor-top')) return;
  const top = document.querySelector('.editor-top');
  if (top) top.insertBefore(col, top.firstChild);
}

function openSourceBox() {
  if (!cur) { toast('Chọn một project trước đã'); return; }
  openModal('Kho Source', '<div id="srcslot"></div>',
            '<span class="sp"></span><button onclick="closeModal()">Đóng</button>');
  const col = $('sourcecol');
  if (col) $('srcslot').appendChild(col);
  document.body.classList.add('srcmodal');
  // Danh sach duoc chot bang chu ky (SRCSIG) nen mo lai popup khong ve lai gi;
  // ep mot lan de bang luon dung voi folder dang mo.
  drawSourceBox(true);
}

function initSourceBox() {
  const fold = (() => { try { return localStorage.getItem('srcfold') === '1'; }
                        catch (e) { return false; } })();
  document.body.classList.toggle('srcfold', fold);
  $('srctog').innerHTML = ic(fold ? 'chevR' : 'chevL');
  $('srctog').onclick = () => srcFold(!document.body.classList.contains('srcfold'));

  $('srclist').addEventListener('click', async e => {
    const row = e.target.closest('.srcrow');
    if (!row || !cur) return;
    const n = row.dataset.n;
    if (e.target.closest('.srcdel')) { await delSource(n); return; }
    if (layLock('src')) { toast('Layer Cảnh chính đang khoá'); return; }
    // Bam vao dong = noi file do thanh mot canh moi. File van o nguyen trong
    // folder, nen dung mot file lam hai canh la chuyen binh thuong.
    await appendSrc([n]);
    toast('Đã nối “' + n + '” vào cuối timeline');
  });

  // Keo mot o ra timeline. Uy quyen tu #srclist chu khong gan thang vao tung
  // o: drawSourceBox() ghi de innerHTML nen handler gan truc tiep se roi mat
  // ngay lan ve lai dau tien.
  $('srclist').addEventListener('dragstart', e => {
    const row = e.target.closest('.srcrow');
    if (!row || !cur) { e.preventDefault(); return; }
    SRCDRAG = row.dataset.n;
    try {
      e.dataTransfer.effectAllowed = 'copy';
      e.dataTransfer.setData('text/x-source', SRCDRAG);
    } catch (_) {}
  });
  $('srclist').addEventListener('dragend', () => srcDragEnd());

  // Moi duong nap file cua bang nay deu di vao Canh chinh, ke ca khi con tro
  // dang o tren mot track khac — nen truyen thang track src cho takeDropped()
  // thay vi de no doan theo vi tri chuot.
  const srcTrk = () => document.querySelector('.trk.src');
  const locked = () => {
    if (!layLock('src')) return false;
    toast('Layer Cảnh chính đang khoá — mở khoá rồi thêm file');
    return true;
  };

  // Duyet nhieu file tu MAY hoac DIEN THOAI. Dung <input type=file> chu khong
  // phai openBrowser: trinh duyet tren dien thoai khong co duong dan file de
  // /api/add doc, ma byte thi day len duoc — cung duong voi keo tha tu Finder.
  $('srcpick').onchange = async e => {
    const files = [...(e.target.files || [])];
    e.target.value = '';                    // chon lai dung file do van ban
    if (files.length && !locked()) await takeDropped(files, srcTrk());
  };
  $('srcbrowse').onclick = () => { if (cur) $('srcpick').click(); };
  $('srclink').innerHTML = ic('link');
  $('srclink').onclick = () => { if (cur) pickSrc(); };

  // Keo tha thang vao bang. #p-deck da co mot bo xu ly chung, nhung no bao
  // truoc cho tha bang cach lam sang TRACK duoi con tro — tha o day thi khong
  // track nao sang len ca, khong biet file se roi vao dau. Vi vay cot nay tu
  // bat lay su kien (stopPropagation) va tu sang len.
  const col = $('sourcecol');
  col.addEventListener('dragover', e => {
    // SRCDRAG: file dang keo DA nam trong kho nay roi — tha nguoc ve day khong
    // co viec gi de lam, ma de nguyen thi ca cot sang len va nhan lai hua
    // "anh / video vao Canh chinh".
    if (!cur || TRDRAG || SRCDRAG) return;
    e.preventDefault(); e.stopPropagation();
    e.dataTransfer.dropEffect = 'copy';
    dropHint(null);
    col.classList.add('dropok');
    dragTag(layLock('src') ? 'Layer Cảnh chính đang khoá'
                           : 'Kho source — ảnh / video vào Cảnh chính',
            layLock('src') ? 'lock' : 'img');
    const dt = $('dragtag');
    dt.style.left = (e.clientX + 14) + 'px';
    dt.style.top = (e.clientY + 16) + 'px';
  });
  col.addEventListener('dragleave', e => {
    if (!col.contains(e.relatedTarget)) { col.classList.remove('dropok'); dragTag(null); }
  });
  col.addEventListener('drop', async e => {
    e.preventDefault(); e.stopPropagation();
    col.classList.remove('dropok'); dragTag(null);
    if (!cur) { toast('Chọn một project trước đã'); return; }
    const files = [...(e.dataTransfer.files || [])];
    if (files.length && !locked()) await takeDropped(files, srcTrk());
  });
}

// ============================ keo mot o kho source THA LEN mot clip = doi nguon
// Bam mot o = noi them mot canh moi vao cuoi timeline. Nhung viec hay lam hon
// la "canh nay dung nham anh, thay bang tam kia" — truoc day chi lam duoc bang
// hai buoc pha huy: xoa canh cu (mat luon do dai da chinh, mat chuyen dong,
// mat chuyen canh) roi noi canh moi vao cuoi roi keo nguoc ve cho.
//
// Tha len clip thi CHI `src` doi. Do dai, cho dat tren timeline, lan, chuyen
// dong, hieu ung, chuyen canh — giu nguyen het.
let SRCDRAG = null;

function srcDragEnd() {
  SRCDRAG = null;
  document.querySelectorAll('.swaphot').forEach(x => x.classList.remove('swaphot'));
  dropHint(null); dragTag(null);
}

function swapHot(el) {
  document.querySelectorAll('.swaphot').forEach(x => {
    if (x !== el) x.classList.remove('swaphot');
  });
  if (el) el.classList.add('swaphot');
}

// Clip nao dang nam duoi con tro. Tinh bang TOA DO chu khong doc e.target:
// tay nam cat (.grip, z-index 5) nam de len hai dau moi clip, nen ro chuot vao
// day clip la closest('.blk') tra ve null trong khi mat van thay ro minh dang
// o tren mot clip.
function srcDropAt(x, y) {
  const t = trkAt(x, y);
  if (!t) return null;
  const lock = t.classList.contains('laylock');
  if (t.classList.contains('src')) {
    const b = $('t-src');
    if (!b) return null;
    const hit = (PLAN && PLAN.length) ? sceneUnder(timeAtX(b, x)) : null;
    return {kind: 'scene', lock, i: hit ? hit.i : -1,
            el: hit ? b.querySelector(`.blk[data-i="${hit.i}"]`) : null};
  }
  if (t.classList.contains('br')) {
    const b = $('t-br');
    if (!b) return null;
    const at = timeAtX(b, x), r = b.getBoundingClientRect();
    const n = laneCount(BR);
    const h = t.classList.contains('compact') ? 18 / n : LANE_H.broll;
    const ln = Math.max(0, Math.floor((y - r.top) / h));
    const i = BR.findIndex(c => laneOf(c) === ln
      && at >= (c.at || 0) && at < (c.at || 0) + c.dur);
    return {kind: 'broll', lock, i, at,
            el: i >= 0 ? b.querySelector(`.brblk[data-k="${i}"]`) : null};
  }
  return null;
}

function srcDragOver(e) {
  e.preventDefault();
  try { e.dataTransfer.dropEffect = 'copy'; } catch (_) {}
  const d = srcDropAt(e.clientX, e.clientY);
  const vd = VIDS[SRCDRAG];
  dropHint(d && !d.lock ? trkAt(e.clientX, e.clientY) : null);
  swapHot(d && !d.lock ? d.el : null);
  if (!d) dragTag('Thả lên một clip Cảnh chính hoặc B-roll để thay nguồn', 'img');
  else if (d.lock) dragTag('Layer đang khoá', 'lock');
  else if (d.i < 0)
    dragTag(d.kind === 'scene' ? 'Nối “' + SRCDRAG + '” vào cuối timeline'
                               : 'Thêm “' + SRCDRAG + '” thành clip B-roll mới',
            d.kind === 'scene' ? 'img' : 'layers');
  else {
    // Do dai la thu duoc giu nguyen, nen phai noi truoc la co giu duoc khong:
    // video ngan hon o thi ca cu tha se bi tu choi (xem swapScene).
    const c = d.kind === 'scene' ? PLAN[d.i] : BR[d.i];
    const oke = !(vd && c && vd < c.dur - 0.05);
    dragTag(oke
      ? `Thay nguồn ${d.kind === 'scene' ? 'cảnh ' + (d.i + 1) : 'B-roll'} · giữ ${
          c.dur.toFixed(1)}s`
      : `“${SRCDRAG}” chỉ dài ${vd.toFixed(1)}s — clip này cần ${c.dur.toFixed(1)}s`,
      oke ? 'refresh' : 'warn');
  }
  const dt = $('dragtag');
  if (dt) {
    dt.style.left = (e.clientX + 14) + 'px';
    dt.style.top = (e.clientY + 16) + 'px';
  }
}

async function srcDoDrop(e) {
  e.preventDefault();
  const name = SRCDRAG, d = srcDropAt(e.clientX, e.clientY);
  srcDragEnd();
  if (!name || !cur || !d) return;
  if (d.lock) { toast('Layer đang khoá — mở khoá rồi thay nguồn'); return; }
  if (d.kind === 'scene') {
    if (d.i < 0) { await appendSrc([name]); toast('Đã nối “' + name + '” vào cuối'); }
    else swapScene(d.i, name);
    return;
  }
  if (d.i < 0) await addBrollFrom(name, d.at);
  else await swapBroll(d.i, name);
}

// Thay nguon cua MOT canh. Giu `dur` nen thu tu va cho dat cua moi canh khac
// khong nhuc nhich — do la ca diem cua thao tac nay.
function swapScene(i, name) {
  const s = PLAN[i];
  if (!s) return;
  if (s.src === name) { toast('Cảnh này đang dùng đúng file đó'); return; }
  const vd = VIDS[name];
  // Video ngan hon o thi BO QUA, khong nhet vao va cung khong cat ngan o lai:
  // `dur` vuot do dai file lam engine phai -stream_loop (xem seek_in ben
  // make_tiktok), tuc canh tu phat lai tu dau giua chung. Cat ngan o thi lai
  // pha dung cai loi hua "giu nguyen do dai". Cung luat voi planSpread().
  if (vd && vd < s.dur - 0.05) {
    toast(`“${name}” chỉ dài ${vd.toFixed(1)}s — cảnh này cần ${s.dur.toFixed(1)}s`);
    return;
  }
  const wasVid = !!VIDS[s.src];
  s.src = name;
  s.in = 0;                       // file khac -> diem cat cu khong con nghia gi
  delete s.need;                  // o "can them source" gio da co anh
  // Chuyen dong: video thi luon 'still' (no tu co chuyen dong roi), anh thi giu
  // nguyen kieu nguoi dung da chon — tru khi canh nay von la video, luc do
  // 'still' khong phai lua chon cua ai ca ma la he qua cua viec no la video.
  if (vd) s.motion = 'still';
  else if (wasVid || !s.motion || s.motion === 'still')
    s.motion = (MENUS[name] || ['still'])[0];
  fixMotions();
  SELKIND = 'scene'; SEL = i;
  redraw();
  toast(`Cảnh ${i + 1} → “${name}” · giữ ${s.dur.toFixed(1)}s`);
}

// Thay nguon cua mot clip B-roll. File phai nam trong `_broll/` nen luon phai
// chep sang — dung dung duong ma addBroll() va sceneToBroll() di.
async function swapBroll(k, name) {
  const c = BR[k];
  if (!c) return;
  // Do do dai TRUOC khi chep: tu choi sau khi chep thi de lai mot file thua
  // trong _broll/. File trong kho va ban chep cua no la mot, nen VIDS[name]
  // chinh la do dai cua ban sap chep.
  const vd = VIDS[name];
  if (vd && vd < c.dur - 0.05) {
    toast(`“${name}” chỉ dài ${vd.toFixed(1)}s — clip này cần ${c.dur.toFixed(1)}s`);
    return;
  }
  let src;
  try {
    const added = await copyBroll([cur + '/' + name]);
    if (!added.length) { toast('Không chép được file vào B-roll.'); return; }
    src = added[0];
  } catch (e) { toast(e.message); return; }
  if (c.src === src) { toast('Clip này đang dùng đúng file đó'); return; }
  c.src = src;
  // `cut_of` tro toi ban goc cua mot tam DA TACH NEN. Doi src roi thi no tro
  // tro toi mot tam khong con lien quan gi — nut "Tra nen goc" se tra ve nham.
  delete c.cut_of;
  if (vd) {
    BVIDS[src] = vd;
    c.in = 0;
    if (c.volume_db == null) c.volume_db = -25;
  } else { delete c.in; delete c.volume_db; }
  SELKIND = 'broll'; SELI = k;
  redraw();
  toast(`B-roll → “${name}” · giữ ${c.dur.toFixed(1)}s`);
}

// Tha vao cho trong cua track B-roll: mot clip MOI, dat ngay tai cho tha.
async function addBrollFrom(name, at) {
  let src;
  try {
    const added = await copyBroll([cur + '/' + name]);
    if (!added.length) { toast('Không chép được file vào B-roll.'); return; }
    src = added[0];
  } catch (e) { toast(e.message); return; }
  const c = mkBroll(src, brollDur(src));
  Object.assign(c, freeSlotAt(BR, c.dur, at));
  BR.push(c);
  ovSort('broll');
  SELKIND = 'broll'; SELI = BR.indexOf(c);
  redraw();
  toast('Đã thêm “' + name + '” vào B-roll');
}

// Keo canh doi cho tren track nguon.
//
// Nguyen tac: KHONG dung vao PLAN trong luc keo. Ban dau toi hoan doi ngay moi
// lan vuot nguong — mang doi thi toa do cac moc cung doi, vong sau lai tinh
// tren bo cuc moi nen don nhau, keo mot chut la nhay 2-3 canh roi chay tuot ve
// dau/cuoi. Gio moc bien tinh MOT LAN luc bat dau, trong khi keo chi ve vach
// chi cho, tha ra moi splice dung mot lan.
function sceneDrag(e, i) {
  if (e.target.closest('.blkdel') || e.button) return;
  if (hitSel(e, 'scene', PLAN[i])) return;
  e.preventDefault(); e.stopPropagation();
  SEL = i; SELKIND = 'scene';
  // Chon canh o ngoai playhead thi dua Preview vao giua canh, giong ovFocus
  // cua B-roll. Neu khong, khung chon khong co source nao de bam/keo.
  const sa = sceneStart(i), sb = sa + PLAN[i].dur;
  if (PVT < sa || PVT >= sb) setTime(sa + PLAN[i].dur / 2);
  redrawSelection();
  if (!PLAN || PLAN.length < 2) return;

  const body = $('t-src');
  const edges = [0];                       // x cua tung ranh gioi, co dinh
  PLAN.forEach(s => edges.push(edges[edges.length - 1] + s.dur * PXS));
  const w = edges[i + 1] - edges[i];
  const grab = e.clientX - body.getBoundingClientRect().left - edges[i];
  const x0 = e.clientX, y0 = e.clientY;
  let drop = i, moved = false, lines = null, toBr = false, lastX = x0;

  const move = ev => {
    const dx = ev.clientX - x0;
    lastX = ev.clientX;
    if (!moved) {
      // Do CA HAI truc: keo thang len track B-roll thi dx = 0, chi tinh dx thi
      // ca thao tac do khong bao gio duoc coi la "dang keo".
      if (Math.abs(dx) < 4 && Math.abs(ev.clientY - y0) < 4) return;
      moved = true;
      body.classList.add('dragging');
      const el = body.querySelector(`[data-i="${i}"]`);
      if (el) el.classList.add('drag');
      lines = edges.map(x => {             // vach o MOI ranh gioi
        const d = document.createElement('div');
        d.className = 'dropline';
        d.style.left = x + 'px';
        body.appendChild(d);
        return d;
      });
    }
    // Keo LEN track B-roll = doi vai tro, khong phai doi cho. Sang ca track
    // len de biet la tha xuong day thi canh nay thanh b-roll.
    const t = trkAt(ev.clientX, ev.clientY);
    toBr = !!(t && t.classList.contains('br'));
    dropHint(toBr ? t : null);
    if (toBr) {
      lines.forEach(d => d.classList.remove('on'));
      dragTag('Thả lên: đổi thành B-roll', 'layers');
      return;
    }
    // mep trai ao cua canh neu tha o day, roi lay tam cua no
    const left = ev.clientX - body.getBoundingClientRect().left - grab;
    const mid = left + w / 2;
    let k = 0;                             // canh dang nam duoi tam
    while (k < PLAN.length - 1 && mid >= edges[k + 1]) k++;
    drop = mid < (edges[k] + edges[k + 1]) / 2 ? k : k + 1;
    // sang o CHO CANH SE ROI VAO (sau khi da bo chinh no ra khoi mang), khong
    // phai o ranh gioi vua vuot — de vach dung yen khi tha ma khong doi gi
    const j = drop > i ? drop - 1 : drop;
    lines.forEach((d, n) => d.classList.toggle('on', n === j));
    dragTag(j === i ? `Giữ nguyên vị trí ${i + 1}`
                    : `Cảnh ${i + 1} → vị trí ${j + 1}`, 'img');
  };

  const up = () => {
    document.removeEventListener('mousemove', move);
    document.removeEventListener('mouseup', up);
    if (lines) lines.forEach(d => d.remove());
    body.classList.remove('dragging');
    dropHint(null); dragTag(null);
    if (moved && toBr) { sceneToBroll(i, timeAtX($('t-br'), lastX)); return; }
    if (moved) {
      let j = drop > i ? drop - 1 : drop;   // bo chinh no ra khoi mang truoc
      if (j !== i) {
        PLAN.splice(j, 0, PLAN.splice(i, 1)[0]);
        SEL = j;
      }
      fixMotions();
    }
    if (moved) redraw(); else redrawSelection();
  };
  document.addEventListener('mousemove', move);
  document.addEventListener('mouseup', up);
}

// 'article-voice' la nhan CUA TRANG WEB, khong phai kind cua server (job Nhap
// bai o server luon la 'article'). No danh dau doan job Nhap bai da ban giao
// folder cho ban dung va chi con dang doc giong — tu goc nhin cua timeline thi
// doan do y het mot lan tao voice binh thuong.
function isTtsJob(kind) {
  return kind === 'tts' || kind === 'tts-replace' || kind === 'article-voice'
    || kind === 'competitor-voice';
}

// Kind cua server -> nhan cua trang web. Job Nhap bai da qua moc `media_done`
// thi phan con lai cua no CHI la doc giong; noi lai voi no sau khi tai lai
// trang ma van goi la 'article' thi dock bao "đang tạo clip" va track Giong
// khong co clip cho nao.
function jobKind(j) {
  const k = (j && j.kind) || 'render';
  // `media_done` chi noi "da tai xong media" va no BAT ROI KHONG TAT. Lay mot
  // minh no de suy ra "dang doc giong" thi tu luc voice xong tro di client noi
  // sai: mo timeline cua mot job tu dong luc no dang render van thay layer
  // Voice chay thanh "Đang tạo giọng đọc… 94%".
  //
  // `area` la buoc that do chinh job bao ra (/api/job). Job nao chua bao buoc
  // — job Nhap bai cua ban dung — thi giu luat cu, va o do no dung: job do KET
  // THUC ngay sau khi doc giong.
  const voice = j && (j.area ? j.area === 'voice' : j.media_done);
  if (k === 'article' && voice) return 'article-voice';
  if (k === 'competitor' && voice) return 'competitor-voice';
  return k;
}

function drawVoiceTrack() {
  const b = $('t-voice');
  audioLaneLayout();
  b.style.width = trackW() + 'px';
  $('t-audio').style.width = trackW() + 'px';
  if (isTtsJob(JOB_KIND) && (!JOB_FOLDER || JOB_FOLDER === cur)) {
    const pct = Math.max(0, Math.min(100, Math.round(JOB_PROGRESS || 0)));
    $('nvo').textContent = 'đang tạo';
    b.innerHTML = `<div class="voicegen" id="voicegen" style="--progress:${pct}%">
      <i></i><span>Đang tạo giọng đọc… <b id="voicegenpct">${pct}%</b></span></div>`;
    return;
  }
  if (!VO.length) {
    $('nvo').textContent = '';
    b.innerHTML = '<button class="addbtn" onclick="openVoice()">' + ic('plus') + ic('mic') + ' Tạo giọng đọc</button>';
    return;
  }
  const n = laneCount(VO), h = audioLaneH('voice');
  $('nvo').textContent = VO.length + ' clip' + (n > 1 ? ' · ' + n + ' line' : '')
    + (VOICEDB ? ` · ${VOICEDB > 0 ? '+' : ''}${VOICEDB}dB` : '');
  drawClips(b, VO, 'voblk',
    c => {
      const meta = audioMeta('voice', c) || {}, vlen = meta.dur || 0;
      // cua so: anh rong (nguon/clip) lan, lui sang trai (in/clip) lan
      const k = vlen > 0 && c.dur > 0 ? vlen / c.dur : 1;
      const off = vlen > 0 && c.dur > 0 ? -(c.in || 0) / c.dur : 0;
      return `<img class="wave" src="/api/waveform?path=${encodeURIComponent(cur)}&src=${
        encodeURIComponent(c.src || '')}&t=${WKEY}"
        style="width:${(k * 100).toFixed(3)}%;left:${(off * 100).toFixed(3)}%">
        <span>${esc(c.src || 'voice')} · ${c.dur.toFixed(1)}s</span>`;
    },
    'voice', c => audioLen('voice', c), openVoice, h);
  drawLaneSeps(b, n, h);
}

function audioLaneH(kind) {
  return $('t-audio').closest('.trk').classList.contains('compact')
    ? 9 / laneCount(kind === 'voice' ? VO : MU) : LANE_H[kind];
}

// Voice va Nhac la hai track con trong cung layer Audio. Moi track con lai co
// nhieu line dong, nen chieu cao layer cha bang tong tat ca line cua ca hai.
function audioLaneLayout() {
  const body = $('t-audio'), v = $('t-voice'), m = $('t-music');
  const compact = body.closest('.trk').classList.contains('compact');
  const vh = compact ? 9 : laneCount(VO) * LANE_H.voice;
  const mh = compact ? 9 : laneCount(MU) * LANE_H.music;
  body.style.width = trackW() + 'px';
  body.style.height = (vh + mh) + 'px';
  v.style.top = '0px'; v.style.height = vh + 'px';
  m.style.top = vh + 'px'; m.style.height = mh + 'px';
}

function drawLaneSeps(body, n, h) {
  for (let i = 1; i < n; i++)
    body.insertAdjacentHTML('beforeend',
      `<div class="lanesep" style="top:${i * h}px"></div>`);
}

// The <audio> song ngoai phan track: ve lai track khong duoc pheo giet chung,
// neu khong click bat ky dau khi dang phat la nhac tat han.
// Am luong nghe thu cho ca hai track tieng. Dung cung mot moc headroom co dinh
// thay vi keo track to nhat len 1: cach cu lam Voice luon = 1 khi no dang to
// nhat, nen 0 dB va +6 dB nghe y het nhau.
function applyLevels(scene = null) {
  if (!scene && PLAN && PLAN.length) scene = PLAN[sceneAt(PVT).i];
  const nat = scene && VIDS[scene.src]
    ? (scene.nat_db == null ? -25 : scene.nat_db) : -60;
  const n = $('pvvid');
  document.querySelectorAll('#media audio[data-kind="voice"]').forEach(v =>
    v.volume = previewGain(VOICEDB));
  document.querySelectorAll('#media audio[data-kind="music"]').forEach(m =>
    m.volume = previewGain(MUSICDB));
  if (n) n.volume = previewGain(nat);
  // Video B-roll co track tieng rieng. Moi clip giu muc volume cua chinh no,
  // giong Canh chinh; anh B-roll va the Chu khong di qua nhanh nay.
  for (const el of ovEls)
    if (el._vid) el.volume = previewGain(el._clip.volume_db == null
                                         ? -25 : el._clip.volume_db);
}

function syncMedia() {
  const box = $('media');
  if (!VO.length)
    box.querySelectorAll('audio[data-kind="voice"]').forEach(x => x.remove());
  if (!MU.length)
    box.querySelectorAll('audio[data-kind="music"]').forEach(x => x.remove());
  if (PVRUN) syncAudio();
  applyLevels();      // the moi luon bat dau o volume 1, phai ap lai muc da chinh
}

function drawMusicTrack() {
  const b = $('t-music');
  audioLaneLayout();
  b.style.width = trackW() + 'px';
  $('t-audio').style.width = trackW() + 'px';
  if (!MU.length) {
    $('nmus').textContent = '';
    b.innerHTML = '<button class="addbtn" onclick="pickMusic()">' + ic('plus') + ic('music') + ' Chọn nhạc nền</button>';
    return;
  }
  const n = laneCount(MU), h = audioLaneH('music');
  $('nmus').textContent = MU.length + ' clip' + (n > 1 ? ' · ' + n + ' line' : '')
    + ' · ' + MUSICDB + 'dB';
  drawClips(b, MU, 'musblk',
    c => `<span>${esc((audioMeta('music', c) || {}).name || c.src || 'nhạc')} · ${
       c.dur.toFixed(1)}s</span>`,
    'music', c => audioLen('music', c), pickMusic, h);
  drawLaneSeps(b, n, h);
}

function seekAt(e, b) {
  const total = planTotal();
  if (!total) return;
  const r = b.getBoundingClientRect();
  setTime(Math.max(0, Math.min(total, (e.clientX - r.left) / PXS)));
  tickPlayhead();
}

// ---------------------------------------------------------- keo vach timing
function startDrag(e) {
  e.preventDefault(); e.stopPropagation();
  const g = e.currentTarget.dataset.g, b = $('t-src');
  const r = b.getBoundingClientRect();

  if (g === 'end') {                 // mo khoa: keo dai canh cuoi tu do
    const i = PLAN.length - 1;
    let acc = 0;
    for (let k = 0; k < i; k++) acc += PLAN[k].dur;
    const move = ev => {
      PLAN[i].dur = capDur(PLAN[i], (ev.clientX - r.left) / PXS - acc);
      redrawTracks();
      dragTag(`Cảnh cuối: ${PLAN[i].dur.toFixed(1)}s`, 'clock');
    };
    const up = () => {
      document.removeEventListener('mousemove', move);
      document.removeEventListener('mouseup', up);
      dragTag(null); drawInspector();
    };
    document.addEventListener('mousemove', move);
    document.addEventListener('mouseup', up);
    return;
  }

  // Vach giua hai canh: keo la DOI CHO CAT — canh trai dai ra bao nhieu thi
  // canh phai ngan di bay nhieu, tong khong doi.
  //
  // Truoc day chi canh TRAI doi, canh phai giu nguyen do dai va bi day sang —
  // nen chon mot canh roi keo dau BEN TRAI cua no thi do dai chinh no khong
  // nhuc nhich, hoa ra dang keo canh ben canh. Hai canh noi tiep nhau, khong co
  // khe ho, nen muon "keo duoc ca hai dau cua canh dang chon" thi vach bat buoc
  // phai an vao ca hai ben.
  const i = +g;
  let acc = 0;
  for (let k = 0; k < i - 1; k++) acc += PLAN[k].dur;
  const L = PLAN[i - 1], R = PLAN[i];
  const both = L.dur + R.dur;
  // Bam suong (khong xe qua 4px) = CHON ranh gioi nay cho tab Chuyen canh.
  // Nguong 4px lay dung cua sceneDrag: re nhe tay khong duoc tinh la keo.
  const x0 = e.clientX;
  let moved = false;
  const move = ev => {
    if (Math.abs(ev.clientX - x0) > 4) moved = true;
    // Moi ben khong duoc ngan hon MIN_SEG, va canh video khong duoc dai hon
    // phan con lai cua file (maxDur).
    const lo = Math.max(MIN_SEG, both - maxDur(R));
    const hi = Math.min(both - MIN_SEG, maxDur(L));
    if (lo > hi) return;                    // ca hai deu kin, khong doi duoc
    const a = Math.min(hi, Math.max(lo, (ev.clientX - r.left) / PXS - acc));
    L.dur = r2(a);
    R.dur = r2(both - a);
    redrawTracks();
    // Ca HAI so cung doi trong mot cu keo — hien ca hai, khong thi nguoi dung
    // chi thay canh minh nham toi ma khong biet canh ben canh mat bao nhieu.
    dragTag(`Cảnh ${i}: ${L.dur.toFixed(1)}s  ·  Cảnh ${i + 1}: ${
      R.dur.toFixed(1)}s`, 'clock');
  };
  const up = () => {
    document.removeEventListener('mousemove', move);
    document.removeEventListener('mouseup', up);
    dragTag(null);
    if (!moved) { trPick(i); return; }
    drawInspector(); savePlanSoon();
  };
  document.addEventListener('mousemove', move);
  document.addEventListener('mouseup', up);
}

function redrawTracks() {
  fitMusicBed();                 // nhac bam theo do dai video truoc khi ve
  syncLabW();                    // truoc fitZoom: viewW() phu thuoc vao no
  if (ZFIT) fitZoom();
  drawRuler(); drawSrcTrack(); drawBgTrack(); drawHookTrack();
  drawOvTrack('text'); drawRemotionTrack(); drawOvTrack('broll');
  drawVoiceTrack(); drawMusicTrack();
  drawSourceBox();               // tu bo qua khi danh sach chua doi
  applyLayerFolds();
  drawHintBar();
  syncPh();                      // PXS / LABW vua doi -> vach phai di theo
  showTotal();
}

function showTotal() {
  // Tong do dai KHONG con go tay duoc: no luon la layer dai nhat quyet dinh.
  // O nhap "tong" cu chi de ep moi track vua mot con so — khong ai dung, ma
  // ep xong thi clip bi cat/xoa hang loat rat kho hieu.
  const t = planTotal();
  // cho biet layer nao dang quyet dinh do dai
  // trackEnd, khong phai clipEnd: mot track la MANG clip, lay clip xa nhat
  const near = x => Math.abs(t - x) < 0.02;     // theo clip tren timeline
  const who = trackEnd(MU) > 0 && near(trackEnd(MU)) ? 'theo nhạc'
      : trackEnd(VO) > 0 && near(trackEnd(VO)) ? 'theo giọng'
      : scenesTotal() > 0 && near(scenesTotal()) ? 'theo cảnh chính'
      : trackEnd(TX) > 0 && near(trackEnd(TX)) ? 'theo chữ'
      : remotionTotal() > 0 && near(remotionTotal()) ? 'theo remotion'
      : trackEnd(BR) > 0 && near(trackEnd(BR)) ? 'theo b-roll'
      : hookReady() && near(clipEnd(HK)) ? 'theo hook'
      : curInfo && curInfo.bgimg ? 'theo nền'
      : NGTEXT.trim() ? 'theo nguồn' : '';
  const pname = cur ? base(cur) + ' · ' : '';
  $('deckinfo').textContent = PLAN
    ? `${pname}${PLAN.length} cảnh · ${t.toFixed(1)}s${who ? ` (${who})` : ''}`
    : 'chưa chia được cảnh';
  // so nguon da dung hien ngay tren nhan layer, khong can cau canh bao rieng
  if (!PLAN || !curInfo) return;
  const have = curInfo.n_img + curInfo.n_vid;
  const used = new Set(PLAN.map(s => s.src)).size;
  $('nsrc').textContent = `${used}/${have} dùng`;
}

// ================================================================ inspector
// Hang property cua hai layer phu. Text khong can thumbnail; B-roll chi dung
// thumbnail 20px trong dong metadata de nhan dien clip. Vi tri KHONG co o
// nhap: dat bang cach keo tren
// khung xem thu. Hai o Ngang/Doc truoc day day o hieu ung tran ra ngoai man
// hinh, ma keo van la cach ai cung dung — giu ca hai chi ton cho.
// Chon mot clip ma playhead dang dung ngoai no thi tren khung xem thu khong co
// gi de keo. Dua thanh trang vao giua clip — va giua clip cung la cho hieu ung
// vao/ra da chay xong, keo dung o do moi thay dung vi tri that.
function ovFocus(kind) {
  const c = ovArr(kind)[SELI];
  if (!c || ovAt(c, PVT)) return false;
  setTime((c.at || 0) + c.dur / 2);
  return true;
}

// ==================================================== o dieu khien mot dong
// Mot o = icon dan duong + gia tri, KHONG con dong nhan rieng ben tren. Ba
// dong cu (nhan 9px + gap + control 32px = 45px) rut con 32px; voi mot bang
// muoi o thi do la 130px chieu cao lay lai duoc.
//
// Nghia khong mat di: gia tri tu no da doc duoc ("Phóng to dần", "16:9",
// "84%"), icon de quet nhanh, va `lab` van di vao title= cua ca o.
const ctl = (icon, lab, inner, unit) =>
  `<div class="ctl" title="${esc(lab)}"><span class="ck">${ic(icon)}</span>${
    inner}${unit ? `<span class="cu">${esc(unit)}</span>` : ''}</div>`;

const numCtl = (icon, lab, id, val, {step = 1, min = 0, max = 100, unit = ''} = {}) =>
  ctl(icon, lab, `<input id="${id}" type="number" step="${step}" min="${min}"
        max="${max}" value="${val}" aria-label="${esc(lab)}">`, unit);

const selCtl = (icon, lab, id, opts) =>
  ctl(icon, lab, `<select id="${id}" aria-label="${esc(lab)}">${opts}</select>`);

// Tieu de mot nhom trong bang Thuoc tinh. Bang nay dung CHUNG mot bo cuc cho
// Canh chinh, B-roll va The chu — cung hai nhom, cung thu tu o trong tung
// nhom. Truoc day moi loai clip xep mot kieu (b-roll: Co - Bo goc - Cat ty le
// - hieu ung; canh: Chuyen dong - Cat ty le - Co - Bo goc - thoi luong - hieu
// ung), nen chon tu clip nay sang clip kia la moi o lai nhay sang mot cho
// khac du chung la cung mot thuoc tinh.
//
//   CO BAN      = hinh dang cua clip tren khung (co, bo goc, cat ty le, chu,
//                 tieng goc) — thu doi ngay ca khi clip dung yen
//   CHUYEN DONG = clip di chuyen the nao theo thoi gian (chuyen dong cua canh,
//                 hieu ung vao/ra va do dai cua chung)
const grp = lab => `<div class="fgrouphd">${esc(lab)}</div>`;

// ============================================================ can chinh vi tri
// Sau lenh can le cho cac component dat tren khung hinh (canh chinh da doi
// khung, tam b-roll, the chu).
//
//   chon 1 clip   -> can voi KHUNG PREVIEW (0..100%)
//   chon >= 2     -> can voi clip co DIEN TICH LON NHAT trong vung chon; chinh
//                    clip do dung yen, cac clip con lai chay theo no
//
// Cach lam: doc hop hien tai cua tung clip (dung y hop ma khung chon dang ve
// tren Preview), tinh do lech can thiet, roi cong do lech vao NEO x/y. Lam qua
// do lech nen dung cho ca ba loai clip du moi loai neo mot kieu — the chu neo
// theo tam o wrap, b-roll neo theo tam anh, canh neo theo tam hop sau crop.
const ALIGNABLE = new Set(['scene', 'broll', 'text', 'remotion']);

// Hop cua mot clip, tinh bang % cua khung Preview: {l, t, w, h}.
// null = chua do duoc (anh chua tai xong) — bo qua clip do thay vi doan bua
// mot hop sai roi day clip di lung tung.
function clipFrame(k, c) {
  if (k === 'scene') {
    const sb = sceneBox(c, VIDS[c.src] ? $('pvvid') : $('pvimg'));
    return {l: sb.l / PVW * 100, t: sb.t / PVH * 100,
            w: sb.w / PVW * 100, h: sb.h / PVH * 100};
  }
  const el = ovElOf(c);
  if (!el) return null;
  if (k === 'text') {
    // Clip dung preset: hop la BOX cua lop `sel` — voi `card` do la ca cai the
    // trang (thu nguoi dung keo), voi `quote` la lop chu (nen phu kin khung
    // nen lay no thi khung chon om ca man hinh, vo nghia).
    const f = fxOf(c);
    if (f) {
      const b = (fxBoxes(c) || {})[f.sel || 'text'];
      if (!b) return null;              // chua do xong — xem chu thich duoi
      // Box PHU KIN khung thi no khong noi duoc gi ve cho dat. Do dung la
      // truong hop lop chu cua `quote` — roi xuong duong do ALPHA ben duoi,
      // dung cach cua mot the chu thuong. Lay thang box o day thi khung chon
      // om ca man hinh, khong keo duoc va can le thanh vo nghia.
      if (b[0] > 0 || b[1] > 0 || b[2] < 1080 || b[3] < 1920)
        return {l: b[0] / 1080 * 100, t: b[1] / 1920 * 100,
                w: b[2] / 1080 * 100, h: b[3] / 1920 * 100};
    }
    // The chu la PNG kin khung: chieu ngang lay BE RONG WRAP (dung thu hai tay
    // nam dieu khien), chieu doc lay vung chu that doc tu alpha.
    const bb = textBBox(el);
    if (!bb) return null;
    const w = textWrapW(c);             // goi truoc: chinh no bat dau di do
    // Chua do xong be ngang thi textWrapW() tra ve so TAM 60. Can le tren mot
    // hop rong gap sau hop that thi ra mot ket qua sai ma khong ai biet la
    // sai — tra null de alignApply() bao "chua do duoc khung, thu lai sau mot
    // nhip" va lan bam sau la dung.
    if (!(+textStyle(c).w > 0) && TXWCACHE[textWKey(c)] == null) return null;
    return {l: (c.x == null ? 50 : c.x) - w / 2, t: bb.y * 100,
            w, h: bb.h * 100};
  }
  // offsetHeight (chieu cao BO CUC) chu khong phai getBoundingClientRect():
  // khung xem thu co the dang bi phong to bang Ctrl+lan chuot, ma PVH thi luon
  // la co goc — tron hai he do vao nhau la hop lech dung bang muc phong.
  const h = el.offsetHeight;
  if (!h) return null;                      // anh chua tai -> chua co ty le that
  const w = c.scale, hp = h / PVH * 100;
  return {l: (c.x == null ? 50 : c.x) - w / 2,
          t: (c.y == null ? 50 : c.y) - hp / 2, w, h: hp};
}

const alignItems = () =>
  selItems().filter(x => ALIGNABLE.has(x.k) && !kindLock(x.k));

const ALIGN_BTN = [
  ['left',   'alnL',  'Căn trái'],
  ['centerh','alnCH', 'Căn giữa theo chiều ngang'],
  ['right',  'alnR',  'Căn phải'],
  ['top',    'alnT',  'Căn trên'],
  ['middle', 'alnMV', 'Căn giữa theo chiều dọc'],
  ['bottom', 'alnB',  'Căn dưới'],
];
// Can deu: rai cac clip o GIUA cho khoang cach bang nhau, hai clip ngoai cung
// dung yen. Khac han can le — can le dua moi clip ve CUNG mot mep, can deu thi
// khong clip nao ve chung cho voi clip nao.
// Doi it nhat BA clip: hai clip thi khong co cai nao o giua de rai, bam vao
// khong bao gio doi duoc gi.
const DIST_MIN = 3;
const DIST_BTN = [
  ['disth', 'dstH', 'Căn đều theo chiều ngang'],
  ['distv', 'dstV', 'Căn đều theo chiều dọc'],
];

function alignBar() {
  const n = alignItems().length;
  const bar = $('alignbar');
  const mh = $('multihint');
  const multi = MULTI.length > 1 ? `${MULTI.length} clip đang chọn` : '';
  if (mh) mh.textContent = multi;
  // Ca hang khong con gi thi an han, khong de mot dai trong cao 45px
  const box = $('cliptools');
  if (box) box.classList.toggle('off', !n && !multi);
  if (!bar) return;
  if (!n) { bar.innerHTML = ''; bar.style.display = 'none'; return; }
  bar.style.display = '';
  // Moc can le noi trong title cua TUNG nut. Truoc day no con co mot icon
  // rieng dung dau hang (khung / bia ngam) — bo di vi mot cai khung rong khong
  // noi duoc no la "moc can", ma cau day du thi title da co san.
  const moc = n > 1 ? 'clip lớn nhất' : 'khung hình';
  const du = n >= DIST_MIN;
  bar.innerHTML = ALIGN_BTN.map(([m, i, t]) =>
      `<button data-aln="${m}" title="${t} — theo ${moc}"
               aria-label="${t}">${ic(i)}</button>`).join('')
    + '<span class="sep"></span>'
    + DIST_BTN.map(([m, i, t]) =>
        `<button data-aln="${m}" ${du ? '' : 'disabled'}
                 title="${t}${du ? '' : ` — cần chọn từ ${DIST_MIN} clip trở lên`}"
                 aria-label="${t}">${ic(i)}</button>`).join('');
  bar.querySelectorAll('[data-aln]').forEach(b => {
    b.onclick = () => alignApply(b.dataset.aln);
  });
}

// Dich MOT clip di `d` phan tram khung theo mot truc. Ca can le lan can deu
// deu di qua day — hai duong rieng thi cai nay sua ma cai kia quen (nhat la
// doan day ban do cache cua the chu ben duoi).
function nudgeClip(k, c, d, vert) {
  if (Math.abs(d) < 0.05) return false;
  if (k === 'scene') sceneMakeCustom(c);
  const key = vert ? 'y' : 'x';
  const cur0 = c[key] == null ? 50 : c[key];
  const val = Math.max(0, Math.min(100, Math.round((cur0 + d) * 10) / 10));
  const real = val - cur0;                  // sau khi kep 0..100
  c[key] = val;
  if (k === 'text') {
    // Hop doc cua the chu doc tu ALPHA cua tam PNG, ma tam PNG chi duoc ve
    // lai sau 180ms + mot vong len server. Khong day ban do cache theo thi
    // lan can le ke tiep van tinh tren hop CU va clip troi dan di — do duoc:
    // can duoi roi can tren lien tiep ra 95.6 -> 78.9 thay vi ve dung mep.
    // Tinh tien la phep bien doi khong doi hinh dang, nen day thang hop cu
    // di la dung, va onload cua tam PNG moi se do lai chinh xac.
    const el = ovElOf(c);
    if (el && el._bb && vert) el._bb = {...el._bb, y: el._bb.y + real / 100};
    ovStyleDirty(c);                        // doi x/y la phai ve lai tam PNG
  } else if (k === 'broll') syncOvEl(c);
  return true;
}

function alignApply(mode) {
  const items = alignItems();
  if (!items.length) return;
  const boxes = [];
  for (const x of items) {
    const f = clipFrame(x.k, x.c);
    if (f) boxes.push({k: x.k, c: x.c, f});
  }
  if (!boxes.length) { toast('Chưa đo được khung của clip — thử lại sau một nhịp'); return; }
  const dist = mode === 'disth' || mode === 'distv';
  const vert = dist ? mode === 'distv'
                    : (mode === 'top' || mode === 'middle' || mode === 'bottom');
  const lbl = ([...ALIGN_BTN, ...DIST_BTN].find(a => a[0] === mode) || [])[2] || 'Căn';
  let moved = 0;

  if (dist) {
    if (boxes.length < DIST_MIN) {
      toast(`Căn đều cần chọn từ ${DIST_MIN} clip trở lên`);
      return;
    }
    // Rai theo TAM chu khong theo khe ho giua hai hop. Tam la dung thu `x`/`y`
    // dang neo (the chu neo theo tam o wrap, b-roll theo tam anh, canh theo
    // tam hop sau crop), nen phep tinh khong phu thuoc vao be ngang/chieu cao
    // — ma be ngang cua the chu thi doc tu ALPHA cua mot tam PNG co the con
    // dang duoc ve lai. Rai theo khe ho se troi theo dung cai do dai chua kip
    // cap nhat do.
    // Doc thang NEO `x`/`y` khi co, khong doc tam hop da do. Voi ca ba loai
    // clip thi neo CHINH LA tam hop (the chu neo tam o wrap, b-roll tam anh,
    // canh tam hop sau crop) — nhung hop doc cua the chu do tren mot canvas
    // 108x192, tuc lam tron theo luoi 0,52%. Doc tam da do thi moi lan bam lai
    // tinh tu mot con so vua bi lam tron, va clip nhich them mot chut: do duoc
    // 37,3 -> 37,4 -> 37,5 qua ba lan bam. Doc neo thi bam lan hai la "Da o
    // dung vi tri", dung nhu mot thao tac can deu phai la.
    const mid = b => {
      const a = vert ? b.c.y : b.c.x;
      return a == null ? (vert ? b.f.t + b.f.h / 2 : b.f.l + b.f.w / 2) : a;
    };
    const ord = boxes.slice().sort((a, b) => mid(a) - mid(b));
    const a0 = mid(ord[0]), a1 = mid(ord[ord.length - 1]);
    const step = (a1 - a0) / (ord.length - 1);
    if (Math.abs(a1 - a0) < 0.1) {
      toast('Các clip đang chồng lên nhau — kéo tách ra rồi căn đều');
      return;
    }
    // Hai clip ngoai cung dung yen: chung la cai khung ma phan giua duoc rai
    // vao. Dong bien do lai thi mot cu bam co the day ca cum ra khoi khung.
    for (let n = 1; n < ord.length - 1; n++) {
      const b = ord[n];
      if (nudgeClip(b.k, b.c, (a0 + step * n) - mid(b), vert)) moved++;
    }
  } else {
    // Moc: mot clip thi la khung hinh; nhieu clip thi la clip DIEN TICH LON
    // NHAT (chinh no khong xe dich vi do lech cua no bang 0).
    // Hai clip cung dien tich khong phai chuyen hiem (the chu cung kieu, khac
    // be ngang wrap): pha hoa bang be ngang roi den thu tu chon, de cung mot
    // vung chon luon cho ra cung mot moc.
    const bigger = (b, a) => {
      const ab = b.f.w * b.f.h, aa = a.f.w * a.f.h;
      return ab !== aa ? ab > aa : b.f.w > a.f.w;
    };
    const ref = boxes.length < 2 ? {l: 0, t: 0, w: 100, h: 100}
      : boxes.reduce((a, b) => (bigger(b, a) ? b : a)).f;
    const dOf = f => ({
      left:    ref.l - f.l,
      centerh: (ref.l + ref.w / 2) - (f.l + f.w / 2),
      right:   (ref.l + ref.w) - (f.l + f.w),
      top:     ref.t - f.t,
      middle:  (ref.t + ref.h / 2) - (f.t + f.h / 2),
      bottom:  (ref.t + ref.h) - (f.t + f.h),
    })[mode] || 0;
    for (const {k, c, f} of boxes)
      if (nudgeClip(k, c, dOf(f), vert)) moved++;
  }

  if (!moved) { toast('Đã ở đúng vị trí'); return; }
  toast(`${lbl} · ${moved} clip`);
  // savePlanSoon() gom 700ms roi moi chot mot buoc lich su — bam can le vai
  // lan lien tiep vi vay la MOT lan Ctrl+Z, dung nhip voi thao tac keo.
  paintStage(PVT); paintOvEdit();
  savePlanSoon();
}

function drawOvInspector(kind, box) {
  const isTx = kind === 'text';
  const arr = ovArr(kind), c = arr[SELI];
  // b-roll la video thi co them diem cat, y het o "Cat tu" cua canh chinh.
  const bvd = !isTx && BVIDS[c.src];
  // Anh da tach nen thi KHONG con o "Bo goc": bo goc ben engine lam bang
  // alphamerge, ma alphamerge GHI DE ca kenh alpha — dat mot mat na chu nhat
  // bo goc len tam da tach nen la nen cu hien tro lai nguyen ven. Xem
  // ov_chain() buoc 2 trong make_tiktok.py.
  const isCut = !isTx && isCutout(c.src);
  const fxc = isTx ? fxOf(c) : null;
  const animOpts = animOptions;
  const cropOpts = v => (CROPS || ['']).map(r => `<option value="${r}" ${
      r === (v || '') ? 'selected' : ''}>${r || 'nguyên bản'}</option>`).join('');
  // Bo cuc PHAI trung voi bang cua Canh chinh: nhom CO BAN (co - bo goc - cat
  // ty le - tieng goc) roi nhom CHUYEN DONG (hieu ung vao - ra - do dai). Xem
  // chu thich o grp().
  box.innerHTML = `<div class="insp compact ${isTx ? 'txinsp' : 'brinsp'}">
    ${grp('Cơ bản')}
    ${isTx
      ? `<div class="f-wide">
           <textarea id="txBody" placeholder="Nội dung thẻ chữ…"
             aria-label="Nội dung thẻ chữ">${esc(c.text || '')}</textarea></div>
         ${numCtl('type', 'Cỡ chữ', 'ovSize', textStyle(c).size,
                  {step: 2, min: 10, max: 300, unit: 'px'})}
         <div class="fgrp" title="Màu chữ"><span class="fglab">${ic('color')}</span>
           ${colorField('ovColor', String(textStyle(c).color).slice(0, 7), false)}</div>`
      : `${numCtl('scale', 'Cỡ ảnh — % bề ngang khung', 'ovS', c.scale,
                  {step: 5, min: 5, max: 200, unit: '%'})}
         ${isCut ? '' : numCtl('radius', 'Bo góc ảnh', 'ovRad',
                  c.round == null ? 0 : c.round,
                  {step: 5, min: 0, max: 50, unit: '%'})}
         <div class="f-wide">${selCtl('crop', 'Cắt tỷ lệ', 'ovCrop', cropOpts(c.crop))}</div>
         ${bvd ? '' : `<div class="f-wide">${cutoutBtn(c)}</div>`}`}
    ${bvd ? `${numCtl('clock', `Điểm bắt đầu trong file nguồn (dài ${
             bvd.toFixed(1)}s)`, 'ovSrcIn', (c.in || 0).toFixed(1),
             {step: 0.5, min: 0, max: +bvd.toFixed(1), unit: 's'})}
    <div class="f-wide volume-field" title="Âm lượng tiếng gốc của video B-roll">
      <div class="volume-row">
        ${ctl('vol', 'Âm lượng tiếng gốc (dB)',
          `<input id="ovVolN" type="number" min="-60" max="6" step="1"
                  value="${c.volume_db == null ? -25 : c.volume_db}"
                  aria-label="Âm lượng tiếng gốc (dB)">`, 'dB')}
        <input id="ovVol" type="range" min="-60" max="6" step="1"
               value="${c.volume_db == null ? -25 : c.volume_db}"
               aria-label="Âm lượng tiếng gốc">
      </div><div class="fnote">−60 gần tắt · mặc định −25</div></div>` : ''}
    ${isTx ? `<button class="sm stylebtn wide btnic" id="ovStyle"
        title="Mở bảng kiểu chữ đầy đủ: font, độ đậm, viền, bóng, nền"
        >${ic('type')} Kiểu chữ…</button>` : ''}
    ${grp('Chuyển động')}
    ${isTx ? selCtl('layers', 'Preset hiệu ứng động — dựng nhiều lớp cho thẻ chữ',
                    'ovFx', fxOptions(c.fx)) : ''}
    ${fxc && fxc.grad ? numCtl('bg', 'Độ đục của nền preset', 'ovFxOp',
                   Math.round(textStyle(c).fxop),
                   {step: 5, min: 0, max: 100, unit: '%'}) : ''}
    ${fxc ? '' : selCtl('fxin', 'Hiệu ứng vào', 'ovAnimIn', animOpts(c.anim_in))}
    ${selCtl('fxout', 'Hiệu ứng ra', 'ovAnimOut', animOpts(c.anim_out))}
    ${numCtl('clock', 'Thời lượng hiệu ứng vào / ra', 'ovAd',
             animDur(c).toFixed(2), {step: 0.1, min: 0.05, max: 3, unit: 's'})}
    ${fxc ? `<div class="fnote f-wide">${esc(fxc.label)}: ${
      fxc.stage.map(s => FX_PART_LBL[s.part] || s.part).join(' → ')
      } — mỗi lớp vào lệch nhau một nhịp.</div>` : ''}
  </div>`;

  const upd = () => {
    // Preset lo hieu ung VAO cua tung lop, o do khong co mat.
    if ($('ovAnimIn')) c.anim_in = $('ovAnimIn').value;
    c.anim_out = $('ovAnimOut').value;
    c.adur = Math.max(0.05, Math.min(3, parseFloat($('ovAd').value) || 0.5));
    if (isTx) {
      c.text = $('txBody').value;
      c.size = Math.max(10, parseFloat($('ovSize').value) || textStyle(c).size);
      c.color = $('ovColor').value;
    } else {
      c.scale = Math.max(5, Math.min(200, parseFloat($('ovS').value)));
      c.crop = $('ovCrop').value;
      // O "Bo goc" khong co mat voi anh da tach nen — doc thang la nem loi.
      if ($('ovRad'))
        c.round = Math.max(0, Math.min(50, parseFloat($('ovRad').value) || 0));
      if (bvd) {
        c.in = Math.max(0, Math.min(Math.max(0, bvd - MIN_SEG),
          parseFloat($('ovSrcIn').value) || 0));
        c.dur = Math.min(c.dur, bvd - c.in);
      }
    }
    redraw();
  };
  // Hang nay khong con o thoi gian lan o toa do: cho dat / do dai keo tren
  // timeline, vi tri keo tren khung xem thu. Con lai deu la thu khong keo duoc.
  ['ovAnimIn','ovAnimOut','ovAd'].forEach(id => { if ($(id)) $(id).onchange = upd; });
  if ($('ovFx')) $('ovFx').onchange = () => applyFx(c, $('ovFx').value);
  if ($('ovFxOp')) $('ovFxOp').onchange = () => {
    c.fxop = Math.max(0, Math.min(100, parseFloat($('ovFxOp').value) || 0));
    ovSig = '';                       // doi tam gradient -> phai dung lai the
    redrawKeepInsp();
  };
  (isTx ? ['txBody','ovSize']
        : ['ovS','ovCrop'].concat(isCut ? [] : ['ovRad'])
                          .concat(bvd ? ['ovSrcIn'] : []))
    .forEach(id => { $(id).onchange = upd; });
  if ($('ovCut')) $('ovCut').onclick = () => isCut ? uncutSel() : cutoutSel();
  if (bvd) {
    const vs = $('ovVol'), vn = $('ovVolN');
    const setVol = v => {
      const n = Math.max(-60, Math.min(6, Math.round(parseFloat(v) || 0)));
      c.volume_db = n; vs.value = vn.value = n;
      applyLevels();
      savePlanSoon();
    };
    vs.oninput = () => setVol(vs.value);
    vn.oninput = () => setVol(vn.value);
  }
  // Doi mau KHONG di qua upd(): upd goi redraw() -> dung lai ca hang property
  // -> popover chon mau bi vut giua chung. Chi ghi mau roi ve lai phan con lai.
  if (isTx) bindColor('ovColor', () => {
    c.color = $('ovColor').value;
    redrawKeepInsp();
  });
  if (isTx) $('ovStyle').onclick = () => openTextStyle();

  // Them clip: bam thang vao nhan track. Doi anh cua clip dang chon: nhay dup
  // vao chinh clip do tren timeline — giong het cach lam cua giong / nhac.
  // Xoa van chi nam o dau X tren chinh clip, khong dua vao thanh nay: mot
  // thao tac pha huy thi chi nen co MOT cho, va cho do la tren vat the that.
  $('sceneacts').innerHTML =
    `${cutBtns('ov')}
     <button class="sm" id="ovDup" title="Nhân đôi clip này"
             aria-label="Nhân đôi clip này">${ic('dup')}</button>
     ${propBtns(kind)}`;
  bindCut('ov');
  $('ovDup').onclick = () => dupOv(kind);
  bindProps();
  alignBar();
}

// Hang tieu de bang Thuoc tinh KHONG con the nhan dien clip dang chon
// (thumbnail + loai + "3/11" + ten file). Ba trong bon thu do da doc duoc ngay
// tren chinh clip o timeline — con cho nay la cho duy nhat con trong de dat
// hai tab Thuoc tinh / Chuyen canh.


// Bang Thuoc tinh cua clip Remotion dung DUNG bo cuc cua b-roll: nhom Co ban
// (Cỡ - Bo góc - phan rieng theo loai) roi nhom Chuyen dong (Hieu ung vao -
// Thoi luong). Khac duy nhat: danh sach hieu ung la 14 preset cua Remotion.
// Khong con o toa do, z-index, opacity, rotate, ID hay "motion frames" — cho
// dat keo tren khung xem thu, thoi gian keo tren timeline, thu tu chong lop la
// thu tu lan nhu moi layer khac.
function drawRemotionInspector(box) {
  const c = remotionArr()[SELI];
  if (!c) { box.innerHTML = ''; $('sceneacts').innerHTML = ''; alignBar(); return; }
  const meta = c.type === 'element' ? remEl(c.el) : null;
  // Preset dang dung ma khong con trong danh sach (plan cu, hoac server ha bot)
  // van phai hien ra, khong thi o chon lang le doi hieu ung cua clip.
  const names = REM_MOTIONS.includes(c.anim_in || 'none')
    ? REM_MOTIONS : [...REM_MOTIONS, c.anim_in];
  const animOpts = names.map(x =>
    `<option value="${esc(x)}" ${x === (c.anim_in || 'none') ? 'selected' : ''}>${
      esc(REM_MOTION_LBL[x] || x)}</option>`).join('');

  let specific = '';
  if (c.type === 'text') {
    specific = `<div class="f-wide">
        <textarea id="remText" placeholder="Nội dung…"
          aria-label="Nội dung clip Remotion">${esc(c.text || '')}</textarea></div>
      ${numCtl('type', 'Cỡ chữ', 'remSize', c.fontSize == null ? 90 : c.fontSize,
               {step: 2, min: 10, max: 400, unit: 'px'})}
      <div class="fgrp" title="Màu chữ"><span class="fglab">${ic('color')}</span>
        ${colorField('remColor', String(c.color || '#ffffff').slice(0, 7), false)}</div>`;
  } else if (c.type === 'element') {
    specific = `<div class="f-wide fnote">${esc(meta ? meta.title : c.el)}${
      meta ? ` · ${esc(meta.category)}` : ' · không còn trong thư viện'}</div>
      <button class="sm wide btnic" id="remSwap"
        title="Đổi sang element khác">${ic('layers')} Đổi element…</button>`;
  } else {
    specific = `<div class="f-wide remsrc"><label>Nguồn</label><div><input id="remSrc"
        value="${esc(c.src || '')}" placeholder="chọn ảnh / video">
        <button class="sm" id="remPick" title="Chọn file">${ic('folder')}</button></div></div>
      <div class="f-wide">${selCtl('crop', 'Cách lấp khung', 'remFit',
        ['contain', 'cover', 'fill'].map(x =>
          `<option value="${x}" ${x === (c.fit || 'contain') ? 'selected' : ''}>${
            {contain: 'vừa khung', cover: 'lấp đầy', fill: 'kéo cho vừa'}[x]}</option>`)
        .join(''))}</div>`;
  }

  box.innerHTML = `<div class="insp compact brinsp reminsp">
    ${grp('Cơ bản')}
    ${numCtl('scale', 'Cỡ — % bề ngang khung', 'remS', c.scale,
             {step: 5, min: 5, max: 200, unit: '%'})}
    ${numCtl('radius', 'Bo góc', 'remRad', c.round == null ? 0 : c.round,
             {step: 5, min: 0, max: 50, unit: '%'})}
    ${specific}
    ${grp('Chuyển động')}
    <div class="f-wide">${selCtl('fxin', 'Hiệu ứng vào — thư viện Remotion',
                                 'remAnim', animOpts)}</div>
    ${numCtl('clock', 'Thời lượng hiệu ứng vào', 'remAd',
             (c.adur == null ? 0.5 : c.adur).toFixed(2),
             {step: 0.1, min: 0.05, max: 5, unit: 's'})}
  </div>`;

  const upd = () => {
    c.scale = Math.max(5, Math.min(200, parseFloat($('remS').value) || c.scale));
    c.round = Math.max(0, Math.min(50, parseFloat($('remRad').value) || 0));
    c.anim_in = $('remAnim').value;
    c.adur = Math.max(0.05, Math.min(5, parseFloat($('remAd').value) || 0.5));
    if (c.type === 'text') {
      c.text = $('remText').value;
      c.fontSize = Math.max(10, parseFloat($('remSize').value) || 90);
    } else if (c.type === 'image' || c.type === 'video') {
      c.src = $('remSrc').value.trim();
      c.fit = $('remFit').value;
    }
    redraw();
  };
  ['remS', 'remRad', 'remAnim', 'remAd'].forEach(id => { if ($(id)) $(id).onchange = upd; });
  ['remText', 'remSize', 'remSrc', 'remFit'].forEach(id => { if ($(id)) $(id).onchange = upd; });
  // Doi mau KHONG di qua upd(): upd goi redraw() -> dung lai ca hang property
  // -> popover chon mau bi vut giua chung. Cung bay da ghi o layer Chu.
  if ($('remColor')) bindColor('remColor', () => {
    c.color = $('remColor').value;
    ovSig = ''; redrawKeepInsp();
  });
  if ($('remSwap')) $('remSwap').onclick = () => openElementLib(c);
  if ($('remPick')) $('remPick').onclick = () => {
    openBrowser({title: `Chọn ${REM_TYPE_LABEL[c.type]} cho clip Remotion`,
      kinds: c.type === 'image' ? 'img' : 'vid', multi: false,
      start: lastBrowse || cur, onPick: ps => {
        const q = ps[0] || '';
        c.src = q.startsWith(cur + '/') ? q.slice(cur.length + 1) : q;
        closeModal(); redraw();
      }});
  };
  // Cung bo nut voi b-roll va the chu: cat tai thanh trang, nhan doi, chep
  // thuoc tinh. Xoa van chi nam o dau X tren chinh clip.
  $('sceneacts').innerHTML =
    `${cutBtns('ov')}
     <button class="sm" id="remDup" title="Nhân đôi clip này"
             aria-label="Nhân đôi clip này">${ic('dup')}</button>
     ${propBtns('remotion')}`;
  bindCut('ov');
  $('remDup').onclick = () => dupOv('remotion');
  bindProps();
  alignBar();
}

function drawInspector() {
  const box = $('insp');
  if (SELKIND === 'remotion' && REM) {
    drawRemotionInspector(box); return;
  }
  if (SELKIND === 'hook' && hookReady()) {   // dang chon lop hook
    const tpl = HOOK.templates.map(t =>
      `<option value="${esc(t.id)}" ${t.id === HTPL ? 'selected' : ''}>${
        esc(t.label)}</option>`).join('');
    box.innerHTML = `<div class="insp compact">
      <div class="f-wide"><textarea id="hktx" placeholder="Chữ trên hook…"
        aria-label="Chữ trên hook">${esc(HTEXT)}</textarea></div>
      <div class="f-wide">${selCtl('hook', 'Mẫu hook', 'hktp', tpl)}</div>
      <button class="sm wide btnic" id="hkbig"
        title="Mở bảng hook lớn để xem và sửa">${ic('frame')} Xem lớn</button>
    </div>`;
    $('hktx').onchange = () => applyHook($('hktx').value, HTPL);
    $('hktp').onchange = () => applyHook(HTEXT, $('hktp').value);
    $('hkbig').onclick = openHook;
    $('sceneacts').innerHTML = '';
    alignBar();
    return;
  }
  if (SELKIND === 'bg' && curInfo.bgimg) {
    const n = PLAN ? PLAN.filter(x => USES_FIT.has(x.motion)).length : 0;
    box.innerHTML = `<div class="insp compact">
      <div class="f-wide fnote" style="white-space:normal">
        Thay cho viền blur sau cảnh — áp dụng cho <b>${n}/${
        PLAN ? PLAN.length : 0}</b> cảnh.
        Cảnh lia ngang/dọc cắt kín khung nên không có viền để thay.</div>
    </div>`;
    $('sceneacts').innerHTML =
      `<button class="sm" id="bgSwap" title="Đổi sang ảnh nền khác"
               aria-label="Đổi ảnh nền">${ic('refresh')}</button>`;
    $('bgSwap').onclick = swapBg;
    alignBar();
    return;
  }
  if (SELKIND === 'nguon') {          // component thu hai cua layer hook
    const bos = ((NGUON && NGUON.bo) || []).map(b =>
      `<option value="${esc(b)}" ${b === NGBO ? 'selected' : ''}>${esc(b)}</option>`).join('');
    box.innerHTML = `<div class="insp compact">
      <div class="f-wide">${ctl('link', 'Tên nguồn tin — hiện thành "Theo: <tên>"',
        `<input id="ngtx" placeholder="vd: vietnamnet" value="${esc(NGTEXT)}"
                aria-label="Tên nguồn tin">`)}</div>
      <div class="f-wide">${selCtl('layers', 'Bộ template nhận diện', 'ngbo2', bos)}</div>
      ${(NGUON && (NGUON.missing || []).length)
        ? `<div class="f-wide warn" style="margin:0">Thiếu nền: ${
             esc(NGUON.missing.join(', '))}</div>` : ''}
    </div>`;
    $('ngtx').onchange = () => applyNguon($('ngtx').value, NGBO);
    $('ngbo2').onchange = () => applyNguon(NGTEXT, $('ngbo2').value);
    $('sceneacts').innerHTML = '';
    alignBar();
    return;
  }
  if ((SELKIND === 'broll' || SELKIND === 'text') && ovArr(SELKIND)[SELI]) {
    drawOvInspector(SELKIND, box);
    return;
  }
  if (SELKIND === 'voice' || SELKIND === 'music') {
    const arr = SELKIND === 'voice' ? VO : MU;
    const c = arr[SELI];
    if (c) {
      // Hai track tieng dung CHUNG mot bo cuc: ten nguon - cat tu - muc.
      // Rieng nhac khong con popup, chinh thang o day.
      const isV = SELKIND === 'voice';
      const lvl = isV ? VOICEDB : MUSICDB;
      box.innerHTML = `<div class="insp compact audioinsp">
        <div class="f-wide volume-field"
             title="Âm lượng ${isV ? 'giọng đọc' : 'nhạc nền'} (dB)">
          <div class="volume-row">
            ${ctl('vol', `Âm lượng ${isV ? 'giọng đọc' : 'nhạc nền'} (dB)`,
              `<input id="cLvlN" type="number" min="${isV ? -12 : -30}"
                      max="${isV ? 6 : 0}" step="1" value="${lvl}"
                      aria-label="Âm lượng (dB)">`, 'dB')}
            <input id="cLvl" type="range" min="${isV ? -12 : -30}"
                   max="${isV ? 6 : 0}" step="1" value="${lvl}"
                   aria-label="Âm lượng">
          </div>
          <div class="fnote">${isV ? '0 = chuẩn −16 LUFS'
                                   : 'tự hạ xuống khi có giọng đọc'}</div></div>
      </div>`;
      // Khong con o "Cat tu": keo DAU clip tren timeline da doi diem cat roi
      // (clipDrag mode 'head' day ca 'in' theo — chi b-roll / the chu moi bo
      // qua vi anh tinh khong co diem cat). Hang nay gio chi con volume.
      const sl = $('cLvl'), nb = $('cLvlN');
      const setLvl = v => {
        const n = Math.round(parseFloat(v) || 0);
        sl.value = nb.value = n;
        if (isV) {
          VOICEDB = n;
          $('nvo').textContent = VO.length + ' clip'
            + (n ? ` · ${n > 0 ? '+' : ''}${n}dB` : '');
        } else {
          MUSICDB = n;
          $('nmus').textContent = MU.length + ' clip · ' + n + 'dB';
        }
        applyLevels();
        savePlanSoon();
      };
      sl.oninput = () => setLvl(sl.value);
      nb.oninput = () => setLvl(nb.value);
      // Doi nguon nam o NHAN track, xoa nam o dau X tren chinh clip — hang
      // property chi con thu phai go/keo.
      $('sceneacts').innerHTML = cutBtns('isp');
      bindCut('isp');
      alignBar();
      return;
    }
  }
  if (!PLAN || !PLAN.length) {
    box.innerHTML = ''; $('sceneacts').innerHTML = '';
    alignBar();
    return;
  }
  const i = Math.min(SEL, PLAN.length - 1), s = PLAN[i], vd = VIDS[s.src];
  const menu = MENUS[s.src] || ALLM;
  // Nhan hien ra la tieng Viet (motionLbl), gia tri gui di van la khoa cua
  // engine. Dau ⚠ gio chi con nghia CHAT LUONG — "kieu nay phai phong anh nay
  // len, se hoi be" — chu khong con nghia "khong dung duoc": moi kieu deu chay
  // duoc voi moi anh (xem pan_chain ben make_tiktok.py) va khong kieu nao bi
  // fixMotions() bat nguoc lai nua.
  const mo = ALLM.map(m => `<option value="${m}" ${m === s.motion ? 'selected' : ''}>${
    esc(motionLbl(m))}${menu.includes(m) || m === 'still' ? '' : ' ⚠'}</option>`).join('');
  // Khong con o "Nguon canh" va o "Can khung" trong bang Thuoc tinh:
  //  - doi nguon cua mot canh dang co = xoa canh do roi them canh moi tu nhan
  //    track "Canh chinh"; giu them mot o select chi tao ra hai duong lam cung
  //    mot viec, ma o do lai dai bang ca hang.
  //  - can khung tren/giua/duoi da nam trong thanh CAN LE (alignApply), noi no
  //    dung chung mot mo hinh voi b-roll va the chu.
  const sceneAnim = animOptions;
  // Bo cuc PHAI trung voi bang cua B-roll / The chu — xem chu thich o grp().
  box.innerHTML = `<div class="insp compact sceneinsp">
    ${grp('Cơ bản')}
    ${numCtl('scale', 'Cỡ cảnh — % so với khung', 'ispsc',
             s.scale == null ? 100 : s.scale, {step: 5, min: 5, max: 400, unit: '%'})}
    ${numCtl('radius', 'Bo góc cảnh', 'ispRad', s.round == null ? 0 : s.round,
             {step: 5, min: 0, max: 50, unit: '%'})}
    <div class="f-wide">${selCtl('crop', 'Cắt tỷ lệ', 'ispCrop', (CROPS || ['']).map(r =>
      `<option value="${r}" ${r === (s.crop || '') ? 'selected' : ''}>${
        r || 'nguyên bản'}</option>`).join(''))}</div>
    ${vd ? `<div class="f-wide volume-field" title="Âm lượng tiếng gốc của video">
        <div class="volume-row">
          ${ctl('vol', 'Âm lượng tiếng gốc của video (dB)',
            `<input id="ispNatN" type="number" min="-60" max="6" step="1"
                    value="${s.nat_db == null ? -25 : s.nat_db}"
                    aria-label="Âm lượng tiếng gốc (dB)">`, 'dB')}
          <input id="ispNat" type="range" min="-60" max="6" step="1"
                 value="${s.nat_db == null ? -25 : s.nat_db}"
                 aria-label="Âm lượng tiếng gốc">
        </div><div class="fnote">−60 gần tắt · mặc định −25</div></div>`
         : ''}
    ${grp('Chuyển động')}
    <div class="f-wide">${selCtl('motion', 'Chuyển động của cảnh', 'ispmo', mo)}</div>
    ${selCtl('fxin', 'Hiệu ứng vào', 'ispAnimIn', sceneAnim(s.anim_in))}
    ${selCtl('fxout', 'Hiệu ứng ra', 'ispAnimOut', sceneAnim(s.anim_out))}
    ${numCtl('clock', 'Thời lượng hiệu ứng vào / ra', 'ispAd',
             animDur(s).toFixed(2), {step: 0.1, min: 0.05, max: 3, unit: 's'})}
    </div>`;

  $('sceneacts').innerHTML = `
    ${cutBtns('isp')}
    <button class="sm" id="ispDup" title="Nhân đôi cảnh này"
            aria-label="Nhân đôi cảnh này">${ic('dup')}</button>
    ${propBtns('scene')}`;

  $('ispmo').onchange = () => {
    // Chon gi thi ra nay. Kiem hop le nam trong redraw() -> fixMotions(),
    // va no chi doi khi kieu vua chon khong chay duoc voi chinh anh nay.
    const want = $('ispmo').value;
    s.motion = want;
    redraw();
    // Bi doi thi phai NOI RA. Im lang doi gia tri la thao tac kho hieu nhat:
    // nguoi dung bam mot kieu, o select nhay ve kieu khac, khong biet tai sao.
    // Gio khong con duong nao doi nua (fixMotions chi kiem khoa co that), nen
    // nhanh nay chi con la luoi chan; thay vao do bao truoc ve DO NET.
    if (s.motion !== want)
      toast(`"${motionLbl(want)}" không phải là một kiểu chuyển động hợp lệ `
            + `— đã đổi sang "${motionLbl(s.motion)}".`);
    else if (want !== 'still' && !(MENUS[s.src] || []).includes(want))
      toast(`"${motionLbl(want)}" phải phóng to ảnh này để cắt kín khung `
            + `— vẫn chạy, nhưng hình sẽ hơi kém nét.`);
  };
  $('ispsc').onchange = () => {
    s.scale = Math.max(5, Math.min(400, parseFloat($('ispsc').value) || 100));
    redraw();
  };
  const setSceneLook = () => {
    sceneMakeCustom(s);
    s.crop = $('ispCrop').value;
    s.round = Math.max(0, Math.min(50, parseFloat($('ispRad').value) || 0));
    s.anim_in = $('ispAnimIn').value;
    s.anim_out = $('ispAnimOut').value;
    s.adur = Math.max(0.05, Math.min(3, parseFloat($('ispAd').value) || 0.5));
    redraw();
  };
  ['ispCrop','ispRad','ispAnimIn','ispAnimOut','ispAd'].forEach(id =>
    $(id).onchange = setSceneLook);
  if (vd) {
    const ns = $('ispNat'), nn = $('ispNatN');
    const setNat = v => {
      const n = Math.max(-60, Math.min(6, Math.round(parseFloat(v) || 0)));
      s.nat_db = n; ns.value = nn.value = n;
      applyLevels(s);                       // nghe ngay tren preview
      savePlanSoon();
    };
    ns.oninput = () => setNat(ns.value);
    nn.oninput = () => setNat(nn.value);
  }
  bindCut('isp');
  bindProps();
  alignBar();
  $('ispDup').onclick = () => dupScene(i);
}

// Ve lai MOI THU TRU hang property. Dung cho nhung o ma nguoi dung con dang
// thao tac trong chinh no — o chon mau la ca mot popover: dung lai hang
// property la vut mat popover dang mo, mat tieu diem, va go bang mau he dieu
// hanh ra khoi trang (thanh <input type=color> cu bi detach nen bang mau macOS
// con mo cung khong con noi vao dau).
const redrawKeepInsp = () => { redrawTracks(); updateBar();
                       refreshHookImg();   // lop hook tren khung xem thu cung phai doi
                       buildOverlayEls();
                       pvReset(); paintStage(PVT);
                       savePlanSoon(); };

const redraw = () => { fixMotions(); drawInspector(); redrawKeepInsp(); };

// Doi selection KHONG thay doi plan, nen khong duoc redraw() ca ban dung.
// Giu nguyen cac node <video> cua Canh chinh la dieu kien de thumbnail va
// preview khong chop/nhay moi lan bam sang B-roll, Chu, Giong hay Nhac.
function redrawSelection() {
  const mark = (sel, kind, arr, key) => document.querySelectorAll(sel).forEach(el => {
    const i = +(el.dataset[key] || 0), c = arr && arr[i];
    el.classList.toggle('on', !!c && ((SELKIND === kind && SELI === i)
                                      || inMulti(kind, c)));
  });
  document.querySelectorAll('#t-src [data-i]').forEach(el => {
    const i = +el.dataset.i, c = PLAN && PLAN[i];
    el.classList.toggle('on', !!c && ((SELKIND === 'scene' && SEL === i)
                                      || inMulti('scene', c)));
  });
  mark('#t-br [data-k]', 'broll', BR, 'k');
  mark('#t-txt [data-k]', 'text', TX, 'k');
  mark('#t-remotion [data-k]', 'remotion', remotionArr(), 'k');
  mark('#t-voice [data-k]', 'voice', VO, 'k');
  mark('#t-music [data-k]', 'music', MU, 'k');
  mark('#t-hook [data-k]', 'hook', [HK], 'k');
  // Tay nam keo cua clip dang chon phai bam theo selection, khong doi lan ve
  // lai ca track: doi clip dang chon la mot thao tac rat thuong xuyen, ve lai
  // track o do se pha va tao lai het cac <video> thumbnail.
  const markG = (trk, kind, arr) => {
    const on = i => arr[i] && ((SELKIND === kind && SELI === i)
                               || inMulti(kind, arr[i]));
    document.querySelectorAll(`${trk} .grip[data-h]`).forEach(el =>
      el.classList.toggle('selg', !!on(+el.dataset.h)));
    document.querySelectorAll(`${trk} .grip[data-t]`).forEach(el =>
      el.classList.toggle('selg', !!on(+el.dataset.t)));
  };
  markG('#t-br', 'broll', BR); markG('#t-txt', 'text', TX);
  markG('#t-voice', 'voice', VO); markG('#t-music', 'music', MU);
  markG('#t-hook', 'hook', [HK]);
  // Track Canh chinh: vach la RANH GIOI giua hai canh, nen vach i sang len khi
  // canh i hoac canh i-1 dang duoc chon.
  document.querySelectorAll('#t-src .grip[data-g]').forEach(el => {
    const g = el.dataset.g;
    const i = g === 'end' ? (PLAN || []).length : +g;
    el.classList.toggle('selg', SELKIND === 'scene'
      && (i === SEL || i - 1 === SEL));
  });
  drawInspector();
  paintStage(PVT);
}

// -------------------------------------------------- tu dong luu timeline
// _plan.json truoc day CHI duoc ghi luc render, nen tat trinh duyet giua chung
// la mat sach b-roll, the chu, cho dat clip. Gio moi lan redraw() la hen gio
// ghi lai — gop 700ms mot lan de keo chuot khong ban hang chuc request.
//
// Plan rong van phai ghi: do la trang thai nguoi dung chu dong xoa het Canh
// chinh, khong phai plan hong.
let saveTimer = null, savePend = false;

function planDoc() {
  const doc = {folder: cur, plan: PLAN, music_auto: MUAUTO, voice_db: VOICEDB,
          layers: LAYS,
          hook: hookReady()
            ? {text: HTEXT.trim(), template: HTPL, dur: HK.dur, at: HK.at}
            : null,
          nguon: NGTEXT.trim() ? {text: NGTEXT.trim(), bo: NGBO} : null,
          clips: {voice: VO, music: MU, broll: BR, text: TX}};
  if (REM) doc.remotion = REM;
  return doc;
}

function canSave() { return !!cur && Array.isArray(PLAN); }

function savePlanSoon() {
  if (!canSave() || AUTLOCK) return;
  PLAN_REV++;
  // LAST_RENDER tro toi ban xuat gan nhat, khong phai ban xuat cua timeline
  // vua sua. Giu nhan "da tao clip" o day da lam nguoi dung mo nham file cu
  // va tuong rang phan duoi timeline bi engine cat mat.
  if (LAST_RENDER) {
    setRenderOutput(null);
    setDockStatus('cần tạo lại', 'stale', 'Timeline đã đổi sau lần tạo clip gần nhất');
  }
  savePend = true;
  clearTimeout(saveTimer);
  saveTimer = setTimeout(flushPlan, 700);
}

function flushPlan() {
  clearTimeout(saveTimer);
  if (!savePend || !canSave() || AUTLOCK) return;
  savePend = false;
  commitHist();                           // chot mot buoc lich su cung nhip
  fetch('/api/plan-save', {method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(planDoc())})
    .catch(() => { savePend = true; });   // that bai thi de lan sua sau ghi lai
}

// ------------------------------------------------------------ hoan tac
// Bam theo dung nhip cua tu dong luu: het mot dot sua (700ms khong dong vao
// nua) la chot mot buoc. Nho vay keo mot clip tu dau den cuoi timeline la MOT
// buoc Ctrl+Z, khong phai sau chuc buoc theo tung frame chuot.
//
// KHONG chup trang thai chon (SEL/SELKIND/SELI): bam sang clip khac cung goi
// redraw(), tinh vao lich su thi Ctrl+Z chi nhay con tro loanh quanh chu khong
// tra lai duoc thao tac nao.
//
let UNDO = [], histLast = null;
const MAXUNDO = 80;

function tlState() {
  return {plan: PLAN, broll: BR, text: TX, voice: VO, music: MU, hook: HK,
          htext: HTEXT, htpl: HTPL, ngtext: NGTEXT, ngbo: NGBO,
          muauto: MUAUTO, voicedb: VOICEDB, remotion: REM};
}
const snap = () => JSON.stringify(tlState());

function histReset() { UNDO = []; histLast = canSave() ? snap() : null; }

let toastEl = null, toastT = null;
function toast(msg) {
  if (!toastEl) {
    toastEl = document.createElement('div');
    toastEl.className = 'toast';
    document.body.appendChild(toastEl);
  }
  toastEl.textContent = msg;
  toastEl.classList.add('on');
  clearTimeout(toastT);
  toastT = setTimeout(() => toastEl.classList.remove('on'), 1400);
}

function commitHist() {
  const now = snap();
  if (now === histLast) return;           // chi doi cho chon, khong phai sua
  if (histLast !== null) {
    UNDO.push(histLast);
    if (UNDO.length > MAXUNDO) UNDO.shift();
  }
  histLast = now;
}

function undo() {
  flushPlan();                            // dot sua dang do dang: chot lai truoc
  if (!UNDO.length) return false;
  const s = UNDO.pop();
  const d = JSON.parse(s);
  PLAN = d.plan; BR = d.broll; TX = d.text; VO = d.voice; MU = d.music;
  HK = d.hook; HTEXT = d.htext; HTPL = d.htpl;
  NGTEXT = d.ngtext || ''; NGBO = d.ngbo || NGBO;
  REM = d.remotion || null;
  MUAUTO = d.muauto;
  VOICEDB = Number.isFinite(+d.voicedb) ? +d.voicedb : 0;
  // Cho chon khong nam trong ban chup nen co the tro ra ngoai mang vua thu lai
  SEL = Math.min(SEL, Math.max(0, (PLAN || []).length - 1));
  if (OV_KINDS.has(SELKIND)) {
    const arr = ovArr(SELKIND);
    if (!arr.length) { SELKIND = 'scene'; SELI = 0; }
    else SELI = Math.min(SELI, arr.length - 1);
  }
  // Dat truoc redraw(): commitHist() cua dot luu ke tiep se thay khong doi gi
  // so voi day, nen ban vua hoan tac khong bi day nguoc lai vao stack.
  histLast = s;
  redraw();                               // redraw se hen gio ghi xuong dia
  return true;
}

// Dong tab hoac chuyen sang tab khac ma hen gio chua kip chay: ghi ngay bang
// sendBeacon. fetch thuong bi trinh duyet huy giua chung khi trang dang dong,
// sendBeacon thi duoc bao dam gui xong.
addEventListener('pagehide', () => {
  if (!savePend || !canSave()) return;
  savePend = false;
  navigator.sendBeacon('/api/plan-save',
    new Blob([JSON.stringify(planDoc())], {type: 'application/json'}));
});

// Do dai TOI DA cua mot canh. Canh VIDEO khong the dai hon phan con lai cua
// file: keo qua do thi engine buoc phai -stream_loop (xem seek_in ben
// make_tiktok), tuc canh tu phat lai tu dau — tren timeline nhin la mot canh
// lien, xuat ra moi thay no lap. Canh ANH thi khong co gioi han nao.
const maxDur = s => {
  const vd = VIDS[s.src];
  return vd ? Math.max(MIN_SEG, Math.round((vd - (s.in || 0)) * 100) / 100)
            : Infinity;
};
const capDur = (s, v) =>
  Math.round(Math.min(Math.max(MIN_SEG, v), maxDur(s)) * 100) / 100;

function setDur(i, v) {
  const s = PLAN[i];
  s.dur = capDur(s, v);
  redraw();
}

function sceneUnder(t) {
  // canh nao dang nam duoi thanh trang, va thanh trang da vao duoc bao nhieu giay
  let acc = 0;
  for (let k = 0; k < PLAN.length; k++) {
    if (t >= acc && t < acc + PLAN[k].dur) return {i: k, off: t - acc};
    acc += PLAN[k].dur;
  }
  return null;
}

// ======================================================= chon nhieu clip
// MULTI giu THAM CHIEU toi clip chu khong giu chi so: mang bi sort/splice suot
// (ovSort sau moi lan keo, splice khi cat) nen chi so lech ngay, con tham chieu
// thi khong. Chi so chi tra ra dung luc can bang indexOf().
let MULTI = [];                     // [{k, c}]

const KIND_TRK = {src: 'scene', broll: 'broll', text: 'text',
                  remotion: 'remotion', voice: 'voice', music: 'music'};

const arrOf = k => k === 'scene' ? PLAN : k === 'broll' ? BR : k === 'text' ? TX
                 : k === 'remotion' ? remotionArr()
                 : k === 'voice' ? VO : k === 'music' ? MU : null;

const selIdx = k => k === 'scene' ? SEL : SELI;

// Danh sach dang duoc thao tac: MULTI neu co, khong thi la clip dang chon.
function selItems() {
  if (MULTI.length) return MULTI.slice();
  const a = arrOf(SELKIND), c = a && a[selIdx(SELKIND)];
  return c ? [{k: SELKIND, c}] : [];
}

const inMulti = (k, c) => MULTI.some(x => x.k === k && x.c === c);

function setPrimary(k, c) {
  const a = arrOf(k); if (!a) return;
  const i = a.indexOf(c); if (i < 0) return;
  SELKIND = k;
  if (k === 'scene') SEL = i; else SELI = i;
}

// Ctrl/Cmd + bam = them/bot khoi vung chon. Tra ve true la da xu ly xong,
// nguoi goi khong duoc keo clip nua.
function hitSel(e, k, c) {
  if (!(e.metaKey || e.ctrlKey)) { MULTI = []; return false; }
  e.preventDefault(); e.stopPropagation();
  if (!MULTI.length) MULTI = selItems();     // gom ca clip dang chon vao truoc
  const n = MULTI.findIndex(x => x.k === k && x.c === c);
  if (n >= 0) MULTI.splice(n, 1); else MULTI.push({k, c});
  if (MULTI.length) setPrimary(MULTI[MULTI.length - 1].k,
                               MULTI[MULTI.length - 1].c);
  redrawSelection();
  return true;
}

// ============================================================== cat clip
// Mot ham duy nhat cho ca ba kieu cat va ca nam loai clip. Truoc day moi loai
// mot ham rieng (splitScene / splitOv / splitAudio / trimAt) — sua mot cho la
// quen ba cho.
const r2 = x => Math.round(x * 100) / 100;

// Thoi diem bat dau cua canh thu i tren timeline (canh noi tiep nhau)
const sceneStart = i => PLAN.slice(0, i).reduce((a, s) => a + s.dur, 0);

// Clip loai nao co "diem cat trong file nguon" de day theo
const hasIn = (k, c) => (k === 'scene' && !!VIDS[c.src])
                        || (k === 'broll' && !!BVIDS[c.src])
                        || k === 'voice' || k === 'music';

function cutOne(k, c, mode, cutAt=PVT) {
  const a = arrOf(k); if (!a) return false;
  const i = a.indexOf(c); if (i < 0) return false;
  const at = k === 'scene' ? sceneStart(i) : (c.at || 0);
  const off = r2(cutAt - at);
  if (off < MIN_SEG || c.dur - off < MIN_SEG) return false;
  if (k === 'music') MUAUTO = false;
  if (mode === 'tail') { c.dur = off; return true; }
  if (mode === 'head') {
    if (hasIn(k, c)) c.in = r2((c.in || 0) + off);
    if (k !== 'scene') c.at = r2(at + off);   // canh khong co 'at' rieng
    c.dur = r2(c.dur - off);
    return true;
  }
  const b = Object.assign({}, c);             // cat doi
  b.dur = r2(c.dur - off);
  if (hasIn(k, c)) b.in = r2((c.in || 0) + off);
  if (k !== 'scene') b.at = r2(at + off);
  // Nua PHAI cua mot canh vua cat khong duoc mang theo chuyen canh: chuyen
  // canh do la cua ranh gioi ben trai canh goc, va nua trai van dang giu no.
  if (k === 'scene') delete b.tr;
  if (k === 'broll' || k === 'text') { b.anim_in = 'none'; c.anim_out = 'none'; }
  c.dur = off;
  a.splice(i + 1, 0, b);
  return true;
}

// Double-click tren than clip = dua thanh trang toi dung diem con tro va cat
// doi RIENG clip do. Khong dung cutSel(): mot clip dang nam trong MULTI khong
// duoc lam ca vung chon bi cat theo cung mot moc chi vi double-click vao no.
function splitAtPointer(e, k, c, body) {
  if (!c || e.button) return;
  e.preventDefault(); e.stopPropagation();
  if (kindLock(k)) { toast('Layer đang khoá'); return; }
  const t = timeAtX(body, e.clientX);
  MULTI = [];
  setPrimary(k, c);
  if (!cutOne(k, c, 'split', t)) {
    toast('Điểm chia phải cách hai đầu clip ít nhất ' + MIN_SEG + 's.');
    redrawSelection();
    return;
  }
  setTime(t);
  redraw();
}

function cutSel(mode) {
  const items = selItems().filter(x => !kindLock(x.k));
  if (!items.length) { if (selItems().length) toast('Layer đang khoá'); return; }
  let ok = 0;
  for (const {k, c} of items) if (cutOne(k, c, mode)) ok++;
  if (!ok) {
    toast(items.length > 1
      ? 'Thanh trắng không nằm trong clip nào đang chọn.'
      : 'Thanh trắng phải nằm trong clip, cách hai đầu ít nhất '
        + MIN_SEG + 's.');
    return;
  }
  if (ok < items.length) toast(`Cắt ${ok}/${items.length} clip`);
  redraw();
}

// ============================================================ xoa clip
// File audio co the con tren dia de dung lai, nhung engine chi render nhung
// clip co trong plan. Vi vay duoc phep xoa ca clip cuoi cua track.

function delSel() {
  const items = selItems().filter(x => !kindLock(x.k));
  if (!items.length) { if (selItems().length) toast('Layer đang khoá'); return; }
  let bo = 0;
  for (const {k, c} of items) {
    const a = arrOf(k); if (!a) continue;
    const i = a.indexOf(c); if (i < 0) continue;
    a.splice(i, 1);
    if (laneKind(a)) laneCompact(a);
    bo++;
  }
  MULTI = [];
  SELKIND = 'scene';
  SEL = Math.min(SEL, Math.max(0, (PLAN || []).length - 1));
  SELI = 0;
  if (!bo) return;
  redraw();
}

// =================================================== chep / dan thuoc tinh
// Chep DANG VE cua mot clip sang clip khac cung loai: hieu ung, kieu chu, cho
// dat tren khung... KHONG chep nhung thu lam nen danh tinh cua clip do —
// nguon anh, cho dat tren timeline, do dai, lan.
const PROP_KEYS = {
  scene: ['motion', 'align', 'scale', 'crop', 'round',
          'anim_in', 'anim_out', 'adur', 'nat_db'],
  // b-roll KHONG chep x/y: cho dat cua moi tam anh phu thuoc vao chinh canh
  // no dang che, chep sang clip khac la de nham vao mat / vao chu.
  broll: ['scale', 'crop', 'round', 'anim_in', 'anim_out', 'adur', 'volume_db'],
  text:  ['anim_in', 'anim_out', 'adur'],   // + toan bo khoa kieu chu, xem duoi
};
// TEXT_DEF co ca khoa 'text' (noi dung mac dinh) — chep no sang clip khac la
// de len chu cua nguoi ta. Loc bo moi khoa lam nen DANH TINH cua clip.
// x/y nam trong day chu khong rieng b-roll: cho dat cua ca the chu lan tam
// b-roll deu phu thuoc vao chinh khung hinh no dang che, chep sang clip khac la
// de nham vao mat nguoi hoac vao chu.
// 'tr' cung nam trong day: chuyen canh thuoc ve RANH GIOI giua hai canh, khong
// phai ve mot canh. Dan no sang canh khac la de ra mot chuyen canh o cho khong
// ai dat, dung nhu cai bay cua 'text' ngay ben tren.
const NOT_PROP = new Set(['text', 'src', 'png', 'at', 'dur', 'lane', 'in',
                          'x', 'y', 'tr']);
const propKeys = k => (k === 'text'
  ? PROP_KEYS.text.concat(Object.keys((TEXTC && TEXTC.def) || {}))
  : (PROP_KEYS[k] || [])).filter(x => !NOT_PROP.has(x));

let PROPCLIP = null;                // {k, p}

// Nut Chep hien voi moi clip co thuoc tinh chep duoc. Nut Dan chi hien khi da
// chep, VA clip dang chon cung loai — dan hieu ung cua the chu vao mot canh thi
// vo nghia.
function propBtns(kind) {
  if (!propKeys(kind).length) return '';
  const dan = PROPCLIP && PROPCLIP.k === kind
    ? `<button class="sm" id="ppPaste" title="Dán thuộc tính đã chép vào clip đang chọn"
               aria-label="Dán thuộc tính">${ic('paste')}</button>`
    : '';
  return `<span class="sep"></span>
    <button class="sm" id="ppCopy" title="Chép thuộc tính (hiệu ứng / kiểu / chuyển động)"
            aria-label="Chép thuộc tính">${ic('copy')}</button>
    ${dan}`;
}

function bindProps() {
  if ($('ppCopy')) $('ppCopy').onclick = copyProps;
  if ($('ppPaste')) $('ppPaste').onclick = pasteProps;
}

function copyProps() {
  const a = arrOf(SELKIND), c = a && a[selIdx(SELKIND)];
  if (!c || !propKeys(SELKIND).length) return;
  const p = {};
  for (const key of propKeys(SELKIND)) if (c[key] != null) p[key] = c[key];
  PROPCLIP = {k: SELKIND, p};
  toast('Đã chép thuộc tính');
  drawInspector();
}

function pasteProps() {
  if (!PROPCLIP) return;
  const items = selItems().filter(x => x.k === PROPCLIP.k);
  if (!items.length) return;
  for (const {c} of items) Object.assign(c, PROPCLIP.p);
  toast(`Đã dán vào ${items.length} clip`);
  redraw();
}

// ================================================= chep / dan CA CLIP
// Khac voi chep thuoc tinh: day chep han clip, dan ra clip moi. Co che y het
// nut nhan doi (dupScene / dupOv) — chi khac la ban chep song qua nhieu lan
// dan, va dan duoc ca mot cum clip.
//
// Chi ba layer nay: canh chinh, b-roll, the chu. Giong / nhac khong dan duoc
// vi mot folder chi co mot file tieng, nhan ban chi to chong tieng len nhau.
const PASTABLE = new Set(['scene', 'broll', 'text']);
let CLIPBOARD = null;               // {k, items:[ban chep]}

function copyClips() {
  const sel = selItems().filter(x => PASTABLE.has(x.k));
  if (!sel.length) return false;
  // Mot lan chep chi lay MOT loai — quet trung ca canh lan the chu thi lay
  // loai cua clip dang chon, de "dan vao dau" khong con mo ho.
  const k = sel.some(x => x.k === SELKIND) ? SELKIND : sel[0].k;
  const items = sel.filter(x => x.k === k).map(x => Object.assign({}, x.c));
  CLIPBOARD = {k, items};
  toast(`Đã chép ${items.length} clip`);
  return true;
}

function pasteClips() {
  if (!CLIPBOARD || !curInfo) return false;
  const {k, items} = CLIPBOARD;
  if (kindLock(k)) { toast('Layer đang khoá'); return false; }
  const made = [];
  if (k === 'scene') {
    if (!PLAN) return false;
    // chen ngay sau canh dang chon, giu nguyen thu tu luc chep
    const at = SELKIND === 'scene'
      ? Math.min(SEL, PLAN.length - 1) + 1 : PLAN.length;
    // Bo 'tr': ban dan roi vao mot ranh gioi khac han cho da chep, mang theo
    // chuyen canh cu la de ra mot cai khong ai dat (cung ly do voi dupScene).
    items.forEach(c => {
      const b = Object.assign({}, c); delete b.tr; made.push(b);
    });
    PLAN.splice(at, 0, ...made);
  } else {
    const arr = ovArr(k);
    // Neo cum vao thanh trang nhung GIU NGUYEN khoang cach giua cac clip:
    // chep ba the chu cach nhau 2s roi dan ra thi van cach nhau 2s.
    const goc = Math.min(...items.map(c => c.at || 0));
    for (const c of items) {
      const b = Object.assign({}, c);
      b.at = r2(Math.max(0, PVT + ((c.at || 0) - goc)));
      b.lane = freeLaneAt(arr, b.at, b.dur);
      arr.push(b);
      made.push(b);
    }
    ovSort(k);
  }
  MULTI = made.length > 1 ? made.map(c => ({k, c})) : [];
  setPrimary(k, made[made.length - 1]);
  toast(`Đã dán ${made.length} clip`);
  redraw();
  return true;
}

// Bo ba nut cat, dung chung cho moi layer. Ca ba VE CUNG MOT hinh "][" —
// dau cat o giua clip — chi khac nhau o cho nua nao bi mo di: nua mo la nua
// se bi vut. Truoc day hai nut xen dung mot ngoac le "[" va "]", nhin ra dau
// cat thi duoc nhung khong biet ben nao con lai.
//   ] mo  + [ sang  -> bo phan truoc, giu ben phai
//   ] sang + [ sang -> cat doi, giu ca hai
//   ] sang + [ mo   -> bo phan sau, giu ben trai
//
// Ve bang SVG chu khong con bang hai ky tu "]" va "[": hai ngoac deo ke sat
// nhau, chi khac nhau o do dam cua MOT nua, nen o 32px ba nut trong gan nhu y
// het — da phai nhin that ky moi phan biet duoc. Hai khoi chu nhat co mot vach
// cat o giua thi khac nhau ngay tu hinh khoi.
const cutBtns = pre =>
  `<button class="sm cut" id="${pre}Head" aria-label="Bỏ phần trước thanh trắng"
     title="Bỏ phần TRƯỚC thanh trắng — giữ lại nửa phải">${ic('cutL')}</button>
   <button class="sm cut" id="${pre}Split" aria-label="Cắt đôi tại thanh trắng"
     title="Cắt đôi tại thanh trắng — giữ cả hai nửa">${ic('cutS')}</button>
   <button class="sm cut" id="${pre}Tail" aria-label="Bỏ phần sau thanh trắng"
     title="Bỏ phần SAU thanh trắng — giữ lại nửa trái">${ic('cutR')}</button>`;

function bindCut(pre) {
  $(pre + 'Head').onclick = () => cutSel('head');
  $(pre + 'Split').onclick = () => cutSel('split');
  $(pre + 'Tail').onclick = () => cutSel('tail');
}

// -------------------------- doi vai tro giua Canh chinh va B-roll
// Hai layer nay ban chat la mot: mot tam anh hien trong mot khoang thoi gian.
// Khac nhau o VAI TRO — canh chinh chiem ca khung va noi tiep nhau, b-roll dan
// de len tren. Keo clip sang track kia la doi han vai tro: thuoc tinh cua vai
// tro cu bo het, lay bo mac dinh cua vai tro moi.
//
//   canh -> b-roll : bo motion / align / in,  them x / y / scale / lan
//   b-roll -> canh : bo x / y / scale / lan,  them motion / align / in
//
// File cung phai chuyen cho: canh nam o goc folder, b-roll nam trong _broll/.

const timeAtX = (body, clientX) =>
  Math.max(0, (clientX - body.getBoundingClientRect().left) / PXS);

// Lan trong dau tien cua `arr` tai dung thoi diem `at`
function freeLaneAt(arr, at, dur) {
  const n = laneCount(arr);
  for (let ln = 0; ln < n; ln++)
    if (laneFree(arr, null, ln, at, dur)) return ln;
  return n;
}

async function sceneToBroll(i, at) {
  const s = PLAN[i];
  if (!s) return;
  const vd = VIDS[s.src];
  let src;
  try {
    const added = await copyBroll([cur + '/' + s.src]);
    if (!added.length) { toast('Không chuyển được sang B-roll.'); return; }
    src = added[0];
  } catch (e) { toast(e.message); return; }
  const dur = s.dur;
  PLAN.splice(i, 1);
  at = Math.round(Math.max(0, at) * 100) / 100;
  const c = {src, at, dur, lane: freeLaneAt(BR, at, dur),
             x: 50, y: 40, scale: 60, crop: '', round: 0,
             anim_in: 'fade_b2t', anim_out: 'fade', adur: 0.5};
  // Video giu nguyen diem cat cua canh — keo len B-roll la doi VAI TRO, khong
  // phai cat lai tu dau file.
  if (vd) {
    c.in = s.in || 0; c.volume_db = s.nat_db == null ? -25 : s.nat_db;
    BVIDS[src] = vd;
  }
  BR.push(c);
  ovSort('broll');
  SELKIND = 'broll'; SELI = BR.indexOf(c);
  SEL = Math.min(SEL, PLAN.length - 1);
  redraw();
}

async function brollToScene(k, at) {
  const c = BR[k];
  if (!c) return;
  let name;
  try {
    const r = await api('/api/add', {method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({folder: cur, paths: [cur + '/' + c.src]})});
    if (!(r.added || []).length) {
      toast('Không chuyển được sang cảnh chính.'); return;
    }
    name = r.added[0];
  } catch (e) { toast(e.message); return; }
  // File moi vao folder -> phai hoi lai menu chuyen dong va bien do zoom cua
  // no. CHI lay may thu do, khong dung 'scenes' cua /api/plan (do la ban tren
  // dia, se de mat sua doi dang co tren man hinh).
  curInfo = await api('/api/folder?path=' + encodeURIComponent(cur));
  const d = await api('/api/plan?path=' + encodeURIComponent(cur));
  MENUS = d.menus; ALLM = d.all; VIDS = d.vids || {}; ZOOM = d.zoom || {}; BVIDS = d.bvids || {};
  BR.splice(k, 1);
  laneCompact(BR);
  if (!PLAN) PLAN = [];
  // Chen vao dung cho tha: canh nao dang o duoi con tro, gan mep nao hon
  const hit = sceneUnder(at);
  const j = !hit ? PLAN.length
          : (hit.off < PLAN[hit.i].dur / 2 ? hit.i : hit.i + 1);
  // Cung mot le voi chieu di: video giu nguyen diem cat, va giu luon co cua
  // no — keo xuong Canh chinh la doi vai tro chu khong phai dat lai tu dau.
  PLAN.splice(j, 0, {src: name, dur: c.dur, in: c.in || 0,
                     motion: (MENUS[name] || ['still'])[0], align: 'center',
                     scale: c.scale == null ? 100 : c.scale,
                     nat_db: c.volume_db == null ? -25 : c.volume_db});
  fixMotions();
  SELKIND = 'scene'; SEL = j;
  redraw();
}

function dropScene(i) {
  // Bo han canh do — cac canh con lai giu nguyen do dai cua chung, tong ngan
  // di. Khong chia lai thoi luong cho ai ca.
  PLAN.splice(i, 1);
  fixMotions();
  SEL = Math.max(0, Math.min(i, PLAN.length - 1));
  redraw();
}

// Nhan doi canh — cung mot viec voi nut ⧉ cua b-roll/chu (dupOv), nen phai
// giong ca ba mat: chep NGUYEN clip (khong reset in/dur/align), chen ngay sau
// ban goc, va chon ban moi. Truoc day nut nay chi chep src+motion roi dat lai
// dur=4, in=0 — mang nhan "+" nen khong ai thac mac, nhung doi nhan thanh
// "nhan doi" ma van lam vay thi la noi mot dang lam mot neo.
// Tong dai video dai them, khong cat bot cua canh dang chon.
function dupScene(i) {
  const s = PLAN[i];
  if (!s) return;
  const b = Object.assign({}, s);
  // Chuyen canh la thu cua RANH GIOI, khong phai cua canh. Ban sao nam giua
  // ban goc va canh sau no, tuc mot ranh gioi hoan toan moi — mang theo `tr`
  // cu la tu dung ra mot chuyen canh khong ai dat.
  delete b.tr;
  PLAN.splice(i + 1, 0, b);
  SEL = i + 1;
  redraw();
}

// ============================================================ chuyen canh
// Mot chuyen canh nam GIUA hai canh chinh ke nhau, luu o canh BEN PHAI:
//   PLAN[i].tr = {fx: "<ten xfade>", dur: <giay>}
// Neo vao canh phai (chu khong phai mot mang rieng theo chi so ranh gioi) nen
// keo doi cho canh, cat canh, xoa canh deu khong lam lech chuyen canh sang
// ranh gioi khac.
//
// Ben engine phan chong lap cua xfade an vao phan NOI DAI cua canh trai (xem
// stitch()), nen TONG DO DAI VIDEO KHONG DOI — khong mot con so nao tren ban
// dung phai tinh lai vi co chuyen canh.

const trLbl = fx => {
  for (const g of ((TRC && TRC.groups) || []))
    for (const it of g.items) if (it.fx === fx) return it.label;
  return fx;
};
const trFam = fx => {
  for (const g of ((TRC && TRC.groups) || []))
    for (const it of g.items) if (it.fx === fx) return g.id;
  return 'other';
};
const trHas = fx => !!fx && ((TRC && TRC.groups) || []).some(
  g => g.items.some(it => it.fx === fx));
// Do dai toi da cua mot chuyen canh: khong duoc an qua 90% canh nao trong hai
// canh. Engine kep lai lan nua (scene_joins) — day chi la de UI khong bao gio
// hien mot con so ma render se lam khac.
const trCap = i => Math.min(TRMAX,
  0.9 * Math.min(PLAN[i - 1].dur, PLAN[i].dur));
const trN = () => (PLAN || []).reduce((n, s) => n + (s.tr ? 1 : 0), 0);

// Don lai sau MOI thao tac cham vao track Canh chinh. Ba viec:
//   - canh dau tien khong the co chuyen canh di vao (khong co canh nao truoc)
//   - kieu khong co trong ffmpeg cua may nay (plan cu, plan chep tay) bi bo
//   - do dai bi kep lai khi canh hai ben ngan di
function trFix() {
  if (!PLAN || !PLAN.length) { TRSEL = -1; return; }
  if (PLAN[0].tr) delete PLAN[0].tr;
  for (let i = 1; i < PLAN.length; i++) {
    const t = PLAN[i].tr;
    if (!t) continue;
    // TRC chua nap xong thi CHUA duoc loc: luc do trHas() sai het va ca
    // timeline bi don sach chuyen canh chi vi mot vong goi API con dang cho.
    if (TRC && !trHas(t.fx)) { delete PLAN[i].tr; continue; }
    const cap = trCap(i);
    if (cap < TRMIN) { delete PLAN[i].tr; continue; }
    t.dur = r2(Math.max(TRMIN, Math.min(cap, +t.dur || TRDEF)));
  }
  if (TRSEL >= PLAN.length || TRSEL < 1) TRSEL = -1;
}

// Dua thanh trang vao GIUA cua so chuyen canh. Chuyen canh gio ve thang tren
// khung xem thu chinh, ma no chi keo dai vai phan muoi giay — thanh trang dung
// ngoai cua so do thi bam xong khong thay gi doi, tuong la khong an.
// Cung nep voi ovFocus() cua b-roll / the chu.
function trFocus(i) {
  const tr = PLAN && PLAN[i] && PLAN[i].tr;
  if (!tr) return;
  // setTime() mot minh chi doi PVT va keo tieng theo — KHONG ve lai khung xem
  // thu. Duong tua chuan (seekAt) luon la setTime + tickPlayhead, thieu ve
  // sau thi thanh trang nhay vao giua chuyen canh ma khung van dung hinh cu.
  setTime(sceneStart(i) + tr.dur / 2);
  tickPlayhead();
}

function trPick(i) {
  // Tab dang an: bam suong vao vach tro lai khong lam gi, dung nhu truoc khi
  // co tinh nang nay. Khong duoc de no mo mot pane dang an — bang Thuoc tinh
  // se trong tron ma khong hieu tai sao.
  if (!TRTAB) return;
  TRSEL = (i >= 1 && PLAN && i < PLAN.length) ? i : -1;
  deckTab('trans');
  if (TRSEL >= 1) trFocus(TRSEL);
  drawTransPane();
  redrawTracks();
}

function trApply(i, fx) {
  if (layLock('src')) { toast('Layer Cảnh chính đang khoá'); return; }
  if (!PLAN || i < 1 || i >= PLAN.length) return;
  const cap = trCap(i);
  if (cap < TRMIN) {
    toast('Hai cảnh này quá ngắn để chèn chuyển cảnh');
    return;
  }
  const old = PLAN[i].tr || {};
  PLAN[i].tr = {fx, dur: r2(Math.max(TRMIN, Math.min(cap, +old.dur || TRDEF)))};
  TRSEL = i;
  toast(`${trLbl(fx)} · giữa cảnh ${i} và ${i + 1}`);
  trFocus(i);
  redraw();
  drawTransPane();
}

function trDrop(i) {
  if (!PLAN || !PLAN[i] || !PLAN[i].tr) return;
  delete PLAN[i].tr;
  redraw();
  drawTransPane();
}

function trSetDur(i, v) {
  if (!PLAN || !PLAN[i] || !PLAN[i].tr) return;
  PLAN[i].tr.dur = r2(Math.max(TRMIN, Math.min(trCap(i), +v || TRDEF)));
  trFocus(i);
  redraw();
  drawTransPane();
}

// ------------------------------------------------- tab Thuoc tinh / Chuyen canh
// Ba tab: Thuoc tinh · Chuyen canh (dang an theo TRTAB) · Element.
const DECK_TABS = [['prop', 'tabProp', 'paneProp'],
                   ['trans', 'tabTrans', 'paneTrans'],
                   ['el', 'tabEl', 'paneEl']];

function deckTab(which) {
  if (which === 'trans' && !TRTAB) which = 'prop';
  for (const [name, tab, pane] of DECK_TABS) {
    const on = name === which;
    $(tab).classList.toggle('on', on);
    $(tab).setAttribute('aria-selected', String(on));
    $(pane).classList.toggle('off', !on);
  }
  if (which === 'el') drawElementPane();
  // Co cho CSS: o dien thoai, dang mo tab nay thi moi vach cua track Canh
  // chinh deu bam duoc, khong chi vach cua canh dang chon.
  document.body.classList.toggle('txtab', which === 'trans');
}

// ---------------------------------------------------------- thu vien element
let ELDRAG = null, ELQ = '';

function drawElementPane() {
  const head = $('elhead'), list = $('ellist');
  if (!head || !list) return;
  const q = ELQ.trim().toLowerCase();
  const hit = REM_ELEMENTS.filter(e => !q
    || (e.title + ' ' + e.category + ' ' + e.slug).toLowerCase().includes(q));
  $('elcount').textContent = REM_ELEMENTS.length || '';
  // Ba nut nay la duong DUY NHAT tao clip Remotion loai anh / video / chu —
  // thu vien ben duoi chi tao clip `element`. Bo chung di thi ba loai kia con
  // trong schema ma khong co cach nao tao ra.
  const blanks = `<div class="elblanks">${
    [['image', 'img'], ['video', 'vid'], ['text', 'txt']].map(([t, icon]) =>
      `<button class="sm btnic" data-newrem="${t}"
               title="Thêm clip ${REM_TYPE_LABEL[t]} vào layer Remotion">${
        ic(icon)} ${REM_TYPE_LABEL[t]}</button>`).join('')}</div>`;
  head.innerHTML = (REM_ELEMENTS.length
    ? `<input id="elq" class="txq" placeholder="Tìm element…" value="${esc(ELQ)}"
              aria-label="Tìm element">
       <div class="fnote">Kéo một ô xuống track Remotion, hoặc bấm để thêm tại thanh trắng.</div>`
    : `<div class="fnote">Chưa có element nào. Chạy <code>npm run elements:sync</code>
         trong <code>remotion-v2/</code> để tải thư viện về.</div>`) + blanks;
  head.querySelectorAll('[data-newrem]').forEach(b => {
    b.onclick = () => addRemotionClip(remotionClip(b.dataset.newrem));
  });
  if ($('elq')) {
    $('elq').oninput = () => { ELQ = $('elq').value; drawElementPane(); };
    $('elq').onkeydown = e => e.stopPropagation();
  }
  // Nhom theo danh muc, giu dung thu tu cua thu vien.
  const groups = [];
  for (const e of hit) {
    const g = groups.find(x => x.name === e.category);
    (g || groups[groups.push({name: e.category, items: []}) - 1]).items.push(e);
  }
  list.innerHTML = groups.map(g =>
    `<div class="txgrp">${esc(g.name)}</div>
     <div class="elgrid">${g.items.map(e =>
      `<button class="eltile" draggable="true" data-el="${esc(e.slug)}"
               title="${esc(e.title)} — ${esc(e.slug)}">
         ${e.poster ? `<img src="${esc(e.poster)}" draggable="false" alt="">` : ''}
         <span>${esc(e.title)}</span></button>`).join('')}</div>`).join('')
    || (REM_ELEMENTS.length ? '<div class="fnote">Không có element nào khớp.</div>' : '');

  list.querySelectorAll('[data-el]').forEach(el => {
    const slug = el.dataset.el;
    // Bam = them tai thanh trang. Day cung la duong duy nhat tren dien thoai —
    // cham mot ngon khong sinh ra keo tha HTML5, dung bai hoc cua Chuyen canh.
    el.onclick = () => addElementClip(slug);
    el.ondragstart = e => {
      ELDRAG = slug;
      document.body.classList.add('eldrag');
      try {
        e.dataTransfer.effectAllowed = 'copy';
        e.dataTransfer.setData('text/x-remotion-element', slug);
      } catch (_) {}
    };
    el.ondragend = () => elDragEnd();
  });
}

function elDragEnd() {
  ELDRAG = null;
  document.body.classList.remove('eldrag');
  document.querySelectorAll('.trk.rem.eldrop').forEach(x => x.classList.remove('eldrop'));
  dragTag(null);
}

// Do dai mac dinh cua clip = dung do dai tac gia element khai, chu khong phai
// mot con so tron: nhieu element ke mot cau chuyen co mo dau va ket, cat ngan
// la mat doan ket.
const elemDur = meta => meta && meta.durationInFrames && meta.fps
  ? Math.round(meta.durationInFrames / meta.fps * 10) / 10 : 3;

function addElementClip(slug, at=null, lane=null) {
  const meta = remEl(slug);
  if (!meta) { toast('Không còn element này trong thư viện'); return; }
  const extra = {el: slug, dur: elemDur(meta)};
  if (at != null) extra.at = Math.max(0, Math.round(at * 100) / 100);
  if (lane != null) extra.lane = Math.max(0, lane);
  addRemotionClip(remotionClip('element', extra));
}

function elDragOver(e) {
  const trk = trkAt(e.clientX, e.clientY);
  const ok = trk && trk.classList.contains('rem') && !trk.classList.contains('laylock');
  document.querySelectorAll('.trk.rem.eldrop').forEach(x => x.classList.remove('eldrop'));
  if (ok) trk.classList.add('eldrop');
  const meta = remEl(ELDRAG);
  dragTag(ok ? `${meta ? meta.title : ELDRAG} · ${elemDur(meta).toFixed(1)}s`
             : 'Thả vào track Remotion', ok ? 'layers' : 'lock');
  // dragover khong bao gio ban mousemove nen the nhan phai tu di theo.
  const dt = $('dragtag');
  dt.style.left = (e.clientX + 14) + 'px';
  dt.style.top = (e.clientY + 16) + 'px';
}

function elDoDrop(e) {
  const slug = ELDRAG, trk = trkAt(e.clientX, e.clientY);
  elDragEnd();
  if (!slug) return;
  if (!trk || !trk.classList.contains('rem')) {
    toast('Element chỉ thả được vào track Remotion'); return;
  }
  if (layLock('remotion')) { toast('Layer Remotion đang khoá'); return; }
  const body = trk.querySelector('.body');
  const r = body.getBoundingClientRect();
  const at = Math.max(0, (e.clientX - r.left + body.parentElement.scrollLeft * 0) / PXS);
  const n = Math.max(1, laneCount(remotionArr()));
  const laneH = r.height / n;
  const lane = Math.max(0, Math.min(n, Math.floor((e.clientY - r.top) / Math.max(1, laneH))));
  addElementClip(slug, at, lane);
}

function drawTransPane() {
  const head = $('txhead'), list = $('txlist'), cnt = $('txcount');
  if (!head || !list) return;
  // Ve lai danh sach giua luc dang ro chuot thi o cu bi vut di va `mouseleave`
  // khong bao gio ban — the noi se dinh lai giua man hinh.
  if (!TRTAB) return;
  trHover(null);
  const n = trN();
  if (cnt) cnt.textContent = n ? String(n) : '';
  if (!TRC) {
    head.innerHTML = '<div class="hint">Đang nạp thư viện chuyển cảnh…</div>';
    list.innerHTML = ''; return;
  }
  const nsc = (PLAN || []).length;
  // KHONG dat ten bien nay la `cur`: `cur` la bien toan cuc giu duong dan
  // folder dang mo, che no di thi URL xem truoc tro vao mot doi tuong {fx,dur}.
  const sel = TRSEL >= 1 && PLAN[TRSEL] ? (PLAN[TRSEL].tr || null) : null;
  let h = '';
  if (nsc < 2) {
    h = `<div class="hint">Cần ít nhất <b>2 cảnh chính</b> liền nhau thì mới
         có chỗ đặt chuyển cảnh.</div>`;
  } else if (TRSEL < 1) {
    h = `<div class="hint">Kéo một ô bên dưới thả vào <b>vạch giữa hai
         cảnh</b>. Hoặc bấm vạch để chọn trước, rồi bấm một ô.</div>`;
  } else {
    const nm = sel ? trLbl(sel.fx) : 'Chưa có chuyển cảnh';
    const info = `<div class="txcur">
      <span class="nm">${esc(nm)}<span class="fx"> · cảnh ${TRSEL} → ${
        TRSEL + 1}</span></span>
      ${sel ? `<button class="sm" id="txDel" title="Bỏ chuyển cảnh này"
               aria-label="Bỏ chuyển cảnh">${ic('trash', 'sm')}</button>` : ''}
    </div>`;
    if (sel) {
      // Khong con o xem truoc rieng o day: chuyen canh ve thang tren KHUNG XEM
      // THU CHINH (xem trFrame/paintStage). Mot o nho lap lai cung mot thu chi
      // an cho cua danh sach.
      // PHAI deo du `insp compact`: moi luat cao 32px cua mot o dieu khien deu
      // treo duoi selector `#p-deck .insp.compact` — mot the <div> tran thi o
      // bi dung thanh cot, icon mot dong, so mot dong, don vi mot dong nua.
      h = info + `<div class="insp compact">${
        numCtl('clock', 'Thời lượng chuyển cảnh (giây)', 'txDur', sel.dur,
               {step: 0.05, min: TRMIN, max: r2(trCap(TRSEL)), unit: 's'})}</div>`;
    } else {
      h = info + `<div class="hint">Bấm một ô bên dưới để đặt vào vạch này.</div>`;
    }
  }
  h += `<input type="search" id="txq" placeholder="Lọc theo tên…"
          value="${esc(TRQ)}" aria-label="Lọc chuyển cảnh">`;
  head.innerHTML = h;

  const q = TRQ.trim().toLowerCase();
  const hit = it => !q || it.fx.includes(q) || it.label.toLowerCase().includes(q);
  let g = '';
  for (const grp of TRC.groups) {
    const items = grp.items.filter(hit);
    if (!items.length) continue;
    g += `<div class="txgrp">${esc(grp.label)}</div><div class="txgrid">`
      + items.map(it => `<div class="txtile${
          sel && sel.fx === it.fx ? ' on' : ''}" draggable="true"
          role="button" tabindex="0" data-fx="${esc(it.fx)}"
          title="${esc(it.label)} — xfade=${esc(it.fx)}">
        <span class="nm">${esc(it.label)}</span></div>`).join('')
      + '</div>';
  }
  list.innerHTML = g || `<div class="hint" style="padding:12px 0">
    Không có kiểu nào khớp “${esc(TRQ)}”.</div>`;

  const del = $('txDel'); if (del) del.onclick = () => trDrop(TRSEL);
  const du = $('txDur');
  if (du) du.onchange = () => trSetDur(TRSEL, du.value);
  const qi = $('txq');
  if (qi) {
    qi.oninput = () => {
      TRQ = qi.value;
      // Ve lai ca hang tieu de la mat tieu diem giua luc dang go — chi ve lai
      // phan danh sach, roi dat lai chinh chuoi loc.
      const keep = qi.selectionStart;
      drawTransPane();
      const q2 = $('txq');
      if (q2) { q2.focus(); try { q2.setSelectionRange(keep, keep); } catch (_) {} }
    };
  }
  list.querySelectorAll('.txtile').forEach(el => {
    const fx = el.dataset.fx;
    el.onmouseenter = () => trHover(el, fx);
    el.onmouseleave = () => trHover(null);
    // Bam mot o: ap vao vach dang chon. Day la duong duy nhat tren dien
    // thoai — cham mot ngon KHONG sinh ra su kien keo tha cua HTML5.
    el.onclick = () => {
      if (TRSEL < 1) { toast('Chọn vạch giữa hai cảnh trước (bấm vào vạch)'); return; }
      trApply(TRSEL, fx);
    };
    el.ondragstart = e => {
      TRDRAG = fx;
      document.body.classList.add('txdrag');
      try {
        e.dataTransfer.effectAllowed = 'copy';
        e.dataTransfer.setData('text/x-transition', fx);
      } catch (_) {}
    };
    el.ondragend = () => trDragEnd();
  });
}

// Anh dong xem truoc khi ro chuot vao mot o. DUNG MOT the noi cho ca 58 o:
// mot animation chay tai mot thoi diem (thay vi 58), va sprite chi duoc tai
// ve khi that su co nguoi nhin no.
function trHover(el, fx) {
  // Dien thoai khong co "ro chuot": mot cu cham van ban mouseenter nhung
  // KHONG bao gio ban mouseleave, nen the noi se dinh lai giua man hinh. O do
  // duong xem truoc la bam de dat luon — trFocus() dua thanh trang vao giua
  // cua so nen thay ngay tren khung xem thu chinh.
  if (el && isPhone()) return;
  let box = $('txhov');
  if (!box) {
    box = document.createElement('div');
    box.id = 'txhov';
    box.innerHTML = '<span class="txsp"></span><b></b>';
    document.body.appendChild(box);
  }
  if (!el) { box.classList.remove('on'); return; }
  const sp = box.querySelector('.txsp');
  const u = `url('/api/xfade-preview?fx=${encodeURIComponent(fx)}')`;
  // Gan lai cung mot url la trinh duyet khoi dong lai animation tu khung 0 —
  // ro chuot doc mot hang o thi cai nao cung bat dau tu dau, dung y muon.
  sp.style.backgroundImage = u;
  sp.style.animation = 'none';
  void sp.offsetWidth;                       // ep tinh lai truoc khi bat lai
  sp.style.animation = '';
  box.querySelector('b').textContent = fx;
  box.classList.add('on');
  // Dat ben TRAI cot Thuoc tinh, canh giua theo o dang ro — ben phai la mep
  // man hinh. Ghim vao trong khung nhin de o o hang cuoi khong tran xuong duoi.
  const r = el.getBoundingClientRect(), bw = box.offsetWidth, bh = box.offsetHeight;
  box.style.left = Math.max(6, r.left - bw - 10) + 'px';
  box.style.top = Math.max(6, Math.min(innerHeight - bh - 6,
                                       r.top + r.height / 2 - bh / 2)) + 'px';
}

function trDragEnd() {
  TRDRAG = null;
  document.body.classList.remove('txdrag');
  document.querySelectorAll('#t-src .grip.txhot').forEach(x =>
    x.classList.remove('txhot'));
  dragTag(null);
}

// Ranh gioi gan con tro nhat. Ca track la vung tha chu khong rieng cai vach
// 13px: keo tha ma phai nham dung mot dai hep bang con tro chuot la thao tac
// hong ngay tu thiet ke.
function trNearest(clientX) {
  const b = $('t-src');
  if (!b || !PLAN || PLAN.length < 2) return -1;
  const x = clientX - b.getBoundingClientRect().left;
  let acc = 0, best = -1, bd = Infinity;
  for (let i = 1; i < PLAN.length; i++) {
    acc += PLAN[i - 1].dur;
    const d = Math.abs(acc * PXS - x);
    if (d < bd) { bd = d; best = i; }
  }
  return best;
}

function trDragOver(e) {
  e.preventDefault();
  try { e.dataTransfer.dropEffect = 'copy'; } catch (_) {}
  const b = $('t-src');
  const inSrc = b && e.clientY >= b.getBoundingClientRect().top - 4
             && e.clientY <= b.getBoundingClientRect().bottom + 4;
  document.querySelectorAll('#t-src .grip.txhot').forEach(x =>
    x.classList.remove('txhot'));
  const i = inSrc ? trNearest(e.clientX) : -1;
  if (i >= 1) {
    const g = b.querySelector(`.grip[data-g="${i}"]`);
    if (g) g.classList.add('txhot');
    dragTag(`${trLbl(TRDRAG)} · cảnh ${i} → ${i + 1}`, 'clock');
  } else {
    dragTag('Thả vào vạch giữa hai cảnh chính', 'clock');
  }
  const dt = $('dragtag');
  if (dt) {
    dt.style.left = (e.clientX + 14) + 'px';
    dt.style.top = (e.clientY + 16) + 'px';
  }
}

function trDoDrop(e) {
  e.preventDefault();
  const fx = TRDRAG;
  const b = $('t-src');
  const r = b ? b.getBoundingClientRect() : null;
  const inSrc = r && e.clientY >= r.top - 4 && e.clientY <= r.bottom + 4;
  const i = inSrc ? trNearest(e.clientX) : -1;
  trDragEnd();
  if (!fx) return;
  if (i < 1) { toast('Thả vào vạch giữa hai cảnh chính'); return; }
  trApply(i, fx);
}

// ------------------------------------ them / cat / bo clip cua 2 layer phu
// Sap theo (lan, thoi diem) — KHONG chi theo thoi diem. Thu tu mang chinh la
// thu tu chong lop khi render (overlay sau de len overlay truoc), nen mang phai
// sap y het cach engine sap, neu khong xem thu mot dang render mot neo.
const byLaneAt = (a, b) => (laneOf(a) - laneOf(b)) || ((a.at || 0) - (b.at || 0));

function ovSort(kind) {
  const arr = ovArr(kind);
  const c = arr[SELI];
  arr.sort(byLaneAt);
  if (c) SELI = Math.max(0, arr.indexOf(c));
}

// ================================================== Chon vung voice -> chu
// Bam nut "Khớp giọng đọc" -> hai thanh chi VANG hien ra, thanh trang an di.
// Keo hai thanh de quay mot doan loi doc; chi doan do duoc phat. Bam Submit
// thi doan chu tuong ung thanh mot the chu.
//
// Chu lay tu `words` cua /api/voice-timeline — moc tung chu cua BAN VIET, nen
// the chu ra "5.000 tỷ đồng" chu khong phai "năm nghìn tỷ đồng". Nap MOT lan
// luc vao che do; keo thanh chi khong goi lai server lan nao.
let VSEL = null;      // {a, b} giay
let VTL = null;       // goi tra ve cua /api/voice-timeline

const vselOn = () => !!VSEL;

function vselText() {
  if (!VSEL || !VTL) return '';
  const {a, b} = VSEL;
  // `w.at` la moc BAT DAU cua tung chu. Mep phai phai lui mot chut: khi thanh
  // chi trung dung ranh gioi cau, `b` duoc tinh la `at + dur` (da lam tron 3
  // chu so) nen no co the lon hon moc cua chu dau cau SAU vai phan nghin
  // giay — the la cau nay lay thua mot chu cua cau kia. Do duoc: chon tron
  // mot cau ra "... lượt hành khách. Đến".
  return (VTL.words || [])
    .filter(w => w.at >= a - 0.001 && w.at < b - 0.02)
    .map(w => w.w).join(' ').trim();
}

async function vselToggle() {
  if (VSEL) { vselExit(); return; }
  if (!cur || !PLAN) return;
  if (!VTOTAL) { alert('Chưa có giọng đọc để chọn vùng.'); return; }
  const btn = $('tlfitvoice'), keep = btn.innerHTML;
  btn.disabled = true; btn.innerHTML = ic('refresh');
  try {
    VTL = await api('/api/voice-timeline', {method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({folder: cur})});
  } catch (e) {
    btn.disabled = false; btn.innerHTML = keep;
    alert('Không đọc được mốc giọng đọc:\n' + e.message);
    return;
  }
  btn.disabled = false; btn.innerHTML = keep;
  // Vung mac dinh = CAU dang nam duoi thanh trang. Mo ra la da co san mot
  // doan dung nghia de nghe thu, khong phai keo tu con so 0.
  const segs = VTL.segments || [];
  const s = segs.find(x => PVT >= x.at && PVT < x.at + x.dur) || segs[0];
  VSEL = s ? {a: s.at, b: s.at + s.dur}
           : {a: PVT, b: Math.min(VTOTAL, PVT + 4)};
  document.body.classList.add('vsel-on');
  btn.classList.add('on');
  setTime(VSEL.a);
  drawVsel();
  tickPlayhead();
}

function vselExit() {
  VSEL = null;
  document.body.classList.remove('vsel-on');
  const b = $('tlfitvoice'); if (b) b.classList.remove('on');
  const el = $('vsel'); if (el) el.style.display = 'none';
  const pv = $('vselpv'); if (pv) pv.style.display = 'none';
  syncPh();
}

// Hut ve ranh gioi CAU khi tha gan — doan loi doc gan nhu luon muon cat tron
// cau, ma go tay cho dung tung phan tram giay thi khong ai lam duoc.
const VSEL_SNAP = 0.28;
function vselSnap(t) {
  // Hut ve ranh gioi CAU truoc, roi moi den ranh gioi MENH DE (dau phay).
  // Uu tien cau vi chon tron cau la thao tac hay dung nhat, va chi moc cau
  // moi bao dam chu ra dung tron ven — xem sentence_times() ben server.
  let best = t, d = VSEL_SNAP;
  const put = x => { if (Math.abs(x - t) < d) { d = Math.abs(x - t); best = x; } };
  for (const s of (VTL && VTL.segments) || []) { put(s.at); put(s.at + s.dur); }
  if (best !== t) return best;
  for (const m of (VTL && VTL.marks) || []) put(m);
  return best;
}

let vsPvT = null;
function vselPv() {
  const pv = $('vselpv'); if (!pv) return;
  const txt = vselText();
  if (!txt) { pv.style.display = 'none'; return; }
  // Dung CHINH goi kieu mac dinh cua the chu (textStyle noi TEXT_DEF) va chu
  // dang chon — tam anh nay y het tam the chu se dung, nen cung co la CHAC
  // CHAN khop tung pixel.
  const st = textStyle({text: txt, w: 0, x: 50, y: 50});
  pv.style.display = '';
  pv.src = '/api/text-preview?j=' + encodeURIComponent(JSON.stringify(st));
}
function vselPvSoon() {
  clearTimeout(vsPvT);
  vsPvT = setTimeout(vselPv, 180);
}

function drawVsel() {
  const box = $('vsel');
  if (!box) return;
  if (!VSEL) { box.style.display = 'none'; return; }
  box.style.display = '';
  const xa = LABW + VSEL.a * PXS, xb = LABW + VSEL.b * PXS;
  const sc = $('tracks').scrollTop;
  box.style.transform = `translateY(${sc}px)`;
  $('vselband').style.left = xa + 'px';
  $('vselband').style.width = Math.max(0, xb - xa) + 'px';
  $('vsela').style.left = xa + 'px';
  $('vselb').style.left = xb + 'px';

  const txt = vselText();
  const peek = $('vselpeek');
  peek.style.left = xa + 'px';
  peek.style.top = '0px';
  peek.textContent = txt || '(không có lời đọc trong vùng này)';
  // Hien cung luc tren khung xem thu: chu trong vung chon dang mo (opacity .7),
  // dung chinh doan chu se thanh the chu. Ve bang CHINH anh text-preview nen
  // de 180ms sau khi thao tac roi moi xin anh, trong luc keo van giu anh cu.
  vselPvSoon();

  // Nut de len giua track Canh chinh — doc offsetTop THAT vi track co the
  // dang thu gon, dat cung mot con so la nut roi ra ngoai.
  const go = $('vselgo');
  const trk = document.querySelector('.trk.src');
  const top = trk ? trk.offsetTop + trk.offsetHeight / 2 : 120;
  go.style.left = ((xa + xb) / 2) + 'px';
  go.style.top = top + 'px';
  go.disabled = !txt;
  go.textContent = txt ? `Tạo thẻ chữ · ${(VSEL.b - VSEL.a).toFixed(1)}s`
                       : 'Vùng này chưa có lời đọc';
  go.title = txt || '';
}

function vselDrag(e) {
  if (!VSEL) return;
  e.preventDefault(); e.stopPropagation();
  const which = e.currentTarget.dataset.e;
  const el = e.currentTarget;
  const b = document.querySelector('.trk.rul .body');
  if (!b) return;
  const r = b.getBoundingClientRect();
  el.classList.add('grab');
  const MIN = 0.25;
  const move = ev => {
    let t = vselSnap(Math.max(0, Math.min(VTOTAL, (ev.clientX - r.left) / PXS)));
    if (which === 'a') VSEL.a = Math.min(t, VSEL.b - MIN);
    else VSEL.b = Math.max(t, VSEL.a + MIN);
    VSEL.a = Math.max(0, VSEL.a);
    VSEL.b = Math.min(VTOTAL, VSEL.b);
    setTime(which === 'a' ? VSEL.a : VSEL.b);
    drawVsel();
    tickPlayhead();
  };
  const up = () => {
    document.removeEventListener('mousemove', move);
    document.removeEventListener('mouseup', up);
    el.classList.remove('grab');
    setTime(VSEL.a);          // ve dau vung de bam Phat la nghe tu dau
    tickPlayhead();
  };
  document.addEventListener('mousemove', move);
  document.addEventListener('mouseup', up);
}

function vselSubmit() {
  if (!VSEL) return;
  const txt = vselText();
  if (!txt) return;
  if (!TEXTC || !TEXTC.ready) {
    alert('Không vẽ được chữ:\n' + ((TEXTC && TEXTC.why) || 'chưa đọc được cấu hình'));
    return;
  }
  const dur = Math.max(0.6, VSEL.b - VSEL.a);
  TX.push(Object.assign(
    {text: txt, dur, w: 0, anim_in: 'rise', anim_out: 'fade', adur: 0.5},
    freeSlotAt(TX, dur, VSEL.a)));
  ovSort('text');
  SELKIND = 'text'; SELI = TX.length - 1;
  vselExit();
  redraw();
  toast(`Đã tạo thẻ chữ ${dur.toFixed(1)}s — sửa nội dung ở bảng Thuộc tính.`);
}

// ======================================================= Goi y bien tap
// Bam nut bong den -> server doc voice.wav + lời đọc, tra ve nhung cum so
// dang nhan manh KEM giay no duoc doc. Hien thanh clip MO tren track Chu;
// bam vao de duyet; Submit moi bien thanh the chu that.
//
// Khong co gi chay ngam: khong bam thi khong mot request nao duoc goi, va
// _plan.json khong bi dung toi cho toi luc Submit.
let HINTS = null;          // {sig, hints:[{id,kind,text,at,dur,state}], found}
let HINTASK = 0;           // so doan AI danh dau ma CHUA phan tich lan nao

const HINT_KIND = {ai: 'AI đánh dấu', tien: 'số tiền', tile: 'tỉ lệ',
                   thongso: 'thông số', soluong: 'số lượng'};

// Cua so ma clip goi y se duoc dat: som hon giay doc mot chut de hieu ung vao
// kip chay xong dung luc con so duoc doc len. HINT_DUR chi con la muc du phong
// cho goi y bat bang regex — doan AI danh dau mang `dur` rieng, dai dung bang
// luc no duoc doc len (xem mark_hints() ben server).
const HINT_LEAD = 0.4, HINT_DUR = 2.6;

// Mo mot folder len thi HOI, khong tu phan tich: mot lan `peek` chi doc file,
// khong luot ffmpeg nao. Da phan tich roi thi ghost hien lai ngay.
async function peekHints() {
  HINTS = null; HINTASK = 0; hintClose();
  if (!cur || !curInfo || !curInfo.voice || !curInfo.marks) return;
  const at = cur;
  try {
    const j = await api('/api/hints', {method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({folder: cur, peek: true})});
    if (at !== cur) return;          // doi folder giua chung
    if (j.hints && j.hints.length) HINTS = j;
    else if (j.need) HINTASK = j.marks || 0;
    redrawTracks();
  } catch (e) { /* khong co goi y thi thoi, khong lam phien */ }
}

function hintClose() {
  const p = $('hintpop');
  if (p) p.remove();
}

async function runHints(force) {
  if (!cur) return;
  const b = $('tlhint');
  b.disabled = true;
  const keep = b.innerHTML;
  b.innerHTML = ic('refresh');
  try {
    HINTS = await api('/api/hints', {method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({folder: cur, force: !!force})});
    HINTASK = 0;
    if (!HINTS.hints.length)
      toast('Không tìm thấy đoạn nào đáng nhấn trong lời đọc.');
    redrawTracks();
  } catch (e) {
    HINTS = null;
    alert('Không phân tích được:\n' + e.message);
  }
  b.disabled = false; b.innerHTML = keep;
}

// Ghost ve SAU drawOvTrack() trong cung mot frame — ham do ghi de innerHTML
// nen thu them truoc se bi vut ngay frame ke tiep (cung bay voi .lanesep).
function drawHintGhosts() {
  if (!HINTS || !HINTS.hints.length) return;
  const b = $('t-txt');
  if (!b) return;
  HINTS.hints.forEach(h => {
    if (h.state === 'done') return;
    const g = document.createElement('div');
    g.className = 'hintg' + (h.state === 'ok' ? ' ok'
                           : h.state === 'no' ? ' no' : '');
    g.style.left = (h.at * PXS) + 'px';
    g.title = `${HINT_KIND[h.kind] || h.kind} · đọc ở giây ${h.at.toFixed(1)}`
            + ` · thẻ dài ${(h.dur || HINT_DUR).toFixed(1)}s — bấm để duyệt`;
    g.innerHTML = `<i>${h.state === 'ok' ? '✓' : h.state === 'no' ? '✕' : '?'}</i>`
                + `<span>${esc(h.text)}</span>`;
    g.onmousedown = e => { e.stopPropagation(); };   // dung de bandDrag quet
    g.onclick = e => { e.stopPropagation(); openHintCard(h, g); };
    b.appendChild(g);
  });
  stackGhosts(b);
}

// Ghost xep NHIEU HANG khi dung nhau. Be ngang mot ghost phu thuoc do dai chu
// va muc zoom, khong phai so giay — nen phai do offsetWidth THAT sau khi da
// gan vao DOM, khong tinh truoc duoc.
//
// Khong xep hang thi phai giu gian cach rong de chung khong che nhau, ma lam
// vay la vut mat goi y: do duoc tren mot bai 17s co 8 ung vien — gian cach 4s
// chi con 4, 2s con 6. Xep hang cho phep ha xuong 1s va giu du ca 8.
function stackGhosts(box) {
  const gs = [...box.querySelectorAll('.hintg')];
  if (gs.length < 2) return;
  const H = 17, rows = [];                    // rows[i] = mep phai cua hang i
  const maxRow = Math.max(0, Math.floor(box.offsetHeight / H) - 1);
  gs.forEach(g => {
    const L = parseFloat(g.style.left) || 0, R = L + g.offsetWidth + 4;
    let r = rows.findIndex(x => x <= L);
    if (r < 0) { r = rows.length; }
    if (r > maxRow) r = maxRow;               // het cho thi chap nhan de nhau
    rows[r] = R;
    g.style.top = (1 + r * H) + 'px';
  });
}

function openHintCard(h, anchor) {
  hintClose();
  const p = document.createElement('div');
  p.id = 'hintpop';
  p.className = 'hintpop';
  p.innerHTML = `<div class="hk">${esc(HINT_KIND[h.kind] || h.kind)}</div>
    <div class="ht">${esc(h.text)}</div>
    <div class="hs">đọc ở giây ${h.at.toFixed(1)} · thẻ dài ${(h.dur || HINT_DUR).toFixed(1)}s</div>
    <div class="hb">
      <button class="y" id="hy">${h.state === 'ok' ? '✓ đã nhận' : '✓ Nhận'}</button>
      <button class="n" id="hn">✕ Bỏ</button>
    </div>`;
  document.body.appendChild(p);
  const r = anchor.getBoundingClientRect();
  // Lat len tren khi duoi het cho, va ghim trong be ngang man hinh.
  const top = r.bottom + 8 + p.offsetHeight > innerHeight
            ? r.top - p.offsetHeight - 8 : r.bottom + 8;
  p.style.left = Math.max(8, Math.min(innerWidth - p.offsetWidth - 8,
                                      r.left - 10)) + 'px';
  p.style.top = Math.max(8, top) + 'px';
  const set = s => { h.state = s; hintClose(); saveHintState(); redrawTracks(); };
  $('hy').onclick = () => set(h.state === 'ok' ? 'pending' : 'ok');
  $('hn').onclick = () => set('no');
  // Bam ra ngoai thi dong — khac popup lon, o day khong co gi de mat.
  setTimeout(() => document.addEventListener('mousedown', function off(e) {
    if (!e.target.closest('#hintpop')) { hintClose(); document.removeEventListener('mousedown', off); }
  }), 0);
}

function drawHintBar() {
  const bar = $('hintbar');
  if (!bar) return;
  const hs = (HINTS && HINTS.hints) || [];
  const live = hs.filter(h => h.state !== 'done');
  // Chua phan tich lan nao ma loi doc co doan AI danh dau: hoi truoc, khong
  // tu chay — mot lan phan tich la mot luot ffmpeg tren voice.wav.
  if (!live.length && HINTASK) {
    bar.style.display = '';
    bar.innerHTML =
      `<span>Lời đọc có <b style="color:#8ff0b5">${HINTASK} đoạn</b> AI đánh dấu
         — đưa lên timeline để duyệt?</span>
       <span class="sp"></span>
       <button id="hbskip">Để sau</button>
       <button class="go" id="hbshow">Hiện ${HINTASK} đoạn</button>`;
    $('hbskip').onclick = () => { HINTASK = 0; redrawTracks(); };
    $('hbshow').onclick = () => runHints(false);
    return;
  }
  if (!live.length) { bar.style.display = 'none'; return; }
  const ok = live.filter(h => h.state === 'ok').length;
  const wait = live.filter(h => h.state === 'pending').length;
  bar.style.display = '';
  bar.innerHTML =
    `<span>${live.length} gợi ý${wait ? ` · ${wait} chưa duyệt` : ''}${
       ok ? ` · <b style="color:#8ff0b5">${ok} đã nhận</b>` : ''}</span>
     <span class="sp"></span>
     <button id="hbred">Phân tích lại</button>
     <button id="hbclose">Ẩn</button>
     ${ok ? `<button class="go" id="hbgo">Thêm ${ok} thẻ chữ</button>` : ''}`;
  $('hbred').onclick = () => runHints(true);
  $('hbclose').onclick = () => { HINTS = null; HINTASK = 0; hintClose(); redrawTracks(); };
  if (ok) $('hbgo').onclick = submitHints;
}

function saveHintState() {
  if (!HINTS) return;
  const states = {};
  HINTS.hints.forEach(h => { states[h.id] = h.state; });
  api('/api/hints-state', {method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({folder: cur, states})}).catch(() => {});
}

// Submit: bien moi goi y da nhan thanh the chu that. Gom mot lan chu khong
// ghi tung cai — mot buoc Ctrl+Z duy nhat, va mot lan savePlanSoon().
function submitHints() {
  if (!HINTS) return;
  const take = HINTS.hints.filter(h => h.state === 'ok');
  if (!take.length) return;
  if (!TEXTC || !TEXTC.ready) {
    alert('Không vẽ được chữ:\n' + ((TEXTC && TEXTC.why) || 'chưa đọc được cấu hình'));
    return;
  }
  take.forEach(h => {
    // Dat som hon HINT_LEAD giay: hieu ung vao mat ~adur de chay xong, de
    // dung `at` thi con so da doc qua roi the moi hien du.
    const at = Math.max(0, h.at - HINT_LEAD);
    // Doan AI danh dau mang `dur` rieng — dai dung bang luc no duoc doc len.
    // Goi y bat bang regex la mot cum so ngan, van dung HINT_DUR co dinh.
    const d = h.dur || HINT_DUR;
    TX.push(Object.assign(
      {text: h.text, dur: d, w: 0,
       anim_in: 'rise', anim_out: 'fade', adur: 0.5},
      freeSlotAt(TX, d, at)));
    h.state = 'done';
  });
  ovSort('text');
  saveHintState();
  SELKIND = 'text'; SELI = TX.length - 1;
  redraw();
  toast(`Đã thêm ${take.length} thẻ chữ — kéo lại vị trí nếu cần.`);
}

function addText() {
  if (!curInfo) return;
  if (!TEXTC || !TEXTC.ready) {
    alert('Không vẽ được chữ:\n' + ((TEXTC && TEXTC.why) || 'chưa đọc được cấu hình'));
    return;
  }
  // w: 0 = be ngang o wrap TU DONG — om sat do dai chu. Nho vay khung chon
  // vua bang chu ngay tu luc them, va keo hai tay nam vao la chu xuong dong
  // ngay chu khong phai keo qua mot khoang trong vo hinh truoc. The chu cu
  // (da luu w = 84) giu nguyen bo cuc dang co.
  TX.push(Object.assign({text: 'Chữ mới', dur: 3, w: 0,
           anim_in: 'rise', anim_out: 'fade', adur: 0.5}, freeSlot(TX, 3)));
  ovSort('text');
  SELKIND = 'text'; SELI = TX.length - 1;
  redraw();
  const el = $('txBody'); if (el) { el.focus(); el.select(); }
}

async function copyBroll(paths) {
  const r = await api('/api/broll-add', {method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({folder: cur, paths})});
  Object.assign(BVIDS, r.dur || {});   // file nao la video thi co do dai o day
  return r.added || [];
}

// Mot cho duy nhat dat mac dinh cho clip b-roll moi. Ba duong them b-roll
// (nhan track, keo tu Finder, keo tu track Canh chinh) deu phai ra cung mot
// bo khoa — thieu 'crop'/'round' o mot duong thi clip do khong co thuoc tinh
// de chinh, ma loi chi lo ra luc nguoi dung bam vao no.
function mkBroll(src, dur) {
  const c = Object.assign({
    src, dur, x: 50, y: 40, scale: 60, crop: '', round: 0,
    anim_in: 'fade_b2t', anim_out: 'fade', adur: 0.5}, freeSlot(BR, dur));
  if (BVIDS[src]) { c.in = 0; c.volume_db = -25; }
  return c;
}

// Do dai mac dinh: anh 3s, video thi het clip nhung khong qua 6s — dat mot
// video 2 phut thanh mot tam b-roll 3 giay roi bat nguoi dung keo dai la thua.
const brollDur = src => BVIDS[src]
  ? Math.max(0.6, Math.min(6, BVIDS[src])) : 3;

function addBroll() {
  if (!cur) return;
  openBrowser({title: 'Chọn ảnh / video B-roll', kinds: 'img,vid', multi: true,
    start: lastBrowse || cur,
    onPick: async paths => {
      closeModal();
      try {
        const added = await copyBroll(paths);
        if (!added.length) { alert('Không thêm được file nào.'); return; }
        added.forEach(src => BR.push(mkBroll(src, brollDur(src))));
        ovSort('broll');
        SELKIND = 'broll'; SELI = BR.length - 1;
        redraw();
      } catch (e) { alert(e.message); }
    }});
}

function dropOv(kind) {
  const arr = ovArr(kind);
  arr.splice(SELI, 1);
  laneCompact(arr);              // bo clip cuoi cua mot lan -> don lan rong
  SELI = Math.max(0, SELI - 1);
  if (!arr.length) SELKIND = 'scene';
  redraw();
}

function dupOv(kind) {
  const arr = ovArr(kind), c = arr[SELI];
  if (!c) return;
  const b = Object.assign({}, c, freeSlot(arr, c.dur));
  arr.push(b);
  ovSort(kind);
  SELI = arr.indexOf(b);
  redraw();
}

// ============================================================ tach nen b-roll
// Server dua anh qua Vision cua macOS roi ghi ra `_broll/<ten>-tachnen.png`.
// File GOC nam nguyen ben canh, va clip nho lai ten no o `cut_of` — nen "Trả
// nền gốc" chi la doi lai `src`, khong phai dung mot bo phuc hoi nao ca.
//
// Nhan dien "clip nay dang dung ban da tach" bang chinh TEN FILE chu khong bang
// `cut_of`: ten file la thu co that tren dia, con `cut_of` la mot khoa trong
// plan — plan cu, plan chep tay hay clip nhan doi deu co the thieu no.
const CUT_SUF = '-tachnen';       // phai trung CUTOUT_SUF ben server
const isCutout = src => String(src || '').toLowerCase().endsWith(CUT_SUF + '.png');

function cutoutBtn(c) {
  const cut = isCutout(c.src);
  const why = CUTOUT.why || 'không dùng được trên máy này';
  return `<button class="sm stylebtn wide btnic" id="ovCut"
      ${cut || CUTOUT.ready ? '' : 'disabled'}
      title="${esc(cut ? 'Trả clip về ảnh gốc, có lại nền phía sau'
                       : CUTOUT.ready
                         ? 'Tách nền: giữ chủ thể, bỏ hẳn phần nền phía sau'
                         : 'Không tách nền được — ' + why)}"
      >${ic('cutout')} ${cut ? 'Trả nền gốc' : 'Tách nền'}</button>`;
}

// Chay cho CA vung chon, dung nep cua cat / xoa / dan thuoc tinh: selItems()
// tra ve MULTI neu co, khong thi clip dang chon.
function cutBrollSel() {
  return selItems().filter(x => x.k === 'broll' && !BVIDS[x.c.src]);
}

async function cutoutSel() {
  if (!CUTOUT.ready) { toast('Không tách nền được — ' + CUTOUT.why); return; }
  const items = cutBrollSel().filter(x => !isCutout(x.c.src));
  if (!items.length) { toast('Chọn một clip B-roll là ảnh đã'); return; }
  const btn = $('ovCut');
  if (btn) { btn.disabled = true; btn.textContent = 'đang tách nền…'; }
  let ok = 0; const errs = [];
  for (const {c} of items) {
    try {
      const r = await api('/api/cutout', {method: 'POST',
        body: JSON.stringify({folder: cur, name: c.src})});
      c.cut_of = c.src;
      c.src = r.name;
      // Bo goc di qua alphamerge -> ghi de kenh alpha -> nen cu hien lai. O do
      // da bi an khoi bang, dat ve 0 de plan cu khong con giu mot so thua.
      c.round = 0;
      ok++;
    } catch (e) { errs.push(base(c.src) + ': ' + e.message); }
  }
  redraw();
  toast(errs.length
    ? (ok ? `Tách nền ${ok} ảnh · ` : '') + errs[0]
    : `Đã tách nền ${ok} ảnh`);
}

function uncutSel() {
  const items = cutBrollSel().filter(x => isCutout(x.c.src) && x.c.cut_of);
  if (!items.length) {
    toast('Không biết ảnh gốc của clip này — bỏ clip rồi thêm lại từ nhãn B-roll');
    return;
  }
  items.forEach(({c}) => { c.src = c.cut_of; delete c.cut_of; });
  redraw();
  toast(`Đã trả ${items.length} ảnh về bản có nền`);
}

function swapBrollImg() {
  const c = BR[SELI];
  if (!c) return;
  openBrowser({title: 'Đổi ảnh B-roll', kinds: 'img', multi: false,
    start: lastBrowse || cur,
    onPick: async paths => {
      closeModal();
      try {
        const added = await copyBroll(paths);
        if (added.length) { c.src = added[0]; redraw(); }
      } catch (e) { alert(e.message); }
    }});
}

// Kieu chu day du. Nhung o nay it dung nen day sang popup, giu hang property
// cua layer text cao bang cac track khac.
const WEIGHTS = ['Thin','ExtraLight','Light','Regular','Medium','SemiBold',
                 'Bold','ExtraBold','Black'];
const hex2 = n => Math.round(Math.max(0, Math.min(255, n))).toString(16)
                  .padStart(2, '0');

// ----------------------------------------------------------- o chon mau
// Bang mau chon theo cai hay dung cho chu tren video tin: trang / den / xam
// de doc tren moi nen, roi tam mau noi bat de nhan chu quan trong.
const SWATCH = ['#ffffff', '#000000', '#e9edf2', '#9aa4ae', '#111820',
                '#ffd400', '#ff9800',
                '#ff3b2f', '#e91e8c', '#8e5cff', '#2f7cff', '#00c2d1',
                '#22c55e', '#8b5a2b'];

// Nhan '#abc', 'abc', '#AABBCC', ' aabbcc ' — tra ve '#aabbcc' hoac null.
function normHex(v) {
  let t = String(v || '').trim().replace(/^#/, '');
  if (/^[0-9a-f]{3}$/i.test(t)) t = t.split('').map(c => c + c).join('');
  return /^[0-9a-f]{6}$/i.test(t) ? '#' + t.toLowerCase() : null;
}

// full = false: tren hang property chi hien mot cham mau, nhung bam vao se mo
// popover noi bo co bang mau + Hex. Dung popover tuyet doi de khong day cac o
// hieu ung ben canh tran khoi hang. O type=color ben trong van mo picker macOS
// khi can tia mau ky hon.
function colorField(id, val, full = true) {
  const v = normHex(val) || '#ffffff';
  if (!full) return `<div class="cfmini">
    <button type="button" class="cfdot" style="--c:${v}"
            title="Chọn màu"><i></i></button>
    <div class="cfpop"><div class="cfrow">
      <input id="${id}" type="color" value="${v}" title="Bảng màu hệ thống">
      <input id="${id}_x" class="cfhex" spellcheck="false" maxlength="7"
             placeholder="#f0f0f0" value="${v}"></div>
      <div class="cfsw">${SWATCH.map(h =>
        `<i data-sw="${id}" data-h="${h}" style="background:${h}" title="${h}"></i>`
        ).join('')}</div></div></div>`;
  return `<div class="cf">
    <div class="cfrow">
      <input id="${id}" type="color" value="${v}">
      <input id="${id}_x" class="cfhex" spellcheck="false" maxlength="7"
             placeholder="#f0f0f0" value="${v}"></div>
    <div class="cfsw">${SWATCH.map(h =>
      `<i data-sw="${id}" data-h="${h}" style="background:${h}" title="${h}"></i>`
      ).join('')}</div></div>`;
}

// Popover dung position:fixed nen phai tu dat toa do. Do ngay luc no vua hien
// (focusin chay sau khi tieu diem da vao, :focus-within da an) va lat len tren
// neu duoi khong con cho.
function placePop(mini) {
  const dot = mini.querySelector('.cfdot'), pop = mini.querySelector('.cfpop');
  if (!dot || !pop) return;
  // Popover an/hien theo :focus-within. Bam chuot that vao mot o mau se lam
  // NUT mat tieu diem ngay o mousedown -> popover bien mat giua chung -> den
  // luc mouseup thi duoi con tro khong con la o mau nua, cu bam roi xuong thu
  // nam duoi. Chan mousedown lai la tieu diem o nguyen tren nut.
  // Rieng cac o NHAP thi phai de yen: chung can tieu diem that de go, va
  // chung cung nam trong .cfmini nen :focus-within van dung.
  pop.addEventListener('mousedown', e => {
    if (!e.target.closest('input')) e.preventDefault();
  });
  const put = () => {
    const r = dot.getBoundingClientRect();
    const w = pop.offsetWidth || 250, h = pop.offsetHeight || 130;
    pop.style.left = Math.max(8, Math.min(r.left, innerWidth - w - 8)) + 'px';
    pop.style.top = (r.bottom + 4 + h <= innerHeight
                     ? r.bottom + 4 : Math.max(8, r.top - 4 - h)) + 'px';
  };
  mini.addEventListener('focusin', put);
  // cuon trang / cuon timeline khi dang mo -> bam theo cham mau
  addEventListener('scroll', () => {
    if (mini.isConnected && mini.matches(':focus-within')) put();
  }, true);
}

// Noi ba duong vao lai. Phai goi SAU moi vong bind chung cua popup, neu khong
// vong do ghi de mat onchange cua o hex.
function bindColor(id, onSet) {
  const pick = $(id), hex = $(id + '_x');
  if (!pick) return;
  const mini = pick.closest('.cfmini');
  if (mini) placePop(mini);
  const put = (v, from) => {
    if (from !== 'pick') pick.value = v;
    if (hex && from !== 'hex') hex.value = v;
    if (mini) mini.querySelector('.cfdot').style.setProperty('--c', v);
    // Dang go trong o hex ma onSet() goi redraw() thi ca hang property bi dung
    // lai — the dang go bi vut di, go duoc mot ky tu la mat tieu diem. Bat lai
    // tieu diem tren the MOI (drawOvInspector goi lai bindColor nen the moi da
    // co day du handler).
    const dangGo = from === 'hex' && document.activeElement === hex;
    if (onSet) onSet();
    if (!dangGo) return;
    const el = $(id + '_x');
    if (el && el !== hex) {
      el.value = v;
      el.focus();
      el.setSelectionRange(v.length, v.length);
    }
  };
  pick.oninput = pick.onchange = () => put(pick.value, 'pick');
  if (!hex) return;
  // oninput de dan xong la thay ngay; go do dang chua thanh ma thi bo qua
  hex.oninput = hex.onchange = () => {
    const v = normHex(hex.value);
    if (v) put(v, 'hex');
  };
  hex.onblur = () => { hex.value = pick.value; };   // go do dang -> tra ve that
  document.querySelectorAll(`[data-sw="${id}"]`).forEach(el => {
    el.onclick = () => put(el.dataset.h, 'sw');
  });
}

function openTextStyle() {
  const c = TX[SELI];
  if (!c) return;
  const s = textStyle(c);
  const fonts = ((TEXTC && TEXTC.fonts) || [s.font]);
  const sel = (id, list, val) => `<select id="${id}">${list.map(o =>
    `<option value="${esc(o)}" ${o === val ? 'selected' : ''}>${esc(o)}</option>`
    ).join('')}</select>`;
  const bx = String(s.box || '');
  const num = (id, label, val, step, mn, mx) =>
    `<div style="flex:1 1 92px"><label>${label}</label>
       <input id="${id}" type="number" step="${step}" min="${mn}" max="${mx}"
              value="${val}"></div>`;
  openModal('Kiểu chữ',
    `<div class="row" style="align-items:flex-start">
       <div style="flex:none"><div style="width:118px;aspect-ratio:1080/1920;
         border:1px solid var(--line2);border-radius:6px;overflow:hidden;
         background:#1b2129 repeating-conic-gradient(#2a323c 0 25%,transparent 0 50%) 0/16px 16px">
         <img id="tsPrev" style="width:100%;height:100%"></div></div>
       <div style="flex:1;min-width:260px">
         <div class="row">
           <div style="flex:2 1 150px"><label>Font</label>${sel('tsFont', fonts, s.font)}</div>
           <div style="flex:1 1 120px"><label>Độ đậm</label>${sel('tsW', WEIGHTS, s.weight)}</div>
           <div style="flex:1 1 110px"><label>Căn dòng</label>
             ${sel('tsAl', ['left','center','right'], s.align)}</div>
         </div>
         <div class="row" style="margin-top:9px">
           ${num('tsX', 'Ngang (%)', s.x, 1, 0, 100)}
           ${num('tsY', 'Dọc (%)', s.y, 1, 0, 100)}
           ${num('tsWi', 'Bề ngang (%) — 0 = tự ôm chữ', s.w, 2, 0, 100)}
           ${num('tsLh', 'Giãn dòng', s.line, 0.05, 0.8, 3)}
         </div>
         <div class="row" style="margin-top:9px">
           ${num('tsSt', 'Viền chữ (px)', s.stroke, 1, 0, 30)}
           <div style="flex:1 1 168px"><label>Màu viền</label>
             ${colorField('tsSc', String(s.scolor).slice(0, 7))}</div>
           ${num('tsSh', 'Đổ bóng (px)', s.shadow, 1, 0, 40)}
           <div style="flex:1 1 120px"><label>&nbsp;</label>
             <label style="display:flex;gap:7px;align-items:center;height:34px;
                    text-transform:none;letter-spacing:0;font-size:13px">
               <input type="checkbox" id="tsUp" style="width:auto"
                      ${s.upper ? 'checked' : ''}> IN HOA</label></div>
         </div>
         <div class="row" style="margin-top:9px">
           <div style="flex:1 1 130px"><label>&nbsp;</label>
             <label style="display:flex;gap:7px;align-items:center;height:34px;
                    text-transform:none;letter-spacing:0;font-size:13px">
               <input type="checkbox" id="tsBg" style="width:auto"
                      ${bx ? 'checked' : ''}> Nền sau chữ</label></div>
           <div style="flex:1 1 168px"><label>Màu nền</label>
             ${colorField('tsBc', bx ? bx.slice(0, 7) : '#000000')}</div>
           ${num('tsBo', 'Độ đục (%)', bx.length >= 9
                 ? Math.round(parseInt(bx.slice(7, 9), 16) / 2.55) : 65, 5, 0, 100)}
           ${num('tsBp', 'Đệm (px)', s.bpad, 2, 0, 120)}
           ${num('tsBr', 'Bo góc (px)', s.bround, 2, 0, 120)}
         </div>
         <div class="hint" id="tsState" style="margin-top:9px"></div>
       </div></div>`,
    `<span class="sp"></span><button onclick="closeModal()">Đóng</button>`);

  const collect = () => ({
    font: $('tsFont').value, weight: $('tsW').value, align: $('tsAl').value,
    x: parseFloat($('tsX').value), y: parseFloat($('tsY').value),
    w: parseFloat($('tsWi').value), line: parseFloat($('tsLh').value),
    stroke: parseFloat($('tsSt').value), scolor: $('tsSc').value,
    shadow: parseFloat($('tsSh').value), upper: $('tsUp').checked,
    box: $('tsBg').checked
      ? $('tsBc').value + hex2(parseFloat($('tsBo').value) * 2.55) : '',
    bpad: parseFloat($('tsBp').value), bround: parseFloat($('tsBr').value)});

  let tm = null;
  const apply = () => {
    Object.assign(c, collect());
    $('tsState').textContent = 'đang vẽ...';
    const u = textURL(c);
    const im = new Image();
    im.onload = () => { $('tsPrev').src = u; $('tsState').textContent = 'xem trước'; };
    im.onerror = () => { $('tsState').textContent = 'lỗi vẽ chữ'; };
    im.src = u;
    redraw();                      // ap dung ngay, khong doi bam nut
  };
  $('modalroot').querySelectorAll('input,select').forEach(el => {
    el.onchange = apply;
    if (el.type === 'number') el.oninput = () => { clearTimeout(tm);
                                                   tm = setTimeout(apply, 300); };
  });
  bindColor('tsSc', apply);            // sau vong tren, xem chu thich bindColor
  bindColor('tsBc', apply);
  apply();
}

// ==================================================================== popups
function openHook() {
  if (!HOOK || !HOOK.ready) { alert('Không tạo được hook:\n' + (HOOK ? HOOK.why : '')); return; }
  const opts = HOOK.templates.map(t =>
    `<option value="${esc(t.id)}" ${t.id === HTPL ? 'selected' : ''}>${esc(t.label)}</option>`).join('');
  openModal('Ảnh hook 5 giây',
    `<div class="row">
       <div style="flex:none"><div class="hookwrap" style="width:118px;aspect-ratio:1080/1920;
         border:1px solid var(--line2);border-radius:6px;overflow:hidden;background:#000">
         <img id="hkprev" style="width:100%;height:100%"></div></div>
       <div style="flex:1">
         <label>Chữ trên hook</label>
         <textarea id="hktext" style="min-height:104px">${esc(HTEXT)}</textarea>
         <div style="margin-top:10px"><label>Mẫu hook</label>
           <select id="hktpl">${opts}</select></div>
         <div class="hint" id="hkstate" style="margin-top:8px"></div>
       </div></div>`,
    `<span class="sp"></span><button onclick="closeModal()">Huỷ</button>
     <button class="go" id="hkok">Áp dụng</button>`);
  const draw = () => {
    const t = $('hktext').value.trim();
    if (!t) { $('hkstate').textContent = 'chưa có chữ'; return; }
    $('hkstate').textContent = 'đang vẽ...';
    const u = '/api/hook-preview?text=' + encodeURIComponent(t)
            + '&template=' + encodeURIComponent($('hktpl').value);
    const im = new Image();
    im.onload = () => { $('hkprev').src = u; $('hkstate').textContent = 'xem trước'; };
    im.onerror = () => { $('hkstate').textContent = 'lỗi vẽ hook'; };
    im.src = u;
  };
  let tm = null;
  $('hktext').oninput = () => { clearTimeout(tm); tm = setTimeout(draw, 260); };
  $('hktpl').onchange = draw;
  $('hkok').onclick = async () => {
    const t = $('hktext').value.trim(), tp = $('hktpl').value;
    closeModal();
    await applyHook(t, tp);
  };
  draw();
}

// Chi con MOT engine (VieNeu), nhung moi profile van mang khoa `engine` —
// giu lai de them engine thu hai sau nay khong phai dung toi cho nao khac.
const visibleVoiceProfiles = () => TTS.profiles;

function voiceSel(want) {
  const ok = visibleVoiceProfiles().filter(p => p.ok);
  return (ok.some(p => p.id === want) ? want : (ok[0] || {}).id) || '';
}

function voiceOptions(sel) {
  const grp = (label, arr) => !arr.length ? '' :
    `<optgroup label="${esc(label)}">${arr.map(p =>
      `<option value="${esc(p.id)}" ${p.id === sel ? 'selected' : ''} ${
        p.ok ? '' : 'disabled'}>${esc(p.label)}${
        p.ok ? '' : ' (thiếu mẫu)'}</option>`).join('')}</optgroup>`;
  const vn = visibleVoiceProfiles().filter(p => p.engine === 'vieneu');
  const specs = [
    ['Giọng clone', vn.filter(p => p.custom)],
    ['Miền Bắc · ưu tiên cho bản tin', vn.filter(p => !p.custom && p.region === 'Bắc')],
    ['Miền Trung', vn.filter(p => !p.custom && p.region === 'Trung')],
    ['Miền Nam', vn.filter(p => !p.custom && p.region === 'Nam')]
  ].filter(x => x[1].length);
  // Mot engine thi khoi optgroup — nhan nhom thua khi khong co gi de phan biet.
  if (specs.length === 1)
    return specs[0][1].map(p =>
      `<option value="${esc(p.id)}" ${p.id === sel ? 'selected' : ''} ${
        p.ok ? '' : 'disabled'}>${esc(p.label)}${
        p.ok ? '' : ' (thiếu mẫu)'}</option>`).join('');
  return specs.map(x => grp(x[0], x[1])).join('');
}

// Cung MOT flow nghe thu / tao lai cho popup Nhap bai va popup Giong tren
// timeline. Tach id ra cau hinh de sua tien do, cach xoa, hay cach phat chi
// phai sua mot cho.
function bindVoiceFlow(c) {
  const textEl = $(c.text), profEl = $(c.profile);
  const listen = $(c.listen), remake = $(c.remake), audio = $(c.audio);
  const st = $(c.status);
  if (!textEl || !listen || !remake || !audio || !st) return;
  const canReplace = c.canReplace !== false && !!cur;
  const cache = {sig: '', url: '', job: null, mode: '', readyJob: '', output: null};
  let flowSeq = 0;
  let replaceStarting = false;
  const say = m => { st.textContent = m; st.title = m; };
  const speed = () => {
    const el = c.speed ? $(c.speed) : null;
    return Math.max(.5, Math.min(2, parseFloat(el && el.value) || 1));
  };
  const signature = () => `${profEl ? profEl.value : 'default'}\n${speed()}\n${textEl.value.trim()}`;
  const play = async url => {
    if (audio.src !== new URL(url, location.href).href) audio.src = url;
    audio.currentTime = 0;
    try { await audio.play(); say('đang phát bản nghe thử…'); }
    catch (e) { say('đã tạo xong — bấm Nghe lại để phát.'); }
  };
  const stopAudio = () => {
    audio.pause();
    try { audio.currentTime = 0; } catch (e) {}
  };
  const busy = (btn, on, label='', mode='') => {
    listen.disabled = on;
    // Preview dang chay van cho bam Tao lai: nut do se huy preview truoc roi
    // moi xoa voice cu va khoi dong job replace.
    remake.disabled = !canReplace || (on && mode !== 'preview');
    (c.locks || []).forEach(id => { const el = $(id); if (el) el.disabled = on; });
    btn.classList.toggle('working', on);
    if (label) btn.textContent = label;
  };
  const clearPreview = () => {
    cache.sig = ''; cache.url = ''; cache.readyJob = ''; cache.output = null;
    if (c.onPreviewCleared) c.onPreviewCleared();
  };
  const cancelPreview = async (reason='') => {
    const jid = cache.mode === 'preview' ? cache.job : null;
    const had = !!(jid || cache.readyJob || cache.url || !audio.paused);
    // Dang chay replace khong phai preview. Sua text luc nay chi anh huong lan
    // tao sau, khong duoc lam vong poll cua voice dang tao mat dau vet.
    if (!had) return;
    ++flowSeq;
    cache.job = null; cache.mode = '';
    stopAudio(); clearPreview();
    listen.classList.remove('working');
    busy(listen, false, '▶ Nghe thử', 'preview');
    if (reason && had) say(reason);
    if (jid) {
      try { await api('/api/cancel?id=' + encodeURIComponent(jid), {method: 'POST'}); }
      catch (e) { if (reason) say(reason + ' ' + e.message); }
    }
  };
  const watch = async (jid, btn, mode, sig, seq) => {
    if (!$(btn.id)) return;              // popup da dong, job cu tu chay xong
    let d;
    try { d = await api('/api/job?id=' + jid); }
    catch (e) {
      if (seq !== flowSeq) return;
      busy(btn, false, mode === 'replace' ? '↻ Tạo lại voice' : '▶ Nghe thử', mode);
      say(e.message); return;
    }
    if (seq !== flowSeq) return;
    const pct = Math.max(0, Math.min(100, d.progress || 0));
    btn.textContent = `${mode === 'replace' ? 'Đang tạo lại' : 'Đang tạo'} · ${pct}%`;
    if (d.status === 'queued' || d.status === 'running') {
      setTimeout(() => watch(jid, btn, mode, sig, seq), 650); return;
    }
    cache.job = null; cache.mode = '';
    btn.classList.remove('working');
    busy(btn, false, mode === 'replace' ? '↻ Tạo lại voice' : '▶ Nghe lại', mode);
    if (d.status !== 'done' || !(d.outputs || []).length) {
      say((d.log || []).slice(-1)[0] || 'không tạo được voice'); return;
    }
    const made = d.outputs[0];
    const resultUrl = mode === 'replace'
      ? `/api/file?path=${encodeURIComponent(made.path)}&v=${Date.now()}`
      : `/api/tts-preview-audio?id=${encodeURIComponent(jid)}&v=${Date.now()}`;
    if (mode === 'preview') {
      cache.sig = sig; cache.readyJob = jid; cache.output = made;
      cache.url = resultUrl;
    }
    if (mode === 'replace') {
      await refreshAudioInfo();
      addAudioClip('voice', made);
      if (c.uncheck && $(c.uncheck)) $(c.uncheck).checked = false;
      if (c.afterReplace) c.afterReplace(made);
      savePlanSoon();
    }
    if (c.onReady) c.onReady({mode, job: jid, output: made,
                              signature: sig, url: resultUrl});
    await play(resultUrl);
  };
  const start = async mode => {
    const text = textEl.value.trim();
    if (!text) { say('chưa có lời đọc để tạo voice.'); return; }
    const prof = profEl ? profEl.value : 'default';
    const sig = signature();
    if (mode === 'preview' && cache.sig === sig && cache.url) {
      if (c.onReady) c.onReady({mode, job: cache.readyJob,
                                output: cache.output, signature: sig,
                                url: cache.url});
      await play(cache.url); return;
    }
    if (mode === 'replace') {
      if (replaceStarting) return;
      replaceStarting = true;
      await cancelPreview();
    }
    const seq = ++flowSeq;
    const btn = mode === 'replace' ? remake : listen;
    busy(btn, true, mode === 'replace' ? 'Đang xóa voice cũ…' : 'Đang gửi…', mode);
    if (mode === 'replace') replaceStarting = false;
    say(mode === 'replace'
      ? 'đã yêu cầu xóa thẳng voice cũ — đang tạo bản mới.'
      : 'đang tạo bản tạm để nghe thử…');
    try {
      const body = {text, profile: prof, speed: speed()};
      if (mode === 'replace' || (mode === 'preview' && c.clearOnPreview && cur))
        body.folder = cur;
      const j = await api(mode === 'replace' ? '/api/tts-replace' : '/api/tts-preview', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(body)});
      // Text co the da doi, hoac nguoi dung da bam Tao lai, trong khi request
      // khoi tao preview con dang bay. Job vua tra ve luc do cung phai huy.
      if (seq !== flowSeq) {
        if (mode === 'preview')
          api('/api/cancel?id=' + encodeURIComponent(j.id), {method: 'POST'}).catch(() => {});
        return;
      }
      cache.job = j.id; cache.mode = mode;
      if (mode === 'replace' || j.cleared) {
        // Tao lai va nghe thu deu xoa voice cu ngay tren server. Xoa luon
        // state UI de autosave tre khong dua clip cu tro lai _plan.json.
        clearVoiceUi();
        say(`đã xóa ${j.deleted || 0} voice cũ — đang tạo bản mới.`);
      }
      watch(j.id, btn, mode, sig, seq);
    } catch (e) {
      if (seq !== flowSeq) return;
      if (mode === 'replace') replaceStarting = false;
      cache.job = null;
      cache.mode = '';
      busy(btn, false, mode === 'replace' ? '↻ Tạo lại voice' : '▶ Nghe thử', mode);
      say(e.message);
    }
  };
  listen.onclick = () => start('preview');
  remake.onclick = () => start('replace');
  const invalidate = () => {
    if (c.onInvalidate) c.onInvalidate(signature());
  };
  const textChanged = () => {
    cancelPreview('Đã dừng bản nghe thử vì lời đọc vừa thay đổi.');
    invalidate();
  };
  const settingChanged = () => {
    cancelPreview('Đã dừng bản nghe thử vì thiết lập giọng vừa thay đổi.');
    invalidate();
  };
  textEl.addEventListener('input', textChanged);
  if (profEl) profEl.addEventListener('change', settingChanged);
  if (c.speed && $(c.speed)) $(c.speed).addEventListener('input', settingChanged);
  return {signature, invalidate, cancelPreview};
}

function openVoice(target=null) {
  if (!TTS || !TTS.ready) { alert('Không tạo được voice:\n' + (TTS ? TTS.why : '')); return; }
  if (!target && SELKIND === 'voice') target = VO[SELI] || null;
  const targetMeta = target ? audioMeta('voice', target) : null;
  const want = curInfo.script_profile || '';
  const known = TTS.profiles.some(p => p.id === want);
  const sel = voiceSel(want);
  const opts = voiceOptions(sel);
  const aiOK = !!(AI && AI.ready);
  // Mo tu nhan track sau khi Nhap bai phai dung lai dung toc do da submit.
  const newSpeed = targetMeta ? (targetMeta.speed || 1)
    : Math.max(.5, Math.min(2, +(curInfo.script_speed || 1)));
  openModal(targetMeta ? 'Giọng đọc · ' + targetMeta.src : 'Thêm giọng đọc',
    `<label>Loi doc</label>
     <textarea id="votext" style="min-height:190px"
       placeholder="Dán nội dung cần đọc...">${esc(curInfo.script || '')}</textarea>
     <div class="airow">
       <div class="voiceacts">
         <button class="sm go voiceact" id="votry"
           title="Xóa voice cũ, tạo một bản tạm rồi phát nghe">${ic('play')} Nghe thử</button>
         <button class="sm voiceact" id="vorevoice"
           title="Xóa ngay mọi voice cũ, không backup, rồi tạo một voice mới">${ic('refresh')} Tạo lại voice</button>
         <span class="hint" id="vovost"></span>
         <audio id="votryaudio" preload="none"></audio>
       </div>
       <span class="hint" id="voest"></span>
       <button class="sm btnic" id="voundo" style="display:none">${ic('undo')} bản trước</button>
       <button class="sm" id="vorw" ${aiOK ? '' : 'disabled'}
         title="${aiOK ? 'AI viết lại lời đọc bằng lời văn khác'
                        : esc(AI ? AI.why : 'chưa cấu hình khoá API')}">${ic('wand')} AI viết lại</button>
     </div>
     <div class="hint" id="voaist" style="margin-top:5px">${aiOK ? '' :
       'Chưa viết lại được: ' + esc(AI ? AI.why : 'không rõ')}</div>
     <div style="margin-top:11px"><label>Giọng mẫu</label>
       <select id="voprof" style="width:100%">${opts}</select>
       <div class="hint" id="voeng" style="margin-top:6px"></div></div>
     ${want && !known ? `<div class="warn">content_data.txt yeu cau giong "${
        esc(want)}" — khong co giong nao mang id do.</div>` : ''}
     <div class="voice-create-settings">
       <div><label>Tốc độ đọc</label>
         <div class="knob">
           <input type="range" id="vonewspd" min="0.5" max="2" step="0.05"
                  value="${newSpeed}">
           <input type="number" id="vonewspdn" min="0.5" max="2" step="0.05"
                  value="${newSpeed}">
           <span class="hint">× tốc độ gốc</span>
         </div>
       </div>
       <div><label>Âm lượng đọc</label>
         <div class="knob">
           <input type="range" id="vonewdb" min="-12" max="6" step="1"
                  value="${VOICEDB}">
           <input type="number" id="vonewdbn" min="-12" max="6" step="1"
                  value="${VOICEDB}">
           <span class="hint">dB · 0 = chuẩn −16 LUFS</span>
         </div>
       </div>
     </div>
     <div class="hint" style="margin-top:9px">Tạo hoặc nghe thử voice mới sẽ xóa thẳng voice cũ; folder và timeline chỉ giữ bản cuối.</div>
     ${targetMeta ? `
     <div style="margin-top:15px;padding-top:14px;border-top:1px dashed var(--line2)">
       <label>Tốc độ đọc — áp dụng cho ${esc(targetMeta.src)}</label>
       <div class="knob">
         <span></span>
         <input type="range" id="vspd" min="0.5" max="2" step="0.05"
                value="${targetMeta.speed || 1}">
         <input type="number" id="vspdn" min="0.5" max="2" step="0.05"
                value="${targetMeta.speed || 1}">
         <button id="applyspd">Áp dụng</button>
         <span class="hint" id="spdstate">${targetMeta.dur}s</span>
       </div>
     </div>` : ''}`,
    `<span class="sp"></span><button onclick="closeModal()">Huỷ</button>
     <button class="go" id="took">Tạo voice</button>`);
  // O select chi thay mot cai ten giong — dong nay noi ro no keo theo gi.
  const engHint = () => {
    const p = TTS.profiles.find(x => x.id === $('voprof').value) || {};
    $('voeng').textContent =
      `VieNeu‑TTS v3 Turbo — chạy cục bộ bằng ONNX int8, không cần mạng, không mất phí.${
        p.description ? ' ' + p.description + '.' : ''}`;
  };
  // Chua do duoc hang so thoi gian cua VieNeu tren may nay nen chi hien so ky
  // tu. Doan bua mot con so con te hon khong doan: nguoi dung tin vao no roi
  // tuong may treo khi thuc te lau hon.
  const estHint = () => {
    const n = $('votext').value.trim().length;
    $('voest').textContent = n ? n + ' ký tự' : '';
  };
  $('votext').oninput = estHint;
  $('voprof').onchange = () => { engHint(); estHint(); };
  engHint();
  estHint();
  const newSl = $('vonewspd'), newNb = $('vonewspdn');
  newSl.oninput = () => {
    newNb.value = newSl.value;
    newNb.dispatchEvent(new Event('input'));
  };
  newNb.oninput = () => {
    const v = Math.max(.5, Math.min(2, parseFloat(newNb.value) || 1));
    newSl.value = v;
  };
  const newDb = $('vonewdb'), newDbn = $('vonewdbn');
  const syncVoiceDb = (v, persist=false) => {
    const n = Math.max(-12, Math.min(6, parseFloat(v) || 0));
    VOICEDB = n; newDb.value = newDbn.value = n;
    $('votryaudio').volume = previewGain(n);
    $('nvo').textContent = VO.length + ' clip'
      + (n ? ` · ${n > 0 ? '+' : ''}${n}dB` : '');
    applyLevels();
    if (persist) savePlanSoon();
  };
  newDb.oninput = () => syncVoiceDb(newDb.value, true);
  newDbn.oninput = () => syncVoiceDb(newDbn.value, true);
  syncVoiceDb(VOICEDB);
  let voPrev = null;
  const voRw = $('vorw'), voUndo = $('voundo'), voAiSt = $('voaist');
  if (voRw) {
    const aiSay = m => { voAiSt.textContent = m; voAiSt.title = m; };
    voUndo.onclick = () => {
      if (voPrev === null) return;
      $('votext').value = voPrev; voPrev = null;
      $('votext').dispatchEvent(new Event('input'));
      voUndo.style.display = 'none'; aiSay('đã trả về bản trước.'); estHint();
    };
    voRw.onclick = async () => {
      const ta = $('votext'), before = ta.value.trim();
      if (!before) { aiSay('chưa có lời đọc để viết lại.'); return; }
      // AI se thay toan bo textarea: huy preview cu ngay luc bam, khong doi
      // den khi API viet lai tra chu moi sau vai chuc giay.
      ta.dispatchEvent(new Event('input'));
      const lbl = voRw.textContent;
      voRw.disabled = true; voUndo.disabled = true;
      voRw.textContent = '⏳ đang viết...';
      aiSay('AI đang viết lại — thường 10-30 giây.');
      try {
        const j = await api('/api/article-rewrite', {method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({text: before, title: HTEXT.trim(),
                                site: NGTEXT.trim()})});
        voPrev = ta.value;
        ta.value = j.text;
        ta.dispatchEvent(new Event('input'));
        voUndo.style.display = '';
        aiSay(`đã viết lại — ${before.length} → ${j.text.length} ký tự`
             + (j.marks ? ` · đánh dấu ${j.marks} đoạn để lên hình.` : '.'));
        estHint();
      } catch (e) { aiSay(e.message); }
      voRw.disabled = false; voUndo.disabled = false; voRw.textContent = lbl;
    };
  }
  if (targetMeta) {
    const sl = $('vspd'), nb = $('vspdn');
    sl.oninput = () => { nb.value = sl.value; };
    nb.oninput = () => { sl.value = nb.value; };
    $('applyspd').onclick = async () => {
      const btn = $('applyspd');
      btn.disabled = true; $('spdstate').textContent = 'đang đổi...';
      try {
        const r = await api('/api/voice-speed', {method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({folder: cur, src: targetMeta.src,
                                speed: parseFloat(nb.value) || 1})});
        targetMeta.dur = r.dur; targetMeta.speed = r.speed;
        sl.value = nb.value = r.speed;
        $('spdstate').textContent = r.dur + 's';
        VO.filter(c => c.src === targetMeta.src).forEach(c => clampClip(c, r.dur));
        laneFix(VO); VTOTAL = trackEnd(VO);
        syncMedia(); redrawTracks();      // song ve lai theo do dai moi
      } catch (e) { $('spdstate').textContent = 'loi: ' + e.message; }
      btn.disabled = false;
    };
  }
  let readyPreview = null;
  const resetUsePreview = () => {
    readyPreview = null;
    $('took').textContent = 'Tạo voice';
    $('took').title = 'Tổng hợp một voice mới và thêm vào timeline';
  };
  const voiceFlow = bindVoiceFlow({
    text: 'votext', profile: 'voprof', listen: 'votry', remake: 'vorevoice',
    status: 'vovost', audio: 'votryaudio', speed: 'vonewspdn',
    locks: ['took'], canReplace: true, clearOnPreview: true,
    onInvalidate: sig => {
      if (readyPreview && readyPreview.signature !== sig) resetUsePreview();
    },
    onPreviewCleared: resetUsePreview,
    onReady: info => {
      if (info.mode !== 'preview') return;
      readyPreview = info;
      $('took').textContent = 'Sử dụng voice nghe thử';
      $('took').title = 'Đưa đúng file nghe thử cuối cùng vào layer Voice';
    },
    afterReplace: () => {
      // Neu popup dang mo tu mot clip cu, clip do vua bi xoa. Khoa dieu khien
      // toc do cu de khong gui lai src khong con tren dia.
      if ($('applyspd')) $('applyspd').disabled = true;
      if ($('spdstate')) $('spdstate').textContent = 'voice cũ đã được thay';
    }
  });
  $('took').onclick = async () => {
    const text = $('votext').value.trim();
    if (!text) { alert('Chưa có nội dung.'); return; }
    const prof = $('voprof').value;
    const speed = Math.max(.5, Math.min(2, parseFloat($('vonewspdn').value) || 1));
    if (readyPreview && readyPreview.signature === voiceFlow.signature()) {
      const btn = $('took');
      btn.disabled = true; btn.classList.add('working');
      btn.textContent = 'Đang đưa vào timeline…';
      try {
        const made = await api('/api/tts-preview-use', {method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({folder: cur, id: readyPreview.job})});
        await refreshAudioInfo();
        addAudioClip('voice', made);
        closeModal();
        savePlanSoon();
        peekHints();
      } catch (e) {
        btn.disabled = false; btn.classList.remove('working');
        btn.textContent = 'Sử dụng voice nghe thử';
        $('vovost').textContent = e.message;
      }
      return;
    }
    closeModal();
    beginJobUi('tts', cur);
    try {
      const j = await api('/api/tts', {method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({folder: cur, text, profile: prof, speed})});
      clearVoiceUi();
      jobId = j.id; clearInterval(timer); timer = setInterval(poll, 900); poll();
    } catch (e) {
      finishJobUi('error', e.message);
      toast('Không tạo được voice: ' + e.message);
    }
  };
}

function addAudioClip(kind, item) {
  if (!item || !item.name) return;
  const listKey = kind === 'voice' ? 'voices' : 'musics';
  const all = curInfo[listKey] || (curInfo[listKey] = []);
  let meta = all.find(x => x.src === item.name);
  if (!meta) {
    meta = {src: item.name, path: item.path || (cur + '/' + item.name),
            dur: item.dur || 0, name: item.name, speed: 1};
    all.push(meta);
  }
  if (kind === 'voice') {
    // Voice TTS la loi doc chinh, khong phai nhieu nguon de tron: moi file moi
    // thay toan bo track va luon bat dau tu 0. Server cung da xoa file cu.
    curInfo.voices = all.filter(x => x.src === item.name);
    curInfo.voice = meta.path;
    curInfo.voice_dur = meta.dur || item.dur || 0;
    VO = [];
  }
  const arr = kind === 'voice' ? VO : MU;
  const full = meta.dur || item.dur || 0;
  if (!full) { toast('Không đọc được độ dài ' + item.name); return; }
  let dur = full, at = kind === 'voice' ? 0 : PVT;
  if (kind === 'music' && !arr.length) {
    at = 0; dur = Math.min(full, Math.max(planTotal(), 5)); MUAUTO = true;
  } else if (kind === 'music') MUAUTO = false;
  const c = kind === 'voice'
    ? {src: meta.src, in: 0, dur: r2(dur), at: 0, lane: 0}
    : Object.assign({src: meta.src, in: 0, dur: r2(dur)},
                    freeSlotAt(arr, dur, at));
  arr.push(c); arr.sort(byLaneAt);
  SELKIND = kind; SELI = arr.indexOf(c);
  VTOTAL = trackEnd(VO);
  MTOTAL = Math.max(0, ...(curInfo.musics || []).map(x => x.dur || 0));
  WKEY = Date.now();
  redraw();
}

function clearVoiceUi() {
  VO = [];
  if (curInfo) {
    curInfo.voices = [];
    curInfo.voice = null;
    curInfo.voice_dur = 0;
    curInfo.voice_speed = 1;
  }
  VTOTAL = 0; SELKIND = 'scene'; SELI = 0; MULTI = [];
  syncMedia(); redraw();
}

async function refreshAudioInfo() {
  const fresh = await api('/api/folder?path=' + encodeURIComponent(cur));
  curInfo.voices = fresh.voices || [];
  curInfo.musics = fresh.musics || [];
  curInfo.voice = fresh.voice;
  curInfo.music = fresh.music;
  curInfo.voice_dur = fresh.voice_dur;
  curInfo.music_dur = fresh.music_dur;
  // Duong tao voice cung la duong ghi lai VOICE_CONTENT + VOICE_MARKS, nen so
  // doan danh dau doi ngay tai day. Thieu dong nay thi tao voice xong hang hoi
  // o cuoi timeline khong hien ra cho toi lan mo lai folder.
  curInfo.script = fresh.script;
  curInfo.marks = fresh.marks;
}

function pickMusic() {
  // Hai duong lay nhac: chon file co san, hoac dan link de tach MP3.
  openModal('Nhạc nền',
    `<label>Dán link YouTube / TikTok / ...</label>
     <div style="display:flex;gap:8px">
       <input id="murl" spellcheck="false" style="flex:1;min-width:0"
              placeholder="https://...">
       <button class="go" id="mgo" style="flex:none">Tách MP3</button>
     </div>
     <div class="hint" id="mdlst" style="margin-top:7px">${
       YTDLP ? 'Tự tải, tách ra mp3 và lưu vào kho nhạc.'
             : 'Máy chưa có yt-dlp — chỉ chọn được bài có sẵn trong kho.'}</div>
     <div class="prog" id="mdlbar" style="display:none;margin-top:9px"><i></i></div>
     <div style="margin-top:15px;padding-top:14px;border-top:1px dashed var(--line2)">
       <button id="mfile" class="btnic" style="width:100%">${ic('music')} Hoặc chọn nhạc trong kho…</button>
     </div>`,
    `<span class="sp"></span><button onclick="closeModal()">Đóng</button>`);

  $('mfile').onclick = () => { closeModal(); pickMusicFile(); };
  if (!YTDLP) $('mgo').disabled = true;
  $('mgo').onclick = async () => {
    const url = $('murl').value.trim();
    if (!url.startsWith('http')) { $('mdlst').textContent = 'Link không hợp lệ.'; return; }
    $('mgo').disabled = true;
    $('mdlbar').style.display = '';
    $('mdlst').textContent = 'đang tải...';
    modalBusy(true);
    try {
      const j = await api('/api/music-url', {method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({folder: cur, url})});
      const tick = setInterval(async () => {
        if (!$('mdlbar')) { clearInterval(tick); return; }
        const d = await api('/api/job?id=' + j.id);
        $('mdlbar').firstChild.style.width = (d.progress || 0) + '%';
        if (d.status === 'done') {
          clearInterval(tick); modalBusy(false); closeModal();
          const made = (d.outputs || [])[0];
          await select(cur); addAudioClip('music', made);
        } else if (d.status === 'error' || d.status === 'cancelled') {
          clearInterval(tick); modalBusy(false); $('mgo').disabled = false;
          $('mdlbar').style.display = 'none';
          $('mdlst').textContent = (d.log || []).slice(-1)[0] || 'tải thất bại';
        }
      }, 900);
    } catch (e) {
      modalBusy(false);
      $('mgo').disabled = false; $('mdlbar').style.display = 'none';
      $('mdlst').textContent = e.message;
    }
  };
}

// ------------------------------------------------------------- kho nhac nen
// Nghe thu bang mot doi tuong Audio roi (khong phai the <audio> trong popup):
// popup bi ve lai / dong lai la the do bien mat giua chung, con doi tuong roi
// thi mlStop() tat duoc o bat cu dau.
let MLAUD = null, MLROW = null;

function mlStop() {
  if (MLAUD) { MLAUD.pause(); MLAUD = null; }
  if (MLROW) {
    MLROW.classList.remove('on');
    const b = MLROW.querySelector('.pl');
    if (b) b.textContent = '▶';
    MLROW = null;
  }
}

function mlPlay(row, m) {
  const again = MLROW === row;          // bam lai chinh no = dung
  mlStop();
  if (again) return;
  MLAUD = new Audio(fileURL(m.path));
  MLROW = row;
  row.classList.add('on');
  row.querySelector('.pl').textContent = '❚❚';
  MLAUD.onended = mlStop;
  MLAUD.onerror = mlStop;
  MLAUD.play().catch(() => mlStop());
}

async function pickMusicFile() {
  openModal('Kho nhạc nền',
    `<div class="hint" id="mlhint">đang đọc kho nhạc...</div>
     <div class="fb mlib" id="mlist" style="margin-top:9px"></div>`,
    `<button id="mlbrowse" class="btnic">${ic('folder')} Duyệt máy…</button><span class="sp"></span>
     <button onclick="closeModal()">Đóng</button>`);
  $('mlbrowse').onclick = () => { closeModal(); browseMusicFile(); };

  let d;
  try { d = await api('/api/music-lib'); }
  catch (e) { if ($('mlhint')) $('mlhint').textContent = e.message; return; }
  if (!$('mlist')) return;              // popup da dong trong luc doi

  $('mlhint').textContent = d.dir + ' · ' + d.items.length + ' bài';
  if (!d.items.length) {
    $('mlist').innerHTML = '<div class="empty">Kho còn trống — tách một bài '
      + 'từ link là nó tự vào đây.</div>';
    return;
  }
  const now = new Set((curInfo && curInfo.musics || []).map(x => x.name));
  $('mlist').innerHTML = '';
  d.items.forEach(m => {
    const it = document.createElement('div');
    it.className = 'it' + (now.has(m.name) ? ' cur' : '');
    it.title = 'Bấm để dùng bài này';
    it.innerHTML = `<button class="pl" title="Nghe thử" aria-label="Nghe thử">${ic('play')}</button>
      <span class="nm"></span>
      ${now.has(m.name) ? '<span class="now">đã có trong project</span>' : ''}
      <span class="k">${m.dur ? fmtT(m.dur, 1) : '—'}</span>`;
    it.querySelector('.nm').textContent = m.name;
    it.querySelector('.pl').onclick = e => { e.stopPropagation(); mlPlay(it, m); };
    it.onclick = () => useMusic(m.name);
    $('mlist').appendChild(it);
  });
}

async function useMusic(name) {
  mlStop();
  closeModal();
  try {
    const made = await api('/api/music', {method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({folder: cur, name})});
    await select(cur); addAudioClip('music', made);
  } catch (e) { alert('Lỗi: ' + e.message); }
}

function browseMusicFile() {
  openBrowser({
    title: 'Chọn nhạc nền', kinds: 'aud', multi: false,
    start: lastBrowse || MUSICDIR,
    onPick: async p => {
      closeModal();
      try { const made = await api('/api/music', {method: 'POST',
              headers: {'Content-Type': 'application/json'},
              body: JSON.stringify({folder: cur, name: p[0]})});
            await select(cur); addAudioClip('music', made);
      } catch (e) { alert('Lỗi: ' + e.message); }
    }
  });
}

async function dropVoice() {
  if (!confirm('Xóa vĩnh viễn file giọng đọc khỏi folder?')) return;
  try {
    await api('/api/voice-delete', {method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({folder: cur})});
    VO = []; curInfo.voice = null; curInfo.voice_dur = 0; VTOTAL = 0;
    SELKIND = 'scene';
    clearTimeout(saveTimer); savePend = false;
    await api('/api/plan-save', {method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(planDoc())});
    await select(cur);
  } catch (e) { alert('Lỗi xóa voice: ' + e.message); }
}

async function dropMusic() {
  if (!confirm('Gỡ nhạc nền khỏi folder? (chuyển vào _music_backup/)')) return;
  await api('/api/music', {method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({folder: cur, name: null})});
  MU = []; curInfo.music = null; curInfo.music_dur = 0; MTOTAL = 0;
  SELKIND = 'scene';
  clearTimeout(saveTimer); savePend = false;
  await api('/api/plan-save', {method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(planDoc())});
  await select(cur);
}

function openAddSrc() {
  openBrowser({
    title: 'Thêm ảnh / video vào timeline', kinds: 'img,vid', multi: true,
    start: lastBrowse || cur,
    onPick: async paths => {
      closeModal();
      try {
        const r = await api('/api/add', {method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({folder: cur, paths})});
        if (!r.added.length) { alert('Không thêm được file nào.'); return; }
        // giu nguyen timeline dang co, chi noi them canh moi vao cuoi
        await appendSrc(r.added);
      } catch (e) { alert('Lỗi: ' + e.message); }
    }
  });
}

// Them nguon: mot popup, hai duong vao — cung vai tro voi pickMusic() cua
// layer Nhac. Bam thang vao NHAN track la ra day; chon clip de chinh thi bam
// vao chinh clip tren timeline.
// Hai duong vao trong cung mot popup: dan link cho yt-dlp tai ve, hoac chon
// file co san. Tai xong thi NOI THEM canh vao cuoi timeline chu khong nap lai
// ca folder, de khong mat cho dat cua may layer kia.
function pickSrc() {
  if (!cur) return;
  // Nut 🔗 goi ham nay NAM TRONG #sourcecol, ma o dien thoai ca cot do da bi
  // openSourceBox() MUON vao #modalroot. openModal() ghi de ruot cho do, tuc
  // bam 🔗 la xoa han bang Source cho toi lan tai lai trang. Tra no ve cho cu
  // truoc — srcRestore() tu bo qua khi cot dang nam dung cho.
  srcRestore();
  let SART = null, activeJob = null;
  openModal('Thêm cảnh chính',
    // Duong dau tien, va la duong duy nhat KHONG doi mot cai link nao: chi
    // bam mot nut roi chon anh trong luoi. Dat tren cung vi hai duong duoi
    // deu doi biet truoc mot dia chi cu the.
    `<button class="go btnic" id="sfind" style="width:100%">${ic('search')
       } Tìm source theo chủ đề bài</button>
     <div class="hint" style="margin-top:7px">Tìm ảnh và video trên mạng theo
       tiêu đề bài đang mở — bấm một ô là tải về rồi nối thành cảnh.</div>
     <div style="margin-top:15px;padding-top:14px;border-top:1px dashed var(--line2)">
       <label>Dán link YouTube / TikTok / ...</label>
       <div style="display:flex;gap:8px">
         <input id="surl" spellcheck="false" style="flex:1;min-width:0"
                placeholder="https://...">
         <button class="go" id="sgo" style="flex:none">Tải về</button>
       </div>
       <div class="hint" id="sdlst" style="margin-top:7px">${
         YTDLP ? 'Tải thẳng vào folder rồi nối thành cảnh cuối timeline.'
               : 'Máy chưa có yt-dlp — chỉ thêm được file có sẵn.'}</div>
       <div class="prog" id="sdlbar" style="display:none;margin-top:9px"><i></i></div>
     </div>
     <div style="margin-top:15px;padding-top:14px;border-top:1px dashed var(--line2)">
       <label>Dán link bài báo để lấy thêm ảnh / video</label>
       <div style="display:flex;gap:8px">
         <input id="saurl" spellcheck="false" style="flex:1;min-width:0"
                placeholder="https://vnexpress.net/...">
         <button id="saread" style="flex:none">Xem media</button>
       </div>
       <div class="hint" id="sast" style="margin-top:7px">
         Chỉ đọc media của bài phụ — không lấy tiêu đề, nội dung, hook hay giọng.</div>
       <div id="samedia" style="display:none;margin-top:12px"></div>
       <div class="prog" id="sabar" style="display:none;margin-top:9px"><i></i></div>
     </div>
     <div style="margin-top:15px;padding-top:14px;border-top:1px dashed var(--line2)">
       <button id="sdec" style="width:100%">${ic('search')} Giải mã video đối thủ</button>
       <div class="hint" style="margin-top:7px">Tải video đối thủ → tìm đoạn
         HOOK (cắt bỏ) → tìm VIDEO NGUỒN GỐC nằm bên trong → tạo project từ
         nguồn gốc đó.</div>
      </div>
      <div style="margin-top:15px;padding-top:14px;border-top:1px dashed var(--line2)">
       <button id="sfile" style="width:100%">Hoặc chọn ảnh / video có sẵn...</button>
     </div>`,
    `<span class="sp"></span>
     <button id="sstop" style="display:none">Huỷ</button>
     <button id="sclose" onclick="closeModal()">Đóng</button>`);

  const pickedArticleImages = () => [...document.querySelectorAll('#saimg .c.on')]
    .map(el => {
      const im = SART.images[+el.dataset.i];
      return Object.assign({}, im, {alt: (im.alt || SART.title || '').trim()});
    });
  const pickedArticleVideos = () => [...document.querySelectorAll('#savid .vrow.on')]
    .map(el => {
      const v = SART.videos[+el.dataset.i];
      return Object.assign({}, v, {alt: (v.alt || v.hint || SART.title || '').trim()});
    });
  const countArticleMedia = () => {
    const n = pickedArticleImages().length, v = pickedArticleVideos().length;
    if ($('sacnt')) $('sacnt').textContent = `${n} ảnh${v ? ` · ${v} video` : ''}`;
    if ($('saadd')) $('saadd').disabled = n + v === 0;
  };
  const articleJobUI = on => {
    modalBusy(on);
    $('saread').disabled = on;
    $('sfind').disabled = on;      // roi popup giua chung la mat cho ghi tien do
    $('sgo').disabled = on || !YTDLP;
    if ($('saadd')) $('saadd').disabled = on;
    $('sstop').style.display = on ? '' : 'none';
    $('sclose').style.display = on ? 'none' : '';
    $('sabar').style.display = on ? '' : 'none';
  };

  const showArticleMedia = () => {
    const box = $('samedia');
    box.style.display = '';
    box.innerHTML =
      `<label>Media trong bài — bấm để bỏ hoặc chọn lại
         <span class="hint" id="sacnt"></span></label>
       <div class="artg" id="saimg">${SART.images.map((im, i) =>
         `<div class="c on" data-i="${i}" data-u="${esc(im.url)}" title="${esc(im.alt || im.url)}">
            <img src="/api/article-img?u=${encodeURIComponent(im.url)
              }&ref=${encodeURIComponent(SART.url)}" alt="">
            <i>✓</i><s>${i + 1}</s></div>`).join('')
         || '<div class="hint">Không tìm thấy ảnh nào trong bài.</div>'}</div>
       ${!(SART.videos || []).length ? '' : `
       <div id="savid" style="margin-top:10px">${SART.videos.map((v, i) =>
         `<div class="vrow on" data-i="${i}" title="${esc(v.url)}">
            <i>✓</i><b>▶</b><span>${esc(v.kind === 'iframe' ? 'Video nhúng' : 'Video')
              } · ${esc(shortHost(v.url))}</span></div>`).join('')}</div>`}
       <button class="go" id="saadd" style="width:100%;margin-top:11px">
         Thêm media đã chọn vào Cảnh chính</button>`;
    document.querySelectorAll('#saimg .c').forEach(el => {
      el.querySelector('img').onerror = () => {
        el.classList.remove('on'); el.classList.add('bad'); countArticleMedia();
      };
      el.onclick = () => {
        if (el.classList.contains('bad')) return;
        el.classList.toggle('on'); countArticleMedia();
      };
    });
    document.querySelectorAll('#savid .vrow').forEach(el => {
      el.onclick = () => { el.classList.toggle('on'); countArticleMedia(); };
    });
    $('saadd').onclick = importArticleMedia;
    countArticleMedia();
  };

  async function importArticleMedia() {
    const images = pickedArticleImages(), videos = pickedArticleVideos();
    if (!images.length && !videos.length) return;
    articleJobUI(true);
    $('sast').textContent = `đang tải ${images.length} ảnh${
      videos.length ? ` và ${videos.length} video` : ''}...`;
    try {
      const j = await api('/api/article-import', {method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({folder: cur, url: SART.url, images, videos,
          want: {title: SART.title || 'media', media_only: true}})});
      activeJob = j.id;
      const tick = setInterval(async () => {
        if (!$('sabar')) { clearInterval(tick); return; }
        const d = await api('/api/job?id=' + j.id);
        $('sabar').firstChild.style.width = (d.progress || 0) + '%';
        if (d.status === 'done') {
          clearInterval(tick); activeJob = null; articleJobUI(false);
          const outs = d.outputs || [];
          const names = outs.filter(o => o.kind !== 'voice').map(o => o.name).filter(Boolean);
          const madeVoice = outs.find(o => o.kind === 'voice');
          if (!names.length) {
            $('sast').textContent = 'Không tải được media nào đã chọn.'; return;
          }
          closeModal();
          // Anh cua bai phu di dung duong cua popup tim source: lap o do,
          // thay canh dang lap lai (uu tien canh co loi doc khop voi alt cua
          // anh), con thua moi noi thanh canh moi.
          const r = await absorbSources(names, -1, true);
          toast('Từ bài báo — ' + absorbSay(r, names.length));
        } else if (d.status === 'error' || d.status === 'cancelled') {
          clearInterval(tick); activeJob = null; articleJobUI(false);
          $('sast').textContent = d.status === 'cancelled'
            ? 'Đã huỷ — không để lại file tải dở.'
            : ((d.log || []).slice(-1)[0] || 'tải media thất bại');
          countArticleMedia();
        }
      }, 700);
    } catch (e) {
      activeJob = null; articleJobUI(false); $('sast').textContent = e.message;
      countArticleMedia();
    }
  }

  $('sfile').onclick = () => { closeModal(); openAddSrc(); };
  $('sdec').onclick = () => { closeModal(); decodeComp(); };
  // `-1` = khong nham vao o cảnh nao ca; `true` = mo tu day, nen popup tim se
  // co nut quay lai va se NOI file thanh canh moi chu khong chi lap o do.
  $('sfind').onclick = () => findSource(-1, true);
  if (!YTDLP) $('sgo').disabled = true;
  $('saread').onclick = async () => {
    const url = $('saurl').value.trim();
    if (!url.startsWith('http')) { $('sast').textContent = 'Link bài báo không hợp lệ.'; return; }
    $('saread').disabled = true; $('sast').textContent = 'đang đọc media trong bài...';
    try {
      SART = await api('/api/article-fetch', {method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({url})});
      $('sast').textContent = `${SART.site || '?'} · ${SART.images.length} ảnh · ${
        (SART.videos || []).length} video`;
      showArticleMedia();
    } catch (e) { $('sast').textContent = e.message; }
    $('saread').disabled = false;
  };
  $('saurl').onkeydown = e => { if (e.key === 'Enter') $('saread').click(); };
  $('sstop').onclick = async () => {
    if (!activeJob) return;
    $('sstop').disabled = true; $('sast').textContent = 'đang huỷ...';
    try { await api('/api/cancel?id=' + activeJob, {method: 'POST'}); }
    catch (e) { $('sast').textContent = e.message; }
    $('sstop').disabled = false;
  };
  $('sgo').onclick = async () => {
    const url = $('surl').value.trim();
    if (!url.startsWith('http')) { $('sdlst').textContent = 'Link không hợp lệ.'; return; }
    $('sgo').disabled = true; $('sfind').disabled = true;
    $('sdlbar').style.display = '';
    $('sdlst').textContent = 'đang tải...';
    modalBusy(true);
    try {
      const j = await api('/api/src-url', {method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({folder: cur, url})});
      activeJob = j.id;
      const tick = setInterval(async () => {
        if (!$('sdlbar')) { clearInterval(tick); return; }
        const d = await api('/api/job?id=' + j.id);
        $('sdlbar').firstChild.style.width = (d.progress || 0) + '%';
        if (d.status === 'done') {
          clearInterval(tick); activeJob = null; modalBusy(false); closeModal();
          await appendSrc(((d.outputs || [])[0] || {}).name);
        } else if (d.status === 'error' || d.status === 'cancelled') {
          clearInterval(tick); activeJob = null; modalBusy(false);
          $('sgo').disabled = false; $('sfind').disabled = false;
          $('sdlbar').style.display = 'none';
          $('sdlst').textContent = (d.log || []).slice(-1)[0] || 'tải thất bại';
        }
      }, 900);
    } catch (e) {
      modalBusy(false);
      $('sgo').disabled = false; $('sfind').disabled = false;
      $('sdlbar').style.display = 'none';
      $('sdlst').textContent = e.message;
    }
  };
}

// -------------------------------------------- giai ma video doi thu
// Tai video doi thu -> tim doan HOOK (cat bo) -> tim VIDEO NGUON GOC nam ben
// trong -> tao project tu nguon goc. Backend: /api/competitor-*.
// `preUrl`: link da co san (vi du tu o "Lay bai" o Home) — dien san + tu chay.
function decodeComp(preUrl) {
  let jobId = null, timer = null;
  const fmt = s => Math.round(s * 10) / 10;
  openModal('Giải mã video đối thủ',
    `<label>Dán link video đối thủ (TikTok / YouTube)</label>
     <div style="display:flex;gap:8px">
       <input id="dcu" spellcheck="false" style="flex:1;min-width:0"
              placeholder="https://www.tiktok.com/@.../video/...">
       <button class="go" id="dcgo">Phân tích</button>
     </div>
     <div class="prog" id="dcbar" style="display:none;margin-top:9px"><i></i></div>
     <div id="dclog" class="hint" style="margin-top:9px;white-space:pre-wrap"></div>
     <div id="dcres" style="margin-top:12px;display:none"></div>`,
    `<span class="sp"></span>
     <button id="dcstop" style="display:none">Huỷ</button>
     <button id="dcclose" onclick="closeModal()">Đóng</button>`);

  const log = m => { if ($('dclog')) $('dclog').textContent += (m || '') + '\n'; };
  const busy = on => {
    modalBusy(on);
    if ($('dcgo')) $('dcgo').disabled = on;
    if ($('dcstop')) $('dcstop').style.display = on ? '' : 'none';
    if ($('dcbar')) $('dcbar').style.display = on ? '' : 'none';
  };

  $('dcstop').onclick = async () => {
    if (!jobId) return;
    try { await api('/api/cancel?id=' + jobId, {method: 'POST'}); }
    catch (e) { log(e.message); }
  };
  $('dcu').onkeydown = e => { if (e.key === 'Enter') $('dcgo').click(); };
  if (preUrl) {
    $('dcu').value = preUrl;
    setTimeout(() => $('dcgo').click(), 300);
  }

  $('dcgo').onclick = async () => {
    const url = $('dcu').value.trim();
    if (!/^https?:\/\//.test(url)) { log('Link không hợp lệ.'); return; }
    $('dcres').style.display = 'none'; $('dclog').textContent = '';
    busy(true); log('đang tạo job...');
    try {
      const j = await api('/api/competitor-decode', {method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({url})});
      jobId = j.id;
      log('job ' + jobId + ' — đang chạy (tải + phân tích, có thể mất vài phút)...');
      clearInterval(timer);
      timer = setInterval(async () => {
        if (!$('dcbar')) { clearInterval(timer); return; }
        let d;
        try {
          d = await api('/api/competitor-result', {method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({id: jobId})});
        } catch (e) { log(e.message); return; }
        $('dcbar').firstChild.style.width = (d.progress || 0) + '%';
        if (d.status === 'done') {
          clearInterval(timer); busy(false);
          renderDecodeResult(d.result || {});
        } else if (d.status === 'error' || d.status === 'cancelled') {
          clearInterval(timer); busy(false);
          log((d.result && d.result.error) || (d.log || []).slice(-1)[0]
              || (d.status === 'cancelled' ? 'Đã huỷ.' : 'Thất bại.'));
        } else {
          const lines = d.log || [];
          if (lines.length) log(lines.join('\n'));
        }
      }, 1100);
    } catch (e) { busy(false); log(e.message); }
  };

  function renderDecodeResult(r) {
    const box = $('dcres');
    box.style.display = '';
    const h = r.hook || {};
    const runs = (r.source_runs || []).map(x =>
      `[${fmt(x.start)}s → ${fmt(x.end)}s]`).join(' ');
    const fam = r.source_family || {};
    box.innerHTML =
      `<div style="border:1px solid var(--line2);border-radius:10px;padding:10px">
         <b>Đoạn HOOK (sẽ cắt bỏ):</b> 0 → ${fmt(h.end || 0)}s
           <span class="hint">(${h.reason === 'overlay_tinh' ? 'có hook-PNG đè'
             : 'đoạn đầu nguồn gốc'})</span><br>
         <b>Video NGUỒN GỐC tìm được:</b> ${r.source_total || 0}s
           (${(fam.segments || []).length} đoạn cùng nguồn)<br>
         <span class="hint">${runs}</span><br>
         ${r.source_file ? `<span class="hint">file: ${esc(r.source_file)}</span><br>` : ''}
         ${(r.repeat && r.repeat.runs && r.repeat.runs.length)
           ? `<span class="hint">hook lặp lại ở ${r.repeat.runs.map(
               x => `[${fmt(x[0])}→${fmt(x[1])}s]`).join(', ')} — đúng kiểu
               "hook = đoạn trích time-shift".</span><br>` : ''}
         <button id="dcmk" class="go" style="margin-top:9px;width:100%">
           Tạo project từ nguồn gốc này</button>
         <div id="dcmkst" class="hint" style="margin-top:7px"></div>
       </div>`;
    if ($('dcmk')) $('dcmk').onclick = async () => {
      const btn = $('dcmk');
      btn.disabled = true;
      $('dcmkst').textContent = 'đang tạo folder project...';
      try {
        const out = await api('/api/competitor-makeproj', {method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({id: jobId, parent: cur})});
        $('dcmkst').textContent = 'Đã tạo: ' + out.folder +
          ' — mở folder này từ Home để biên tập tiếp.';
      } catch (e) {
        $('dcmkst').textContent = e.message; btn.disabled = false;
      }
    };
  }
}

// -------------------------------------------- giai ma doi thu TREN TIMELINE
// Dung nhu job "Nhap bai tu Telegram": dan link o "Lay bai" -> namespace luon,
// moi buoc chay realtime tren timeline (canh chinh, voice) voi tien do + dong
// log hien tren dock va tooltip. Khong dung popup rieng nhu decodeComp().
async function startCompetitorTimeline(url) {
  // Moi link doi thu la mot project doc lap, giong luong nhap bai moi.
  // Khong tai su dung project dang mo ke ca no dang trong: project do co the
  // nam o bat ky dau, con project tu link phai luon do server tao tren Desktop.
  const body = {url, project: ''};
  let j;
  try {
    j = await api('/api/competitor-timeline', {method: 'POST',
      headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)});
  } catch (e) { toast(e.message); return; }
  jobId = j.id; JOB_KIND = 'competitor'; JOB_FOLDER = j.folder || cur;
  JOB_PROGRESS = 0; COMP_ENTERED = false;
  setDockStatus('đang gỡ video đối thủ', 'running');
  $('stop').disabled = false; updateBar();
  if (j.folder && j.folder !== cur) await gotoFolder(j.folder, j.parent);
  clearInterval(timer); timer = setInterval(poll, 700); poll();
  toast('Đang giải mã video đối thủ — theo dõi tiến trình trên timeline.');
}

// ------------------------------------------------ nhap ca mot bai bao vao
// Mot link bai bao cho ra bon thu cung luc: anh (cảnh chính), tiêu đề (hook),
// tên báo (vạch nguồn), thân bài (lời đọc). Vi vay no nam o THANH CONG CU chu
// khong nhet vao nhan track nao — khong track nao "so huu" viec nay.
//
// Hai buoc: doc bai truoc, ap dung sau. Khong lam mot phat vi bo loc nao cung
// con sot anh minh hoa cua tin lien quan, va loi doc thi bao gio cung phai sua
// tay truoc khi dua vao TTS.
// Chuyen dong cua bai nhap tu link theo mot luat rieng, khong dung bo tu chon
// cua engine: canh MO DAU luon la mot cu lia ngang (pan_lr / pan_rl) cho vao
// bai, cac canh sau random moi thu TRU still va hai kieu lia do — de canh dau
// khong bi trung voi canh ngay sau no, va khong canh nao dung im.
//
// Uu tien loc qua MENUS[src] de chon motion hop ty le/do phan giai. Hai truong
// hop bat buoc (anh canh 1, hoac anh bai bao chi co menu still) duoc phep chon
// ngoai menu: preview va engine deu doc chinh motion trong plan, nen van khop.
const pickOne = a => a[Math.floor(Math.random() * a.length)];

const srcHash = src => {
  let h = 0;
  for (const ch of String(src || '')) h = ((h * 31) + ch.charCodeAt(0)) | 0;
  return Math.abs(h);
};

// Chon on dinh theo ten file de redraw/nap lai khong tu doi huong lia.
//
// Van loc qua MENUS, nhung gio la vi CHAT LUONG chu khong phai vi an toan:
// lia ngang cat kin khung, anh doc thi phai phong len roi cat mat gan het be
// cao — dep hay khong la chuyen khac, nhung day la gia tri MAC DINH may tu dat
// luc nhap bai, nen chon cai hop nhat. Nguoi dung van tu chon duoc moi kieu.
//
// Tra null = anh nay lia ngang khong dep, cho goi quyet dinh thay.
function firstPan(src) {
  const pans = PAN_H.filter(m => (MENUS[src] || []).includes(m));
  return pans.length ? pans[srcHash(src) % pans.length] : null;
}

// Chuyen dong thay the khi canh dau khong lia ngang duoc: dung luat cua cac
// canh sau — moi kieu tru still va tru lia ngang. Theo hash chu khong random,
// vi ham goi no chay o MOI redraw().
function restMotion(src) {
  const menu = (MENUS[src] || []).filter(m => m !== 'still' && !PAN_H.includes(m));
  const pool = menu.length ? menu : safeFallbackMotions();
  return pool.length ? pool[srcHash(src) % pool.length] : 'zoom_in';
}

// Anh nho co menu chi gom 'still' van phai co chuyen dong. Bo chon o day khong
// co pan_* nao: menu rong nghia la anh qua nho, ma pan cat kin khung nen no ton
// pixel nhat trong ca bo. Cac motion con lai deu chay tren khung letterbox nen
// anh nho van giu duoc net.
function safeFallbackMotions() {
  return ALLM.filter(m => m !== 'still'
                     && !PAN_H.includes(m) && !PAN_V.includes(m));
}

// Chi bao dam chuyen dong HOP LE, KHONG ep canh nao phai lia ngang.
//
// Ban cu ten la enforceFirstSceneMotion() va no ep canh 1 ve pan_lr/pan_rl moi
// lan chay. Ma no chay trong redraw(), tuc sau MOI thao tac — nen o "Chuyen
// dong" cua canh 1 lien ket ve pan ngay khi nguoi dung vua chon thu khac. Danh
// sach van hien du 7 kieu nhung chi 2 kieu bam duoc: do la loi "canh chinh dau
// tien khong kha dung hieu ung nao".
//
// "Canh mo dau la mot cu lia ngang" la luat cua LUC NHAP BAI, khong phai mot
// bat bien. Cho nen no o nguyen trong artMotions() — cho dat gia tri ban dau —
// va bien khoi day.
//
// Doi thu hai cua ham nay kep motion vao MENUS[src], vi _pan() cu chay
// `scale=-2:1920` roi `crop=1080:1920` — anh khong du be ngang la ffmpeg giet
// CA ban render. Nhung MENUS la bang "kieu nao HOP voi anh nay", khong phai
// "kieu nao chay duoc": anh doc thi ca bon kieu lia deu khong nam trong menu,
// nen chon kieu nao trong so do cung bi bat nguoc lai ngay trong cung mot nhip
// redraw() — dung cai nguoi dung goi la "khoanh do, khong dung duoc cai nao".
//
// pan_chain() ben engine gio scale kieu PHU KIN nen moi ty le deu chay duoc.
// Rang buoc ky thuat vi vay chi con MOT: motion phai la mot khoa engine biet.
// Kem net thi da co dau ⚠ trong danh sach bao truoc, do la viec cua nguoi dung.
function fixMotions() {
  if (!PLAN) return;
  for (const s of PLAN) {
    if (s.need) continue;                    // chua co file thi chua co gi de lia
    if (VIDS[s.src]) continue;               // canh video: motion khong dung toi
    if (!ALLM.length) continue;              // chua nap xong bang, dung dung vao
    if (!ALLM.includes(s.motion)) s.motion = restMotion(s.src);
  }
}

// ============ Cat canh theo the chu, va o "can them source" ============
// Sau khi nhap bai: track Canh chinh duoc cat tai MOI mep the chu, nen moi the
// chu co dung mot canh nam duoi no (cung `at`, cung `dur`); khoang trong giua
// hai the cung thanh mot canh rieng.
//
// Va moi file source dung dung MOT canh. Truoc day auto_plan() chia do dai
// giong cho so anh dang co roi LAP LAI anh khi thieu — nhin timeline khong ra
// duoc la dang thieu bao nhieu tam. Gio thieu bao nhieu thi bay nhieu o do
// "can them source", bam vao la mo popup di tim.
// Moc cat mang DO UU TIEN, khong phai chi mot con so:
//   2 = mep BAT DAU cua mot the chu — quan trong nhat, canh phai doi dung luc
//       the hien ra;
//   1 = mep ket thuc cua the;
//   0 = dau / cuoi timeline.
// Hai moc gan nhau hon MIN_SEG thi khong the giu ca hai (canh 0,2s khong ai
// nhin thay). Bo cai UU TIEN THAP hon chu khong bo cai den sau — day la cho
// da sai lan dau: vut theo thu tu thoi gian lam 4/7 the mat moc, vi mep ket
// thuc cua the truoc hay roi ngay canh mep bat dau cua the sau (hai the o hai
// lan con chong nhau vai phan tram giay).
function textCuts() {
  const total = planTotal();
  if (!(total > MIN_SEG * 2)) return null;
  const ms = [{t: 0, p: 0}, {t: total, p: 0}];
  TX.forEach(c => {
    ms.push({t: c.at, p: 2});
    ms.push({t: c.at + c.dur, p: 1});
  });
  const keep = [];
  ms.map(m => ({t: Math.max(0, Math.min(total, m.t)), p: m.p}))
    .sort((a, b) => a.t - b.t || b.p - a.p)
    .forEach(m => {
      const last = keep[keep.length - 1];
      if (!last) { keep.push(m); return; }
      if (m.t - last.t >= MIN_SEG) { keep.push(m); return; }
      // Qua gan nhau: giu cai uu tien cao hon, mien la doi cho khong lam moc
      // truoc no lai qua gan.
      const before = keep[keep.length - 2];
      if (m.p > last.p && (!before || m.t - before.t >= MIN_SEG)) keep[keep.length - 1] = m;
    });
  const cuts = keep.map(m => m.t);
  if (cuts.length < 2) return null;
  // Doan cuoi luon cham day timeline. Chi gop khi moc cuoi CHUA cham day va
  // phan con lai qua ngan — moc cuoi da bang total thi khong duoc dung toi.
  if (total - cuts[cuts.length - 1] > 0.001
      && total - cuts[cuts.length - 1] < MIN_SEG && cuts.length > 2) cuts.pop();
  cuts[cuts.length - 1] = total;
  return cuts.length >= 2 ? cuts : null;
}

function cutScenesToText() {
  // KHONG co the chu nao thi khong duoc dung toi track Canh chinh. Bo qua
  // dieu kien nay la bai khong co doan danh dau nao bi cat con DUNG MOT canh
  // (moc cat chi con [0, total]) — tuc mot cu nhap bai la xoa sach cach chia
  // theo so anh cua auto_plan().
  if (!TX.length) return 0;
  const cuts = textCuts();
  if (!cuts) return 0;
  const pool = (curInfo.sources || []).map(base);
  const used = new Set(), out = [];
  for (let k = 0; k + 1 < cuts.length; k++) {
    const d = +(cuts[k + 1] - cuts[k]).toFixed(3);
    let pick = '';
    for (const n of pool) {
      // Video ngan hon doan thi BO QUA, khong nhet dai ra: engine gap dur vuot
      // do dai file se -stream_loop, tuc canh tu phat lai tu dau giua chung.
      // De o do con hon — o do noi ro la con thieu.
      if (used.has(n) || (VIDS[n] && VIDS[n] < d - 0.05)) continue;
      pick = n; break;
    }
    if (pick) used.add(pick);
    out.push(pick ? {src: pick, dur: d, in: 0, motion: 'still'}
                  : {src: '', need: true, dur: d, in: 0, motion: 'still'});
  }
  PLAN = out;
  artMotions(0);
  return out.filter(x => x.need).length;
}

// Dien file vua tai ve vao cac o dang trong. Uu tien o nguoi dung vua bam,
// roi den cac o con lai theo thu tu timeline.
function fillNeed(names, from) {
  const order = PLAN.map((s, i) => i).filter(i => PLAN[i].need);
  const st = Number.isInteger(from) ? from : -1;
  order.sort((a, b) => ((a < st) - (b < st)) || a - b);
  let k = 0, done = 0;
  for (const i of order) {
    while (k < names.length && VIDS[names[k]] && VIDS[names[k]] < PLAN[i].dur - 0.05) k++;
    if (k >= names.length) break;
    PLAN[i].src = names[k++];
    delete PLAN[i].need;
    done++;
  }
  if (done) { artMotions(0); redraw(); }
  return done;
}

// Anh moi tai ve khong con NOI THANG vao cuoi timeline nua khi tren do dang
// co canh lap lai. Mot bai chi cho 4-7 tam anh ma timeline thi 40 canh, nen
// sau khi lap het o do thi cung mot tam nam o hang chuc canh; noi them canh
// moi o cuoi chi lam video dai them ra, phan giua van lap y nguyen.
//
// Quyet dinh do server (dup_fill): chi o do moi co `alt` cua tam anh va moc
// tung chu cua loi doc. O day chi AP quyet dinh do vao PLAN, bang dung duong
// ma swapScene() di — giu `dur`, dat lai `motion` theo loai file.
async function fillDupScenes(names) {
  if (!cur || !PLAN || !PLAN.length || !names || !names.length) return null;
  let j;
  try {
    j = await api('/api/fill-dup', {method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({folder: cur, names,
        scenes: PLAN.map(s => ({src: s.src || '', dur: +s.dur || 0,
                                need: !!s.need}))})});
  } catch (e) { return null; }     // khong doi duoc thi thoi, con duong noi canh
  let n = 0, alt = 0;
  (j.picks || []).forEach(p => {
    const s = PLAN[p.i];
    if (!s || !p.src || s.src === p.src) return;
    const wasVid = !!VIDS[s.src];
    s.src = p.src;
    s.in = 0;                     // file khac -> diem cat cu khong con nghia gi
    delete s.need;
    if (VIDS[p.src]) s.motion = 'still';
    else if (wasVid || !s.motion || s.motion === 'still')
      s.motion = (MENUS[p.src] || ['still'])[0];
    n++;
    if (p.why === 'alt') alt++;
  });
  if (!n) return null;
  spreadVideoIn();                // mot video bot mot canh -> chia lai doan cat
  fixMotions();
  redraw();
  return {n, alt};
}

// Dua nhung file VUA THEM vao timeline. Ba duong tai file (popup tim theo chu
// de, link bai bao phu, anh trong mot bai tim duoc) dung chung ham nay de cach
// cu xu khong lech nhau. Thu tu la co y:
//   1. lap o do — o "can them source" khong render duoc, phai xong truoc
//   2. thay canh dang lap lai — uu tien canh co loi doc khop voi alt cua anh
//   3. con thua thi moi noi thanh canh moi o cuoi
async function absorbSources(names, slot, append) {
  // Nap lai danh sach file + do dai TRUOC khi dien: ca fillNeed() lan
  // fillDupScenes() deu hoi VIDS de biet mot video co du dai cho o do khong.
  curInfo = await api('/api/folder?path=' + encodeURIComponent(cur));
  const d = await api('/api/plan?path=' + encodeURIComponent(cur));
  MENUS = d.menus; ALLM = d.all; VIDS = d.vids || {};
  ZOOM = d.zoom || {}; BVIDS = d.bvids || {};
  if (!PLAN) PLAN = [];
  const need = fillNeed(names, slot);
  const dup = await fillDupScenes(names);
  let added = 0;
  if (append) {
    const con = names.filter(n => !(PLAN || []).some(s => s.src === n));
    if (con.length) {
      const from = (PLAN || []).length;
      await appendSrc(con);
      artMotions(from);
      added = con.length;
      redraw();
    }
  }
  savePlanSoon();
  return {need, dup: dup ? dup.n : 0, alt: dup ? dup.alt : 0, added};
}

// Cau tong ket dung chung cho ca ba duong tren.
function absorbSay(r, tot) {
  const bits = [`đã thêm ${tot} file`];
  if (r.need) bits.push(`lấp ${r.need} ô cảnh`);
  if (r.dup) bits.push(`thay ${r.dup} cảnh trùng lặp`
    + (r.alt ? ` (${r.alt} khớp lời đọc)` : ''));
  if (r.added) bits.push(`nối ${r.added} cảnh mới`);
  if (!r.need && !r.dup && !r.added) bits.push('chưa cảnh nào vừa');
  return bits.join(' · ');
}

// Sau khi bam "Ap dung" o popup nhap bai: do thang cac doan AI da danh dau
// thanh the chu that, KHONG qua buoc duyet ghost. Nguoi dung tu xoa cai khong
// can — nhanh hon la bam ✓ cho tung cai.
async function autoTextFromMarks() {
  if (!cur || !curInfo || !curInfo.marks) return 0;
  if (!TEXTC || !TEXTC.ready) {
    toast('Không vẽ được chữ — bỏ qua phần thẻ chữ.');
    return 0;
  }
  let j;
  try {
    j = await api('/api/hints', {method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({folder: cur, force: true})});
  } catch (e) {
    toast('Không đọc được đoạn AI đánh dấu: ' + e.message);
    return 0;
  }
  const hs = j.hints || [];
  hs.forEach(h => {
    const at = Math.max(0, h.at - HINT_LEAD), d = h.dur || HINT_DUR;
    TX.push(Object.assign(
      {text: h.text, dur: d, w: 0, anim_in: 'rise', anim_out: 'fade', adur: 0.5},
      freeSlotAt(TX, d, at)));
    h.state = 'done';
  });
  ovSort('text');
  // Danh dau 'done' xuong _hints.json: khong thi lan mo folder sau ghost hien
  // lai het, de dung len chinh may the vua tao.
  HINTS = j; saveHintState(); HINTS = null; HINTASK = 0;
  return hs.length;
}

// ================== popup tim them source tren Internet ==================
// Cau tim gan nhat, GAN VOI MOT FOLDER. Giu de mo lai popup (them source cho
// mot o khac) khong phai go lai cau vua tinh chinh — nhung sang project khac
// thi phai quen di. De mot chuoi tran o day thi lan mo dau tien cua bai MOI
// van gui cau cua bai CU len server, ma server chi tu dung search_query() khi
// `q` rong — nen no khong bao gio tinh lai theo bai moi.
let FINDQ = {folder: '', q: ''};

// Extension Google co dang cai khong — hoi DOM chu KHONG hoi server.
// `webui.js` cua extension cam `data-mtk-ext` len <html> moi lan trang nay mo,
// nen day la tinh trang NGAY LUC NAY. Truoc kia trang tin vao `EXTC.ready`,
// ma co do den tu mot bien trong bo nho server (`EXT_LAST_SEEN`) chi duoc dat
// khi extension ping — va extension chi ping luc cai dat va luc Chrome khoi
// dong. Server thi khoi dong lai thuong xuyen hon Chrome nhieu (LaunchAgent,
// KeepAlive, moi lan sua code), nen sau moi lan do nut Google chet cho toi khi
// nguoi dung khoi dong lai ca Chrome. `EXTC` chi con dung de lay CAU giai
// thich khi thieu.
const extReady = () => !!document.documentElement.dataset.mtkExt
  || !!(EXTC && EXTC.ready);
const extWhy = () => {
  // Trang mo qua Cloudflare (webui.lulami.vn) hay mot dia chi khac thi
  // extension KHONG chay o day — noi thang ra, dung de nguoi dung di cai lai
  // mot thu da cai roi. Danh sach origin phai trung `content_scripts` cua
  // manifest.
  const h = location.hostname;
  if (!/^(127\.0\.0\.1|localhost|webui\.lulami\.vn)$/.test(h))
    return `Extension chỉ chạy trên 127.0.0.1 và webui.lulami.vn — trang này đang mở qua ${h}.`;
  return (EXTC && EXTC.why)
    || 'Chưa thấy extension — nạp thư mục google-source-ext ở trang tiện ích của trình duyệt rồi tải lại trang.';
};

// `back` = mo tu popup "Thêm cảnh chính" (pickSrc). Hai thu doi theo no:
// footer co nut quay lai, va file tai ve duoc NOI thanh canh moi chu khong chi
// lap o do — mo tu day thi y dinh la them canh, ma phan lon project khong co
// mot o do nao ca. Mo tu chinh mot o do (bam vao o ke soc) thi giu nguyen nep
// cu: o do la thu duy nhat can lap.
function findSource(i, back) {
  if (!cur) return;
  const slot = Number.isInteger(i) ? i : -1;
  openModal('Tìm thêm source' + (slot >= 0 ? ` — cảnh ${slot + 1}` : ''),
    `<label>Từ khoá tìm <span class="hint" style="float:right">${
       SEARCHC && SEARCHC.engine === 'google' ? 'Google · có cả ảnh'
       : extReady() ? 'Google (ext) sẵn sàng · DDG để dự phòng'
       : 'DuckDuckGo · ảnh + video'}</span></label>
     <div style="display:flex;gap:8px">
       <input id="fsq" spellcheck="false" style="flex:1;min-width:0"
              placeholder="tên sự kiện, địa điểm, con số...">
       <button class="go" id="fsgo" style="flex:none">${ic('search')} Tìm</button>
       <button id="fsgg" style="flex:none">${ic('search')} Google</button>
     </div>
     <div class="hint" id="fsst" style="margin-top:7px">Đang lấy từ khoá từ bài...</div>
     <label style="margin-top:11px">Hoặc dán thẳng link ảnh / link bài</label>
     <div style="display:flex;gap:8px">
       <input id="fsurl" spellcheck="false" style="flex:1;min-width:0"
              placeholder="https://...">
       <button id="fsadd" style="flex:none">Thêm</button>
     </div>
     <div id="fsout" style="margin-top:11px"></div>`,
    `${back ? `<button class="btnic" id="fsback">${ic('chevL')} Quay lại</button>`
            : ''}<span class="sp"></span>
     <button onclick="closeModal()">Đóng</button>`);
  document.querySelector('.modal').classList.add('wide');
  // openModal() ghi de ruot #modalroot nen goi thang pickSrc() la du — khong
  // closeModal() truoc, de khong chop mot nhip man hinh trong.
  if (back) $('fsback').onclick = () => pickSrc();

  const say = m => { const e = $('fsst'); if (e) { e.textContent = m; e.title = m; } };
  let MEDIA = [];       // anh + video dang hien, theo dung thu tu o trong luoi
  let TAB = 'img';

  // Bam vao mot o phai la MOT viec chay tron ven roi moi toi viec sau. Truoc
  // day moi cu bam mo mot chuoi await rieng, ma afterAdd() thi nap lai
  // curInfo/PLAN va goi fillNeed() — hai cu bam gan nhau la cu sau tinh tren
  // PLAN cu, lap nham o hoac ghi de mat ket qua cu truoc. Do la mot nua cua
  // cai "luc duoc luc khong"; nua kia la link anh hong (xem media_cands o
  // server).
  let CHAIN = Promise.resolve();
  const queue = fn => (CHAIN = CHAIN.then(fn, fn));

  // `alts` = dia chi du phong cua CUNG tam anh (thumbnail dang hien trong o).
  // Server di het bac thang: link goc voi 3 kieu referer -> proxy DDG ->
  // thumbnail. Link goc chan hotlink hay da bi xoa thi van ra duoc mot tam.
  async function take(items, referer) {
    const rows = items.map(x => typeof x === 'string'
      ? {url: x, page: referer || '', alts: [], alt: ''} : x);
    if (!rows.length) return [];
    say(`đang tải ${rows.length} ảnh...`);
    const names = [];
    let err = '', small = 0;
    for (const it of rows) {
      try {
        const r = await api('/api/paste-url', {method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({folder: cur, url: it.url, to: 'src',
            referer: it.page || referer || '', page: it.page || referer || '',
            alts: it.alts || [], alt: it.alt || ''})});
        if (r && r.name) {
          names.push(r.name);
          // Lui xuong thumbnail thi tam anh nho hon han tam trong luoi. Noi ra
          // chu khong im lang: nguoi dung con quyet dinh co giu no khong.
          if (r.fell && r.w && r.w < 640) small++;
        }
      } catch (e) { if (!err) err = e.message; }
    }
    if (!names.length) {
      say('không tải được: ' + (err || 'báo chặn hotlink hoặc link đã hỏng.'));
      return [];
    }
    await afterAdd(names);
    if (small) toast(`${small} ảnh chỉ lấy được bản thu nhỏ — có thể vỡ nét.`);
    return names;
  }

  // Dung chung cho ca ba duong nap (anh, video, anh trong bai): nap lai
  // MENUS/VIDS TRUOC khi dien — fillNeed() hoi VIDS de biet mot video co du
  // dai cho o do khong.
  async function afterAdd(names) {
    if (!names.length) { say('không thêm được file nào.'); return; }
    // Lap o do -> thay canh trung lap -> con thua moi noi thanh canh moi.
    // `back` = mo tu "Thêm cảnh chính": chi duong do moi duoc noi canh moi,
    // vao tu mot o do thi nguoi dung chi xin lap dung o do.
    const r = await absorbSources(names, slot, back);
    say(absorbSay(r, names.length));
    if (r.need && !PLAN.some(x => x.need)) { toast('Đã đủ source cho mọi cảnh.'); closeModal(); }
  }

  // Video khong tai bang paste-url duoc: `url` la TRANG chua clip (YouTube,
  // trang bao), khong phai file. Phai qua yt-dlp, ma do la mot job co tien do.
  async function takeVideo(m) {
    // Khong con doi hoi yt-dlp nua: server con mot duong lui — boc link
    // mp4/m3u8 ngay trong trang (dung duong article.py van dung cho video
    // trong bai). Bao Viet nhung player qua iframe ma yt-dlp bao
    // "Unsupported URL", nen chan o day la chan nham.
    say('đang tải video...');
    let j;
    try {
      j = await api('/api/src-url', {method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({folder: cur, url: m.url, alt: m.title || ''})});
    } catch (e) { say(e.message); return []; }
    for (;;) {
      await new Promise(r => setTimeout(r, 900));
      let d;
      try { d = await api('/api/job?id=' + j.id); }
      catch (e) { say('mất dấu tiến trình tải.'); return []; }
      if (!$('fsst')) return [];               // popup da dong -> thoi
      if (d.status === 'queued' || d.status === 'running') {
        say(`đang tải video... ${d.progress || 0}%`);
        continue;
      }
      if (d.status !== 'done') {
        say((d.log || []).slice(-1)[0] || 'tải video thất bại.');
        return [];
      }
      const names = (d.outputs || []).map(o => o.name).filter(Boolean);
      if (!names.length) { say('tải video xong nhưng không ra file nào.'); return []; }
      await afterAdd(names);
      return names;
    }
  }

  const takeMedia = m => (m.kind === 'video' ? takeVideo(m)
    : take([{url: m.url, page: m.page || '', alt: m.title || '',
             // `data:` khong dung lam ban du phong duoc — server tai theo URL.
             alts: [m.thumb].filter(t => t && /^https?:/.test(t))}]));

  // Bam mot bai bao -> doc bai do roi hien luoi anh cua no ngay tai cho.
  async function openArt(url, box) {
    box.innerHTML = '<div class="hint">đang đọc bài...</div>';
    let art;
    try {
      art = await api('/api/article-fetch', {method: 'POST',
        headers: {'Content-Type': 'application/json'}, body: JSON.stringify({url})});
    } catch (e) { box.innerHTML = `<div class="hint">${esc(e.message)}</div>`; return; }
    const imgs = art.images || [];
    if (!imgs.length) { box.innerHTML = '<div class="hint">Bài này không có ảnh nào dùng được.</div>'; return; }
    box.innerHTML = `<div class="fsgrid">${imgs.map((im, k) =>
      `<label class="fscell"><input type="checkbox" data-u="${esc(im.url)
          }" data-alt="${esc(im.alt || '')}" checked>
        <img src="/api/article-img?u=${encodeURIComponent(im.url)}&ref=${
          encodeURIComponent(url)}" title="${esc(im.alt || '')}"></label>`).join('')}
      </div><button class="go" style="margin-top:8px" id="fstake">Thêm ảnh đã chọn</button>`;
    // Gui kem `alt`: no la thu duy nhat noi duoc tam nay chup gi, va la thu
    // server dung de ghep anh voi dung doan loi doc.
    box.querySelector('#fstake').onclick = () => take(
      [...box.querySelectorAll('input[data-u]:checked')].map(x => ({
        url: x.dataset.u, page: url, alts: [], alt: x.dataset.alt || ''})), url);
  }

  // Nhan giua o. Mot dong trang thai chung o tren khong noi duoc o NAO —
  // bam bon o roi thi khong biet cai nao vao duoc, cai nao hong.
  function mark(el, txt) {
    let b = el.querySelector('b.tag');
    if (!b) { b = document.createElement('b'); b.className = 'tag'; el.appendChild(b); }
    b.textContent = txt;
  }

  // Mot o trong luoi. Anh va video dung CHUNG mot khuon — thu nguoi dung nhin
  // la tam hinh, khong phai loai file; video chi khac o huy hieu ▶ va do dai.
  function cell(m, k) {
    const vid = m.kind === 'video';
    // Thumbnail PHAI di vong qua server. Tro thang <img src> ra CDN thi trinh
    // duyet khong tai duoc mot tam nao (do that: 60/60 o ket o `complete:false`)
    // — anh cua Bing/CDN bao doi Referer, ma trang nay la 127.0.0.1. Cung bai
    // hoc voi luoi anh cua popup nhap bai.
    //
    // Va KHONG duoc dat loading="lazy": luoi nam trong mot khung cuon rieng
    // ben trong popup, o do bo lazy cua trinh duyet khong bao gio bat — do
    // duoc 60/60 anh ket o `complete:false` trong khi cung URL do nap bang
    // `new Image()` thi ra ngay (nw=474).
    // Thumbnail cua ket qua video Google la mot `data:` URI — no da la anh
    // roi, di vong qua server chi de nhan mot cau "chi nhan link http/https".
    const raw = m.thumb || m.url;
    const th = raw.startsWith('data:') ? raw
      : '/api/article-img?u=' + encodeURIComponent(raw)
        + '&ref=' + encodeURIComponent(m.page || 'https://duckduckgo.com/');
    return `<button class="fscell${vid ? ' isvid' : ''}" data-m="${k}"
      title="${esc(m.title)}${m.w ? ` — ${m.w}×${m.h}` : ''}${
        m.dur ? ` — ${esc(m.dur)}` : ''} · ${esc(m.site)}">
      <img src="${th}">
      ${vid ? `<s>${ic('play')}${esc(m.dur || '')}</s>` : ''}
      <u>${m.year ? `<em>${m.year}</em> ` : ''}${esc(m.site)}</u></button>`;
  }

  function render(j) {
    const out = $('fsout');
    if (!out) return;
    const imgs = j.images || [], vids = j.videos || [];
    const both = imgs.length && vids.length;
    let h = '';
    if (imgs.length || vids.length) {
      if (both) {
        h += `<div class="fstabs">
          <button class="fstab${TAB === 'img' ? ' on' : ''}" data-tab="img">Ảnh<span class="cnt">${imgs.length}</span></button>
          <button class="fstab${TAB === 'vid' ? ' on' : ''}" data-tab="vid">Video<span class="cnt">${vids.length}</span></button>
        </div>`;
      }
      MEDIA = (TAB === 'vid' && vids.length) ? vids : (imgs.length ? imgs : vids);
      h += `<label>${imgs.length ? `${imgs.length} ảnh` : ''}${
        vids.length ? `${imgs.length ? ' · ' : ''}${vids.length} video` : ''
        } — bấm để thêm vào cảnh</label>
        <div class="fsgrid big">${MEDIA.map(cell).join('')}</div>`;
    }
    if ((j.articles || []).length) {
      h += `<label style="margin-top:12px">Không có ảnh nào hợp? ${
        j.articles.length} bài viết — bấm để xem ảnh trong bài</label>
        <div class="fslist">${j.articles.map((a, k) =>
        `<div class="fsrow" data-art="${k}"><b>${esc(a.title || a.url)}</b>
           <span>${esc(a.site)}</span><i>${esc(a.snippet || '')}</i>
           <div class="fsimgs"></div></div>`).join('')}</div>`;
    }
    out.innerHTML = h || '<div class="hint">Không có kết quả nào.</div>';
    out.querySelectorAll('[data-m]').forEach(el => {
      el.onclick = () => {
        if (el.classList.contains('busy')) return;
        const m = MEDIA[+el.dataset.m];
        el.classList.remove('bad', 'got');
        el.classList.add('busy');
        mark(el, m.kind === 'video' ? 'đang tải…' : 'đang tải…');
        // Xep hang: mot cu bam chay tron ven roi moi toi cu sau. Xem `queue`.
        queue(async () => {
          let names = [];
          try { names = await takeMedia(m) || []; }
          catch (e) { say(e.message); }
          // Popup co the da dong / danh sach da ve lai giua chung.
          if (!el.isConnected) return;
          el.classList.remove('busy');
          el.classList.add(names.length ? 'got' : 'bad');
          mark(el, names.length ? '✓ đã thêm' : '✕ hỏng');
        });
      };
    });
    out.querySelectorAll('.fstab').forEach(bt => {
      bt.onclick = () => { TAB = bt.dataset.tab; render(j); };
    });
    out.querySelectorAll('[data-art]').forEach(el => {
      el.onclick = e => {
        if (e.target.closest('.fsimgs')) return;      // bam trong luoi anh thi thoi
        openArt(j.articles[+el.dataset.art].url, el.querySelector('.fsimgs'));
      };
    });
  }

  async function go(q) {
    $('fsgo').disabled = true;
    say('đang tìm...');
    // Lan tim TU DONG luc mo popup mat vai giay. Trong luc do nguoi dung co
    // the da go cau khac — tra ve ma ghi de la chu vua go bien mat.
    const goc = $('fsq').value;
    try {
      const j = await api('/api/find-source', {method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({folder: cur, q: q || ''})});
      FINDQ = {folder: cur, q: j.q};
      if ($('fsq') && $('fsq').value === goc) $('fsq').value = j.q;
      say(`${(j.images || []).length} ảnh · ${(j.videos || []).length} video`
        + ((j.articles || []).length ? ` · ${j.articles.length} bài` : '')
        + (j.warn ? ' · ' + j.warn : ''));
      render(j);
    } catch (e) {
      // Tim hong ma o tu khoa van rong thi khong con gi de sua roi thu lai.
      // Xin rieng cau tim mac dinh de nguoi dung nhin thay minh vua tim gi.
      say(e.message);
      if ($('fsq') && !$('fsq').value.trim()) {
        try {
          const t = await api('/api/search-query?folder=' + encodeURIComponent(cur));
          if ($('fsq')) $('fsq').value = t.q || '';
        } catch (e2) { /* khong xin duoc thi thoi */ }
      }
    }
    $('fsgo').disabled = false;
  }

  const seed = FINDQ.folder === cur ? FINDQ.q : '';
  $('fsq').value = seed;
  $('fsgo').onclick = () => go($('fsq').value.trim());
  $('fsq').onkeydown = e => { if (e.key === 'Enter') $('fsgo').onclick(); };

  // Tim qua extension: trang MO TAB google.com (co &grab=1), content script boc
  // ket qua roi background day ve /api/ext-results; trang nay poll /api/ext-job.
  // DDG van la duong chinh. Mo tab DONG BO trong cua so click de khoi bi chặn
  // popup — khong duoc `await` gi truoc `window.open`.
  async function goGoogle(q) {
    const gg = $('fsgg');
    if (!extReady()) { say(extWhy()); return; }
    q = String(q || '').split(/\s+/).join(' ').trim().slice(0, 220);
    if (!q) { say('Gõ từ khoá tìm trước, hoặc đợi dòng “Đang lấy từ khoá…” điền sẵn.'); return; }
    // `udm=2` / `udm=7` chu KHONG phai `tbm=isch` / `tbm=vid`: Google doi hai
    // cai cu bang mot cu chuyen huong, va cu do vut sach moi tham so no khong
    // biet. Cau tim di bang doan #hash — no song nguyen ven qua chuyen huong,
    // trong khi `grab=1`/`gq` thi bien mat (do that, xem CLAUDE.md).
    const base = 'https://www.google.com/search?q=' + encodeURIComponent(q);
    const tag = '#mtk=' + encodeURIComponent(q);
    window.open(base + '&udm=2' + tag, '_blank');
    window.open(base + '&udm=7' + tag, '_blank');
    gg.disabled = true;
    say('đã mở tab Google tìm ảnh + video — đang chờ kết quả...');
    let r;
    try {
      r = await api('/api/ext-search', {method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({folder: cur, q})});
    } catch (e) { say(e.message); gg.disabled = false; return; }
    const q0 = r.q;
    let done = false, lastSig = '';
    for (let i = 0; i < 90 && !done; i++) {
      await new Promise(res => setTimeout(res, 2000));
      if (!$('fsst')) return;                 // popup da dong -> thoi
      let d;
      try { d = await api('/api/ext-job?q=' + encodeURIComponent(q0)); }
      catch (e) { say('mất dấu job tìm Google.'); break; }
      if (d.status === 'pending') {
        say('đang đợi extension Google (tab đang nạp kết quả)...');
        continue;
      }
      if (d.status === 'none') { say('job tìm Google không còn.'); break; }
      // `partial` = mot trong hai tab da ve. Hien ngay thu dang co roi HOI
      // TIEP — dung lai o day thi ket qua cua tab con lai khong bao gio duoc
      // hien, ma hai tab thi gan nhu khong bao gio ve cung luc.
      done = d.status === 'done';
      const nI = (d.images || []).length, nV = (d.videos || []).length;
      if (done && d.error && !nI && !nV) { say('Google: ' + d.error); break; }
      if (done && !nI && !nV) {
        say('Google không ra kết quả nào (có thể bị CAPTCHA, bấm lại thử).'); break;
      }
      if (!nI && !nV) continue;
      say(`Google · ${nI} ảnh · ${nV} video` + (done ? '' : ' · đang đợi tab còn lại...'));
      // Chi ve lai khi so luong THAT SU doi. Trong luc cho tab con lai, vong
      // nay chay moi 2 giay — ve lai o do la dung lai ca luoi, xoa sach dau
      // ✓/✕ tren nhung o nguoi dung vua bam.
      const sig = nI + '/' + nV;
      if (sig === lastSig) continue;
      lastSig = sig;
      render({images: d.images, videos: d.videos, articles: [], q: q0});
    }
    gg.disabled = !extReady();
  }

  const gg = $('fsgg');
  if (gg) {
    gg.onclick = () => goGoogle($('fsq').value.trim());
    gg.title = extReady() ? 'Tìm bằng Google qua extension' : extWhy();
  }
  $('fsadd').onclick = () => {
    const u = $('fsurl').value.trim();
    if (!u.startsWith('http')) { say('Link không hợp lệ.'); return; }
    $('fsurl').value = '';
    take([u], '');
  };
  go(seed);             // rong = de server dung tieu de bai DANG mo
}

// `only` = chi dat lai chuyen dong cho nhung canh trong tap nay. Dan deu lai
// source thi phan lon canh khong doi file, ma ham nay chon NGAU NHIEN — khong
// loc thi moi lan bam nut la chuyen dong cua ca timeline nhay lung tung, ke ca
// nhung canh nguoi dung vua tu chon kieu.
function artMotions(from, only) {
  if (!PLAN) return;
  PLAN.forEach((s, i) => {
    if (i < (from || 0)) return;
    if (only && !only.has(i)) return;
    if (s.need) { s.motion = 'still'; return; }
    if (VIDS[s.src]) { s.motion = 'still'; return; }
    const menu = MENUS[s.src] || [];
    if (i === 0) {
      const p = firstPan(s.src);
      if (p) { s.motion = p; return; }
      // anh doc: roi ve dung luat cua canh sau
    }
    const rest = menu.filter(m => m !== 'still' && !PAN_H.includes(m));
    const fallback = safeFallbackMotions();
    s.motion = pickOne(rest.length ? rest : (fallback.length ? fallback : ['zoom_in']));
  });
  fixMotions();
}

// Cho de viet lai loi doc ngay luc bam "Ap dung". VAN de trong, va lan nay la
// vinh vien: viec viet lai da chuyen len buoc "Lay bai" (autoRewrite), noi
// nguoi dung con nhin thay va sua duoc. Lam o day thi chu di thang vao
// content_data.txt roi vao TTS ma khong ai kip doc.
async function rewriteScript(text, art) {
  return text;
}

// `pre` la bai DA doc san (duong vao tu o link tren thanh nav) — mo phat la
// hien luon phan xem lai, khong bat doc lai lan hai.
//
// `pendName` co gia tri = chua co folder nao, va bam Ap dung thi SERVER tao
// project ten do. Khong tao truoc khi mo popup: dong popup lai la folder rong
// nam lai ngoai Desktop, ma nguoi dung khong he biet no da duoc tao.
// ====================================================== nhập bài từ Facebook
//
// Facebook không phải một trang báo: article.py chấm điểm mật độ chữ để tìm
// thân bài, mà trang Facebook trả về cho một client chưa đăng nhập gần như
// không có chữ nào. Nên nó đi một cửa riêng — `/api/facebook-fetch` — nhưng
// KẾT QUẢ thì mang đúng khuôn của một bài báo, để dùng lại nguyên popup này.
//
// Sau khi đọc xong caption, có thể còn một bước NỮA và bước đó mới lâu: nghe
// nội dung video rồi (chỉ khi vẫn chưa đủ) xem vài khung hình. Nó chạy theo
// job nên có thanh tiến độ và nút Huỷ, giống hệt bước tải ảnh.

// Cùng luật với is_facebook_url() bên Python: so HOST ĐẦY ĐỦ, không so chuỗi
// con — `"facebook.com" in host` cho `facebook.com.attacker.example` đi qua.
const FB_DOMAINS = ['facebook.com', 'fb.watch', 'fb.com'];

// Link video nền tảng (TikTok / YouTube) dán vào ô "Lấy bài" sẽ đi cửa
// "Giải mã video đối thủ" thay vì đọc như bài báo — video không có tiêu đề +
// nội dung để nhập, mà là thứ để TÌM NGUỒN GỐC bên trong nó.
const VIDEO_HOSTS = ['tiktok.com', 'youtube.com', 'youtu.be',
                     'youtube-nocookie.com'];

function isVideoHost(u) {
  let p;
  try { p = new URL(String(u || '').trim()); } catch (e) { return false; }
  if (p.protocol !== 'http:' && p.protocol !== 'https:') return false;
  const h = p.hostname.toLowerCase().replace(/\.$/, '');
  return VIDEO_HOSTS.some(d => h === d || h.endsWith('.' + d));
}

function isFbUrl(u) {
  let p;
  try { p = new URL(String(u || '').trim()); } catch (e) { return false; }
  if (p.protocol !== 'http:' && p.protocol !== 'https:') return false;
  const h = p.hostname.toLowerCase().replace(/\.$/, '');
  if (!FB_DOMAINS.some(d => h === d || h.endsWith('.' + d))) return false;
  if (h === 'fb.watch' || h.endsWith('.fb.watch')) return true;
  if (/^\/(?:[^/]+\/)?(?:posts|videos|reel|reels|photos|photo)(?:\/|$)|^\/(?:watch|share|story\.php|video\.php|photo\.php|permalink\.php)/i
      .test(p.pathname)) return true;
  return ['story_fbid', 'fbid', 'v'].some(k => p.searchParams.has(k));
}

// Một dòng nói cho người dùng biết BƯỚC NÀO sắp chạy, trước khi nó chạy. Ba
// mức này đúng bằng ba nấc của bậc thang bên server — đừng viết lại chữ ở đây
// mà không sửa video_understand.py cho khớp.
function fbPlanLine(art) {
  const c = (art && art.caption_check) || {};
  if (c.ok) return 'Nội dung bài đã đủ, không cần phân tích video.';
  if ((art.videos || []).length)
    return 'Bài có ít chữ, hệ thống sẽ nghe nội dung video.';
  return 'Bài có ít chữ và không có video — hãy tự viết lời đọc bên dưới.';
}

// Bậc thang đã chạy tới đâu, đọc ngược từ `steps` server trả về. Dùng để nói
// đúng một câu ở dòng trạng thái chứ không đổ cả log kỹ thuật lên mặt người
// dùng.
function fbStepLine(res) {
  const steps = [].concat(...((res && res.per_video) || []).map(r => r.steps || []));
  if (!steps.length) return '';
  if (steps.includes('vision'))
    return 'Video có ít lời nói, hệ thống đã xem các cảnh chính.';
  if (steps.includes('transcription'))
    return 'Đã nghe và chuyển lời nói trong video thành chữ.';
  if (steps.includes('khong_co_audio') || steps.includes('gan_nhu_im_lang'))
    return 'Video không có lời nói.';
  return '';
}

// Kết quả phân tích -> đúng cái khuôn mà popup "Lấy bài" đang dùng. Giữ
// nguyên `art` gốc và chỉ đè hai ô chữ, để mọi thứ khác (ảnh, video, ngày,
// tên nguồn) đi tiếp không đổi.
function fbApply(art, res) {
  const sc = (res && res.script) || null;
  const out = Object.assign({}, art);
  out.fb_evidence = (res && res.evidence) || null;
  out.fb_steps = fbStepLine(res);
  out.fb_needs_review = !!(sc && sc.needs_review) || !sc;
  out.fb_missing = (sc && sc.missing) || [];
  if (sc && sc.script) out.text = sc.script;
  if (sc && sc.hook) out.title = sc.hook;
  // needs_review: KHÔNG đưa một bản do AI đoán vào ô lời đọc. Để lại caption
  // gốc — đó là chữ thật duy nhất đang có — rồi người dùng tự viết tiếp.
  if (out.fb_needs_review) out.text = art.text || art.caption || '';
  return out;
}

// Khối thông báo đặt ngay TRÊN ô lời đọc — chỗ duy nhất người dùng chắc chắn
// nhìn tới trước khi bấm Áp dụng. Ba trạng thái, ba nội dung khác hẳn nhau.
function fbBanner(art) {
  if (!art || art.source !== 'facebook') return '';
  if (art.fb_needs_review) {
    const miss = (art.fb_missing || []).map(m => `<li>${esc(m)}</li>`).join('');
    return `<div class="fbwarn">
      <b>Chưa đủ dữ kiện để viết lời đọc.</b>
      Bài này ít chữ, và nội dung video cũng không cho đủ thông tin để kể lại
      sự việc một cách chắc chắn. Hệ thống <b>không tự viết</b> — bịa ra một
      bản tin từ vài khung hình mờ thì tệ hơn hẳn là nói thẳng ra.
      ${miss ? `<div class="fbmiss">Còn thiếu:<ul>${miss}</ul></div>` : ''}
      <div class="hint">Ô lời đọc bên dưới đang là caption gốc — sửa lại rồi
        bấm <b>Nghe thử</b> hoặc <b>Tạo lại voice</b> khi thấy đủ. Áp dụng lúc
        này chỉ nhập ảnh/video và chữ, không tự tạo Voice.</div></div>`;
  }
  const bits = [];
  if (art.fb_steps) bits.push(art.fb_steps);
  const cap = (FBC && FBC.max_videos) || 2;
  const nv = (art.videos || []).length;
  if (nv > cap) bits.push(`bài có ${nv} video, chỉ nghe ${cap} video đầu`);
  const ev = art.fb_evidence || {};
  if ((ev.audio_transcript || '').length)
    bits.push(`nghe được ${ev.audio_transcript.length} ký tự lời nói`);
  if ((ev.visual_observations || []).length)
    bits.push(`${ev.visual_observations.length} ghi nhận từ hình ảnh`);
  if (!bits.length) bits.push(fbPlanLine(art));
  return `<div class="fbnote">${esc(bits.join(' · '))}</div>`;
}

// Đọc bài + (nếu cần) phân tích video. `say` để gọi ghi trạng thái, `bar` để
// đẩy phần trăm, `onJob` để chỗ gọi cắm nút Huỷ vào đúng job đang chạy.
async function fbRead(url, {say = () => {}, bar = null, onJob = null} = {}) {
  say('đang đọc bài Facebook...');
  const art = await api('/api/facebook-fetch', {method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({url})});
  const plan = fbPlanLine(art);
  const check = art.caption_check || {};
  // Caption đủ VÀ không có khoá AI: vẫn nhập được media + caption, chỉ là
  // không có bản viết lại. Không chặn cả luồng vì một tính năng phụ.
  if (!(FBC && FBC.ai)) {
    say(plan + ' — chưa viết lại được: ' + ((FBC && FBC.ai_why) || 'thiếu khoá API'));
    return Object.assign({}, art, {fb_needs_review: false, fb_missing: [],
                                   fb_steps: '', fb_noai: true});
  }
  // Caption đủ thì job này KHÔNG tải, KHÔNG nghe, KHÔNG xem hình — nhưng vẫn
  // phải chạy, vì chính nó là chỗ viết lời đọc từ gói bằng chứng (prompt riêng
  // cho Facebook, khác REWRITE_SYS của bài báo).
  say(plan + ' đang xử lý...');
  const j = await api('/api/facebook-analyze', {method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({art,
      videos: (art.videos || []).slice(0, (FBC && FBC.max_videos) || 2)})});
  if (onJob) onJob(j.id);
  const res = await new Promise((ok, bad) => {
    let miss = 0, busy = false;
    const tick = setInterval(async () => {
      if (busy) return;
      busy = true;
      try {
        let d;
        try { d = await api('/api/job?id=' + j.id); }
        catch (e) {
          // Một nhịp hỏi hỏng vì mạng chớp không đáng dừng cả vòng — cùng
          // cách chịu lỗi với vòng hỏi của job Nhập bài.
          if (++miss < 6) return;
          clearInterval(tick); bad(e); return;
        }
        miss = 0;
        if (bar) bar(d.progress || 0);
        const tail = (d.log || []).slice(-1)[0] || '';
        if (d.status === 'running' && tail) say(plan + ' · ' + tail);
        if (d.status === 'done' || d.status === 'error' || d.status === 'cancelled') {
          clearInterval(tick);
          const r = await api('/api/facebook-result', {method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({id: j.id})});
          if (d.status === 'cancelled') { bad(new Error('Đã huỷ.')); return; }
          if (d.status === 'error') {
            // Lỗi ở bước VIẾT nhưng đã nghe/xem được thì phần đó vẫn dùng lại
            // được — không bắt chạy lại từ đầu.
            const partial = r.result;
            if (partial && (partial.per_video || []).length) { ok(partial); return; }
            bad(new Error((d.log || []).slice(-1)[0] || 'phân tích thất bại'));
            return;
          }
          ok(r.result || null);
        }
      } finally { busy = false; }
    }, 700);
  });
  if (onJob) onJob(null);
  const out = fbApply(art, res);
  say(fbStepLine(res) || plan);
  return out;
}

function openArticle(pre, pendName) {
  // `let` chu khong `const`: link Facebook chua co tieu de luc mo popup (phai
  // doc xong moi biet), nen ten project du kien duoc dien vao sau khi doc.
  let pend = pendName == null ? null : String(pendName);
  if (!cur && pend === null) { alert('Chọn một thư mục trước.'); return; }
  let ART = null, jobId = null, ARTICLE_VOICE = null;

  openModal('Nhập từ link bài báo hoặc Facebook',
    `<div style="display:flex;gap:8px">
       <input id="aurl" spellcheck="false" style="flex:1;min-width:0"
              placeholder="https://vnexpress.net/... hoặc facebook.com/...">
       <button class="go" id="ago" style="flex:none">Đọc bài</button>
     </div>
     <div class="hint" id="ast" style="margin-top:7px">
       Lấy ảnh, tiêu đề, tên nguồn và nội dung — xem lại rồi mới áp dụng.
       Link Facebook (bài đăng, video, reel, fb.watch) cũng nhập được.
       Link TikTok / YouTube sẽ tự chuyển sang <b>Giải mã video đối thủ</b>
       (tìm nguồn gốc bên trong video).</div>
     <div class="prog" id="afbbar" style="display:none;margin-top:9px"><i></i></div>
     <div id="aform" style="display:none;margin-top:15px"></div>`,
    `<span class="sp"></span>
     <button id="astop" style="display:none">Huỷ</button>
     <button id="aclose" onclick="closeModal()">Đóng</button>
     <button class="go" id="aok" style="display:none">Áp dụng</button>`);

  const pickedURLs = () => [...document.querySelectorAll('#agrid .c.on')]
    .map(el => {
      const im = ART.images[+el.dataset.i];
      // og:image thuong khong co alt. Tieu de bai la fallback co nghia hon
      // ten file CDN, va giup anh mo dau khop doan gioi thieu.
      return Object.assign({}, im, {alt: (im.alt || ART.title || '').trim()});
    });
  // Video giu ca object chu khong chi url: download_videos() con can `kind`
  // va `poster` de biet duong nao ma mo.
  const pickedVids = () => [...document.querySelectorAll('#avid .vrow.on')]
    .map(el => {
      const v = ART.videos[+el.dataset.i];
      return Object.assign({}, v, {alt: (v.alt || v.hint || ART.title || '').trim()});
    });
  // Dong tom tat co HAI cho goi: bam "Doc bai", va bai doc san tu o link tren
  // thanh nav. Viet mot lan de hai cho khong lech nhau.
  const artStat = a => `${a.site || '?'} · ${a.images.length} ảnh · `
    + ((a.videos || []).length ? `${a.videos.length} video · ` : '')
    + `${a.text.length} ký tự`;

  function countSel() {
    const n = pickedURLs().length;
    $('acnt').textContent = n + '/' + ART.images.length;
    if ($('avcnt'))
      $('avcnt').textContent = pickedVids().length + '/' + ART.videos.length;
  }

  function showForm() {
    // Moi bai co mot ban nghe thu rieng; khong duoc mang WAV cua bai truoc sang.
    ARTICLE_VOICE = null;
    const isFb = (ART.source === 'facebook');
    $('aform').style.display = '';
    $('aok').style.display = '';
    const ttsOK = !!(TTS && TTS.ready);
    const aiOK = !!(AI && AI.ready);
    // Moi noi dung tao tu link dung cung giọng nam Thanh; toc do/volume cua
    // luong Nhap bai van giu rieng nhu truoc.
    // voiceSel tu roi ve mot profile dung duoc neu bo voice nay tam thoi thieu.
    const articleProfile = voiceSel('vieneu:Nam Thanh');
    const vopts = !ttsOK ? '' : voiceOptions(articleProfile);
    const canReplace = ttsOK && pend === null && !!cur;
    $('aform').innerHTML =
      `<label>Tiêu đề — chữ trên ảnh hook</label>
       <textarea id="atitle" style="min-height:50px">${esc(ART.title)}</textarea>
       <div style="margin-top:11px"><label>Tên nguồn — vạch "Theo: …"</label>
         <input id="anguon" spellcheck="false" value="${esc(ART.site)}"></div>
       <div style="margin-top:13px"><label>Ảnh — bấm để bỏ hoặc chọn lại
         <span class="hint" id="acnt"></span></label>
         <div class="artg" id="agrid">${ART.images.map((im, i) =>
           `<div class="c on" data-i="${i}" data-u="${esc(im.url)}" title="${esc(im.alt || im.url)}">
              <img src="/api/article-img?u=${encodeURIComponent(im.url)
                }&ref=${encodeURIComponent(ART.url)}" alt="">
              <i>✓</i><s>${i + 1}</s></div>`).join('')
           || '<div class="hint">Không tìm thấy ảnh nào trong bài.</div>'}</div></div>
       ${!(ART.videos || []).length ? '' : `
       <div style="margin-top:13px"><label>Video trong bài — thành cảnh video
         <span class="hint" id="avcnt"></span></label>
         <div id="avid">${ART.videos.map((v, i) => `
           <div class="vrow on" data-i="${i}" title="${esc(v.url)}">
             <i>✓</i>
             <b>▶</b>
             <span>${esc(v.kind === 'iframe' ? 'Video nhúng' : 'Video')} · ${
               esc(shortHost(v.url))}</span>
           </div>`).join('')}</div>
         <div class="hint" style="margin-top:6px">Chỉ tải khi bấm Áp dụng —
           video nặng hơn ảnh nhiều, bỏ tích cái nào không cần.</div></div>`}
       ${fbBanner(ART)}
       <div style="margin-top:13px"><label>Lời đọc — sửa lại trước khi tạo giọng</label>
         <textarea id="atext" style="min-height:150px">${esc(ART.text)}</textarea>
         <div class="airow">
           <div class="voiceacts">
             <button class="sm go voiceact" id="atry" ${ttsOK ? '' : 'disabled'}
               title="Tạo bản tạm để nghe; nếu project đang mở thì xóa voice cũ ngay">${ic('play')} Nghe thử</button>
             <button class="sm voiceact" id="arevoice" ${canReplace ? '' : 'disabled'}
               title="${canReplace
                 ? 'Xóa ngay mọi voice cũ, không backup, rồi tạo một voice mới'
                 : 'Chỉ tạo lại được khi đang nhập vào một project đã mở'}">${ic('refresh')} Tạo lại voice</button>
             <span class="hint" id="avost"></span>
             <audio id="atryaudio" preload="none"></audio>
           </div>
           <span class="hint" id="aist"></span>
           <button class="sm btnic" id="aiundo" style="display:none"
             title="Trả tiêu đề và lời đọc về đúng chữ lấy từ bài gốc"
             >${ic('undo')} bản gốc</button>
           <button class="sm btnic" id="airw" style="display:none"
             title="Cho AI viết lại tiêu đề và lời đọc một lần nữa"
             >${ic('wand')} AI viết lại</button>
         </div>
         ${aiOK ? '' : `<div class="hint" style="margin-top:5px">Chưa viết lại được: ${
            esc(AI ? AI.why : 'không rõ')}</div>`}</div>
       <div class="artw">
         <label><input type="checkbox" id="awhook" checked> điền chữ hook</label>
         <label><input type="checkbox" id="awng" checked> điền vạch nguồn</label>
       </div>
       ${ttsOK ? `
       <div style="margin-top:12px"><label>Giọng đọc · cố định cho nội dung từ link</label>
         <select id="awprof" style="width:100%" disabled>${vopts}</select></div>
       <div class="voice-create-settings">
         <div><label>Tốc độ đọc</label>
           <div class="knob">
             <input type="range" id="awspd" min="0.5" max="2" step="0.05" value="1.2">
             <input type="number" id="awspdn" min="0.5" max="2" step="0.05" value="1.2">
             <span class="hint">× tốc độ gốc</span>
           </div>
         </div>
         <div><label>Âm lượng đọc</label>
           <div class="knob">
             <input type="range" id="awdb" min="-12" max="6" step="1" value="6">
             <input type="number" id="awdbn" min="-12" max="6" step="1" value="6">
             <span class="hint">dB · 0 = chuẩn −16 LUFS</span>
           </div>
         </div>
       </div>
       <div class="hint" style="margin-top:7px">Không cần nghe thử: bấm Áp dụng sẽ tự tạo Voice. Nếu đã nghe thử, đúng bản cuối cùng sẽ được đưa vào timeline.</div>` : ''}
       ${ttsOK ? '' : `<div class="hint" style="margin-top:7px">Chưa tạo được giọng: ${
          esc(TTS ? TTS.why : 'không rõ')}</div>`}
       <div class="warn">Nội dung là của báo gốc — viết lại trước khi đăng.</div>
       <div class="prog" id="abar" style="display:none;margin-top:11px"><i></i></div>`;

    document.querySelectorAll('#agrid .c').forEach(el => {
      // Anh nao trinh duyet khong tai duoc thi bo chon va khoa lai: tai ve
      // cung se hong y het, cho tich vao chi de nguoi dung doi mot lan roi
      // nhan bao loi.
      el.querySelector('img').onerror = () => {
        el.classList.remove('on'); el.classList.add('bad'); countSel();
      };
      el.onclick = () => {
        if (el.classList.contains('bad')) return;
        el.classList.toggle('on'); countSel();
      };
    });
    document.querySelectorAll('#avid .vrow').forEach(el => {
      el.onclick = () => { el.classList.toggle('on'); countSel(); };
    });
    countSel();
    // Bài Facebook đã có lời đọc do chính bậc thang phân tích viết ra (prompt
    // riêng, ăn theo gói bằng chứng). Chạy autoRewrite() ở đây là viết lại
    // một lần nữa trên chính bản vừa viết — vừa mất thêm nửa phút vừa để AI
    // diễn dịch lên trên một bản đã diễn dịch, tức xa nguồn thêm một bước.
    if (isFb) {
      const st = $('aist');
      if (st) {
        const m = ART.fb_noai
          ? ((FBC && FBC.ai_why) || 'chưa cấu hình khoá API')
          : (ART.fb_steps || 'lời đọc đã viết từ nội dung bài.');
        st.textContent = m; st.title = m;
      }
      // Vẫn để nút "AI viết lại" — người dùng có thể sửa tay rồi muốn một lượt
      // nữa. Nó dùng REWRITE_SYS như bài báo, đó là đúng: lúc đó đầu vào đã là
      // một bản lời đọc chứ không còn là gói bằng chứng.
      const rw = $('airw');
      if (rw && AI && AI.ready) { rw.style.display = ''; rw.onclick = () => { if (!AIRUN) doRewrite(); }; }
    } else autoRewrite();     // khong await: form hien ra ngay, chu thay sau
    if (ttsOK) {
      const speedSl = $('awspd'), speedNb = $('awspdn');
      speedSl.oninput = () => {
        speedNb.value = speedSl.value;
        // bindVoiceFlow theo doi o number; phat event de speed moi huy preview cu.
        speedNb.dispatchEvent(new Event('input'));
      };
      speedNb.oninput = () => {
        const v = Math.max(.5, Math.min(2, parseFloat(speedNb.value) || 1.2));
        speedSl.value = speedNb.value = v;
      };
      const dbSl = $('awdb'), dbNb = $('awdbn');
      const syncArticleDb = v => {
        const n = Math.max(-12, Math.min(6, parseFloat(v) || 0));
        dbSl.value = dbNb.value = n;
        $('atryaudio').volume = previewGain(n);
      };
      dbSl.oninput = () => syncArticleDb(dbSl.value);
      dbNb.oninput = () => syncArticleDb(dbNb.value);
      syncArticleDb(6);
    }
    bindVoiceFlow({
      text: 'atext', profile: 'awprof', listen: 'atry', remake: 'arevoice',
      status: 'avost', audio: 'atryaudio', speed: 'awspdn',
      locks: ['aok', 'ago'],
      canReplace, clearOnPreview: canReplace,
      onInvalidate: () => { ARTICLE_VOICE = null; },
      onPreviewCleared: () => { ARTICLE_VOICE = null; },
      onReady: info => { if (info.mode === 'preview') ARTICLE_VOICE = info; }
    });
  }

  // Bản chữ ngay trước lần viết lại gần nhất. Bấm nút là đè hẳn lên ô "Lời
  // đọc" — không giữ lại thì viết ra một bản dở là mất luôn bài đã lấy về,
  // muốn có lại phải đọc bài từ đầu.
  let AIPREV = null;
  // Lượt viết lại ĐANG chạy, hoặc null. Bấm "Áp dụng" giữa chừng thì phải đợi
  // nó xong rồi mới đọc hai ô chữ — không thì bài đi vào TTS là bản chưa viết
  // lại, mà vài giây sau AI trả về thì cũng không còn chỗ nào nhận nữa.
  let AIRUN = null;

  // Vet sang chay ngang HAI o chu trong luc AI dang viet. Kem `readonly`: mot
  // luot mat 10-30 giay, go trong do la go vao thu sap bi de len — chan lai
  // thi khong ai mat cong go mot doan roi thay no bien mat.
  function aiBusy(on) {
    ['atitle', 'atext'].forEach(id => {
      const el = $(id);
      if (!el) return;
      el.classList.toggle('aiload', on);
      el.readOnly = on;
    });
  }

  // Viet lai NGAY sau khi doc xong bai — ca TIEU DE lan LOI DOC. Chay tu dong,
  // va con MOT nut bam tay: sau khi bam "bản gốc" thi nut "AI viết lại" hien
  // ra de chay lai luot khac (ban dau tu viet ra khong vua y thi phai co duong
  // quay lai, khong bat doc lai ca bai tu link).
  //
  // Lam o day chu KHONG phai luc bam "Ap dung": o day nguoi dung van con nhin
  // thay, sua duoc, va bam "bản gốc" de lay lai chu goc. Viet lai luc Ap dung
  // thi chu di thang vao content_data.txt roi vao TTS ma khong ai kip doc —
  // do dung la ly do rewriteScript() van de trong tu truoc toi nay.
  //
  // Hai luot Gemini PHAI chay tuan tu. Google AI Studio free tier gioi han
  // RPM; chay song song o day tung tao burst 429 khi luong nhap bai cung dang
  // dung chung khoa. Server con co khoa + gian nhip de chan cac tab khac.
  // Nguyen van bai vua doc ve. Giu lai de biet o chu CON LA ban goc hay da
  // qua AI — AGENTS.md muc 7 cam doc nguyen van bai bao thanh loi doc.
  let ARAW = '';

  function autoRewrite() {
    const st = $('aist'), un = $('aiundo'), rw = $('airw');
    if (!st) return;
    ARAW = ($('atext') ? $('atext').value : '').trim();
    // Hang chi cao mot dong, nen chu day du phai co o title moi doc het duoc.
    const say = m => { st.textContent = m; st.title = m; };
    un.onclick = () => {
      if (!AIPREV || AIRUN) return;
      $('atitle').value = AIPREV.title;
      $('atext').value = AIPREV.text;
      $('atext').dispatchEvent(new Event('input'));
      AIPREV = null;
      un.style.display = 'none';
      // Tra lai duong chay lai: bay gio hai o dang la ban goc cua bai, muon
      // co ban AI thi khong con cach nao khac ngoai nut nay.
      rw.style.display = (AI && AI.ready) ? '' : 'none';
      say('đã trả về bản gốc của bài.');
    };
    rw.onclick = () => { if (!AIRUN) doRewrite(); };
    doRewrite();
  }

  function doRewrite() {
    if (AIRUN) return AIRUN;
    AIRUN = (async () => {
      const st = $('aist'), un = $('aiundo'), rw = $('airw');
      const say = m => { if ($('aist')) { st.textContent = m; st.title = m; } };
      if (!(AI && AI.ready)) { say(AI ? AI.why : 'chưa cấu hình khoá API'); return; }
      const tIn = $('atitle').value.trim(), sIn = $('atext').value.trim();
      if (!tIn && !sIn) return;
      const goc = {title: $('atitle').value, text: $('atext').value};
      un.disabled = true;
      rw.style.display = 'none';
      aiBusy(true);
      say('AI đang viết lại tiêu đề và lời đọc — thường 10-30 giây...');
      // Moi luot mat 10-60 giay. Ket noi dut giua chung (may ngu, doi wifi,
      // server vua nap lai) tra ve TypeError "Failed to fetch" — thu lai MOT lan
      // truoc khi bao hong; loi cua API (400, het han muc) thi khong thu lai,
      // goi lai cung ra dung the.
      const call = async (kind, text, title) => {
        if (!text) return null;
        const body = JSON.stringify({kind, text, title,
                                     site: $('anguon').value.trim()});
        const o = {method: 'POST', headers: {'Content-Type': 'application/json'}, body};
        try {
          return await api('/api/article-rewrite', o);
        } catch (e) {
          if (!(e instanceof TypeError)) throw e;
          await new Promise(r => setTimeout(r, 1200));
          return api('/api/article-rewrite', o);
        }
      };
      // Tuan tu nhung van giu semantics allSettled: hook loi khong duoc ngan
      // luot script. _gemini_call tren server tu chen 4 giay giua hai request.
      const settled = async fn => {
        try { return {status: 'fulfilled', value: await fn()}; }
        catch (reason) { return {status: 'rejected', reason}; }
      };
      const rt = await settled(() => call('hook', tIn, sIn.slice(0, 1200)));
      const rs = await settled(() => call('script', sIn, tIn));
      if (!$('aist')) return;                 // popup da dong giua chung
      aiBusy(false);
      const bao = [];
      if (rt.status === 'fulfilled' && rt.value && rt.value.text) {
        $('atitle').value = rt.value.text;
        bao.push(`tiêu đề ${tIn.length} → ${rt.value.text.length} ký tự`);
      } else if (rt.status === 'rejected') bao.push('tiêu đề lỗi: ' + rt.reason.message);
      if (rs.status === 'fulfilled' && rs.value && rs.value.text) {
        $('atext').value = rs.value.text;
        $('atext').dispatchEvent(new Event('input'));
        bao.push(`lời đọc ${sIn.length} → ${rs.value.text.length} ký tự`
          + (rs.value.marks ? ` · đánh dấu ${rs.value.marks} đoạn` : ''));
      } else if (rs.status === 'rejected') bao.push('lời đọc lỗi: ' + rs.reason.message);
      const xong = (rt.status === 'fulfilled' && rt.value)
                || (rs.status === 'fulfilled' && rs.value);
      if (xong) { AIPREV = goc; un.style.display = ''; }
      // Hong ca hai ben thi cung phai co duong bam lai — thu lai mot lan nua
      // thuong an, nhat la khi loi la dut ket noi.
      else rw.style.display = '';
      un.disabled = false;
      say(bao.join(' · ') || 'không viết lại được.');
    })().finally(() => { AIRUN = null; if ($('atitle')) aiBusy(false); });
    return AIRUN;
  }

  $('ago').onclick = async () => {
    AIPREV = null;
    const url = $('aurl').value.trim();
    if (!url.startsWith('http')) { $('ast').textContent = 'Link không hợp lệ.'; return; }
    // Link TikTok/YouTube = video đối thủ: vao thang timeline (kieu job Nhap
    // bai tu Telegram), moi buoc chay realtime tren dock.
    if (isVideoHost(url)) {
      closeModal();
      startCompetitorTimeline(url);
      return;
    }
    $('ago').disabled = true;
    $('ast').textContent = 'đang đọc bài...';
    // Link Facebook đi cửa riêng, và bước đọc của nó có thể kéo dài vài phút
    // (tải video, nghe nội dung) — nên nó mượn luôn thanh tiến độ và nút Huỷ
    // của bước tải ảnh thay vì đứng im ở một dòng chữ.
    const fb = isFbUrl(url);
    if (fb && !(FBC && FBC.ready)) {
      $('ast').textContent = (FBC && FBC.why) || 'Chưa nhập được bài Facebook.';
      $('ago').disabled = false;
      return;
    }
    if (fb) {
      // Mượn luôn thanh tiến độ của bước tải ảnh: bước đọc Facebook có thể
      // mất vài phút, để một dòng chữ đứng im ở đó thì không phân biệt được
      // với máy treo.
      $('afbbar').style.display = ''; $('afbbar').firstChild.style.width = '0%';
      $('astop').style.display = ''; $('aclose').style.display = 'none';
      modalBusy(true);
    }
    try {
      ART = fb
        ? await fbRead(url, {
            say: m => { if ($('ast')) $('ast').textContent = m; },
            bar: v => { const b = $('afbbar');
                        if (b) b.firstChild.style.width = v + '%'; },
            onJob: id => { jobId = id; }})
        : await api('/api/article-fetch', {method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({url})});
      if (!$('ast')) return;                 // popup đã đóng giữa chừng
      if (pend !== null && !pend) pend = ART.title || '';
      $('ast').textContent = fb ? (ART.fb_steps || fbPlanLine(ART)) : artStat(ART);
      showForm();
    } catch (e) { if ($('ast')) $('ast').textContent = e.message; }
    finally {
      if (fb) {
        modalBusy(false); jobId = null;
        const st = $('astop'), cl = $('aclose'), bar = $('afbbar');
        if (st) st.style.display = 'none';
        if (cl) cl.style.display = '';
        if (bar) bar.style.display = 'none';
      }
      if ($('ago')) $('ago').disabled = false;
    }
  };

  $('aok').onclick = async () => {
    // Bam Ap dung trong luc AI con dang viet: doi cho xong roi moi doc hai o
    // chu. Doc truoc thi bai di vao TTS la ban CHUA viet lai, ma vai giay sau
    // AI tra ve cung khong con cho nao nhan nua.
    if (AIRUN) {
      $('aok').disabled = true; $('ago').disabled = true;
      $('ast').textContent = 'đang chờ AI viết lại xong...';
      try { await AIRUN; } catch (e) { /* doRewrite() tu bao loi o hang cua no */ }
      if (!$('atext')) return;              // popup da dong giua chung
      $('aok').disabled = false; $('ago').disabled = false;
    }
    const imgs = pickedURLs(), vids = pickedVids();
    const title = $('atitle').value.trim(), ng = $('anguon').value.trim();
    const wantHook = $('awhook').checked, wantNg = $('awng').checked;
    const previewJob = ARTICLE_VOICE && ARTICLE_VOICE.mode === 'preview'
      ? ARTICLE_VOICE.job : '';
    const profile = $('awprof') ? $('awprof').value : '';
    const speed = Math.max(.5, Math.min(2,
      parseFloat($('awspdn') && $('awspdn').value) || 1.2));
    const voiceDb = Math.max(-12, Math.min(6,
      parseFloat($('awdbn') && $('awdbn').value) || 0));
    // Bài Facebook chưa đủ dữ kiện thì KHÔNG tự tạo Voice. Media và chữ vẫn
    // được nhập — người dùng sửa lời đọc rồi bấm "Tạo lại voice" ở timeline.
    // Đây là acceptance criterion, không phải một lựa chọn giao diện.
    const fbReview = !!(ART && ART.fb_needs_review);
    const autoTts = !previewJob && !fbReview;
    let text = $('atext').value.trim();
    if (!text) {
      $('ast').textContent = 'Chưa có lời đọc để tạo Voice.';
      $('atext').focus();
      return;
    }
    // AI viet lai HONG thi truoc day o chu giu nguyen van bai bao, va bam Ap
    // dung la ban do di thang vao TTS — video doc y nguyen bai bao, dung dieu
    // AGENTS.md muc 7 cam. Loi cua doRewrite() chi hien mot dong nho o hang
    // trang thai, rat de khong ai nhin thay.
    //
    // Chan o day, va chan bang mot cau hoi chu khong bang mot loi cung: nguoi
    // dung dang ngoi truoc man hinh, ho co quyen quyet dinh dung nguyen van —
    // nhung phai la mot lua chon co y thuc, khong phai mot cai truot im lang.
    if (autoTts && ARAW && text === ARAW) {
      const nhac = 'Lời đọc vẫn đang là NGUYÊN VĂN bài báo — AI viết lại chưa '
        + 'chạy được.\n\nBấm “AI viết lại” để thử lại, hoặc tự sửa lời đọc.'
        + '\n\nVẫn muốn đọc nguyên văn bài báo?';
      if (!confirm(nhac)) {
        $('ast').textContent = 'Chưa Áp dụng: lời đọc còn là nguyên văn bài báo.';
        if ($('airw')) $('airw').style.display = '';
        return;
      }
    }
    if (autoTts && !(TTS && TTS.ready)) {
      $('ast').textContent = 'Chưa thể Áp dụng: ' + (TTS ? TTS.why : 'TTS chưa sẵn sàng.');
      return;
    }
    // Bàn dựng trắng thì tính lại timing cả track khi xong; đã có cảnh sẵn thì
    // chỉ nối thêm, không đụng vào chỗ đặt của mấy layer kia.
    const fresh = pend !== null || !PLAN || !PLAN.length;
    const stop = () => {                 // tra popup ve trang thai sua duoc
      modalBusy(false); jobId = null;
      $('aok').disabled = false; $('ago').disabled = false;
      $('astop').style.display = 'none'; $('aclose').style.display = '';
      $('abar').style.display = 'none';
    };
    $('aok').disabled = true; $('ago').disabled = true;
    $('abar').style.display = '';
    // Dang chay thi khoa popup: khong Esc, khong nut Dong. Dong giua chung thi
    // vong hoi tien do mat cho ghi ma job van chay tiep o server.
    modalBusy(true);
    $('astop').style.display = ''; $('aclose').style.display = 'none';
    const what = vids.length ? 'ảnh và video' : 'ảnh';
    $('ast').textContent = `đang tải ${what} — xong là vào bàn dựng, `
      + (fbReview ? 'chưa tạo Voice (thiếu dữ kiện) — sửa lời đọc rồi tự tạo...'
         : previewJob ? 'voice nghe thử được đưa vào ở đó...'
                      : 'giọng đọc chạy tiếp ở đó...');
    try {
      text = await rewriteScript(text, ART);
      // `project` thay cho `folder`: server tao folder va lam chu no, bam Huy
      // la no xoa lai duoc. Xem don_job() ben webui.py.
      const where = pend === null ? {folder: cur} : {project: pend};
      const j = await api('/api/article-import', {method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({...where, url: ART.url, images: imgs,
          videos: vids,
          want: {title, caption: title,
                 // Ngay dang bai -> [NGAY] trong content_data.txt. Bo tim
                 // source dua vao no de biet "gan ngay bai" la gan bao gio.
                 date: (ART && ART.date) || '',
                 hook: wantHook ? title : '', nguon: wantNg ? ng : '',
                 script: text, tts: autoTts, profile, speed,
                 voice_db: voiceDb,
                 // Chỉ bật matcher đoạn video khi Facebook đã có lời đọc đủ
                 // tin cậy. Server vẫn có gate riêng, nên bài thường/media-only
                 // không thể vô tình phát sinh nhiều lượt phân tích API.
                 smart_match: ART.source === 'facebook' && !fbReview,
                 // Hồ sơ phân tích Facebook -> `<project>/_facebook/`. Chỉ gửi
                 // metadata; transcript và mô tả hình server đọc lại từ staging
                 // của chính nó, không đẩy qua lại qua trình duyệt.
                 fb: ART.source === 'facebook' ? {
                   url: ART.url, canonical: ART.canonical || ART.url,
                   title: ART.title, site: ART.site,
                   page_name: ART.page_name || '', date: ART.date || '',
                   post_id: ART.post_id || '', caption: ART.caption || '',
                   text: ART.text || '', source: 'facebook',
                   caption_check: ART.caption_check || {}} : null,
                 preview_job: previewJob}})});
      jobId = j.id;
      // Backend da nhan job co quyen xoa voice cu. Xoa state UI ngay de mot
      // autosave tre khong lam clip cu song lai trong luc TTS dang chay.
      if (autoTts && pend === null) clearVoiceUi();
      // Job Nhap bai co HAI chang, va chang sau khong con gi de xem trong
      // popup: tai media (nhanh) roi doc giong (lau nhat ca luot). `media_done`
      // la moc ban giao — den do la dong popup, mo folder ra thanh ban dung, va
      // de giong doc chay tiep voi dung clip cho cua track Giong.
      const willVoice = autoTts || !!previewJob;
      let entered = false, busy = false, miss = 0;

      const enterDeck = async d => {
        const names = (d.outputs || []).filter(o => o.kind !== 'voice')
          .map(o => o.name).filter(Boolean);
        modalBusy(false); closeModal();
        // Nhan job vao bo trang thai chung TRUOC khi doi folder — xem
        // adoptArticleJob() ve chuyen reattachJob() cuop job.
        adoptArticleJob(j.id, j.folder || cur, d.progress || 0, willVoice);
        // Folder do server vua tao -> mo no ra truoc khi nap plan.
        if (j.folder && j.folder !== cur) await gotoFolder(j.folder, j.parent);
        curInfo = await api('/api/folder?path=' + encodeURIComponent(cur));
        // Dong bo dung gia tri cuoi popup sang lan mo Voice tu timeline.
        curInfo.script = text;
        curInfo.script_profile = profile;
        curInfo.script_speed = speed;
        VOICEDB = voiceDb;
        if (fresh && curInfo.sources.length) {
          // Chua co giong nen do dai canh o day chi la cach chia mac dinh cua
          // auto_plan(); giong doc xong thi finishDeck() chia lai theo no.
          await loadPlan(true);
          artMotions(0);
        } else if (names.length) {
          await appendSrc(names);
          artMotions(PLAN.length - names.length);
        }
        if (wantHook && title && HOOK && HOOK.ready) await applyHook(title, HTPL);
        if (wantNg && ng && NGUON && NGUON.ready) await applyNguon(ng, NGBO);
        SEL = 0; SELKIND = 'scene';
        drawAll(); savePlanSoon();
      };

      const finishDeck = async d => {
        const outputs = d.outputs || [];
        const madeVoice = outputs.find(o => o.kind === 'voice');
        let nTx = 0, nNeed = 0, lay = null;
        if (madeVoice) {
          await refreshAudioInfo();
          addAudioClip('voice', madeVoice);
          // Gio moi biet giong dai bao nhieu — track Canh chinh chia lai theo
          // no, dung viec loadPlan(true) van lam hoi con ngoi doi trong popup.
          // retime() chi dung DO DAI, khong dung danh sach canh lan chuyen dong
          // artMotions() vua dat. Da co canh san thi khong duoc cham toi.
          if (fresh && PLAN.length) retime();
          // Timeline tra ve la da co san the chu, khong qua buoc duyet ghost.
          // Phai dat TRUOC /api/article-timeline: mep bat dau cua the chu la
          // mot moc cat duoc uu tien, server can chung de chia canh.
          nTx = await autoTextFromMarks();
          // MOT lan goi cho ca chuoi buoc 2 → 6, dung cung ham voi che do tu
          // dong (`build_article_timeline`): tim source theo chu de bai, cat
          // canh theo ranh gioi cau cua giong doc, AI dat hang anh cho tung o
          // do, lap not o do bang anh da co, roi dat chuyen dong.
          //
          // Truoc day day la BA lan goi rieng o day cong ba ham JS
          // (expandWebArticleSources / sceneSourceFill / artMotions) viet lai
          // dung nhung luat da co ben Python. Cung mot bai di hai duong ra hai
          // timeline khac nhau, va moi lan sua luat phai nho sua ca hai chO.
          if (fresh && PLAN.length) {
            const media = outputs.filter(o => o.kind !== 'voice' && o.name);
            const voiceTotal = Math.max(0, +(curInfo && curInfo.voice_dur)
                                           || VTOTAL || 0);
            try {
              toast('Đang tìm source và dựng timeline theo lời đọc...');
              lay = await api('/api/article-timeline', {method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({folder: cur, plan: PLAN, media,
                  text: TX.map(c => ({at: c.at})),
                  title: (ART && ART.title) || '',
                  when: (ART && ART.date) || '',
                  voice_total: voiceTotal})});
              if (Array.isArray(lay.scenes) && lay.scenes.length) {
                // Server vua tai them anh va vua dat chuyen dong — nap lai
                // danh sach file TRUOC khi ve, va KHONG goi artMotions() nua
                // (goi la ghi de dung phan server vua dat).
                curInfo = await api('/api/folder?path=' + encodeURIComponent(cur));
                const pd = await api('/api/plan?path=' + encodeURIComponent(cur));
                MENUS = pd.menus; ALLM = pd.all; VIDS = pd.vids || {};
                ZOOM = pd.zoom || {}; BVIDS = pd.bvids || {};
                PLAN = lay.scenes;
                nNeed = PLAN.filter(x => x.need).length;
              }
            } catch (e) {
              // Khong co timeline (voice tu tai len, hoac phan tich hong) thi
              // van con duong cu: cat theo mep the chu.
              toast('Chưa chia được cảnh theo lời đọc: ' + e.message);
              if (nTx) nNeed = cutScenesToText();
            }
          } else if (nTx) {
            nNeed = cutScenesToText();
          }
        }
        drawAll(); savePlanSoon();
        const bits = [];
        if (nTx) bits.push(`Đã đặt ${nTx} thẻ chữ`);
        if (lay && lay.scenes) bits.push(`${lay.scenes.length} cảnh theo lời đọc`);
        // `filled` = so o khong xin duoc anh rieng nen phai lap bang anh da co
        // trong project. Noi ra chu khong im lang: day la nhung canh dang duoc
        // dung tam mot tam anh khong phai cua no.
        if (lay && lay.filled) bits.push(`${lay.filled} cảnh lấp bằng ảnh sẵn có`);
        if (nNeed) bits.push(`${nNeed} ô cần thêm source`);
        if (bits.length) toast(bits.join(' · ') + ' — xoá cái không cần.');
      };

      const tick = setInterval(async () => {
        if (busy) return;                    // nhip truoc con dang chay
        busy = true;
        try {
          // Chua vao ban dung ma popup da bien mat (F5, hoac loi o cho khac)
          // thi thoi — job van chay tiep va /api/jobs se noi lai duoc.
          if (!entered && !$('abar')) { clearInterval(tick); return; }
          let d;
          try { d = await api('/api/job?id=' + j.id); }
          catch (e) {
            // Mot nhip hoi hong (mang chop nhoang) khong dang dung ca vong.
            if (++miss < 6) return;
            clearInterval(tick);
            if (entered) {
              releaseArticleJob('error', e.message);
              toast('Mất liên lạc với tiến trình nhập bài.');
            } else { stop(); $('ast').textContent = e.message; }
            return;
          }
          miss = 0;
          if (!entered && $('abar'))
            $('abar').firstChild.style.width = (d.progress || 0) + '%';
          const hong = d.status === 'error' || d.status === 'cancelled';
          if (!entered && !hong && (d.media_done || d.status === 'done')) {
            entered = true;
            try { await enterDeck(d); }
            catch (e) {
              clearInterval(tick);
              toast('Không mở được bàn dựng: ' + e.message);
              return;
            }
          }
          if (entered && !hong) { JOB_PROGRESS = d.progress || 0; paintJobUi(); }
          if (d.status === 'done') {
            clearInterval(tick);
            if (entered) {
              releaseArticleJob('done', willVoice ? 'đã tạo voice' : '');
              try { await finishDeck(d); }
              catch (e) { toast(e.message); }
            }
          } else if (hong) {
            clearInterval(tick);
            const tail = (d.log || []).slice(-1)[0] || 'nhập thất bại';
            if (entered) {
              // Da ban giao folder thi huy chi con nghia "thoi khong doc giong
              // nua" — anh va bai da nhap van nam nguyen (xem don_job/kept).
              releaseArticleJob(d.status, tail);
              toast(d.status === 'cancelled'
                ? 'Đã dừng đọc giọng — ảnh và bài đã nhập vẫn còn.'
                : 'Không tạo được giọng: ' + tail);
            } else {
              stop();
              $('ast').textContent = d.status === 'cancelled'
                ? 'Đã huỷ — không để lại file nào. Sửa lại rồi áp dụng tiếp.'
                : tail;
            }
          }
        } finally { busy = false; }
      }, 700);
    } catch (e) {
      stop(); $('ast').textContent = e.message;
    }
  };

  // Huy: bao server dung, roi de vong hoi o tren nhan trang thai 'cancelled'.
  // Khong tu dong popup — nguoi dung vua sua ca loi doc lan lua chon anh o day,
  // huy mot lan tai anh khong phai la vut het cong do di.
  $('astop').onclick = async () => {
    if (!jobId) return;
    $('astop').disabled = true;
    $('ast').textContent = 'đang huỷ...';
    try { await api('/api/cancel?id=' + jobId, {method: 'POST'}); }
    catch (e) { $('ast').textContent = e.message; }
    $('astop').disabled = false;
  };
  if (pre) {
    ART = pre;
    $('aurl').value = pre.url;
    $('ast').textContent = artStat(pre);
    showForm();
  // Hen 30ms roi moi focus, nen phai kiem lai: popup co the da dong truoc do
  } else setTimeout(() => { const el = $('aurl'); if (el) el.focus(); }, 30);
}

// -------------------------------------------- Home Desktop + tao project
// Home CHINH LA workspace khi chua mo project, khong phai popup trung gian.
// Moi lan vao Home quet lai Desktop va ve toan bo project hop le thanh luoi.
let HOMESEQ = 0, HOMETIMER = null;

function homeBusyState(wrap, x) {
  const lock = x.automation || {}, busy = !!lock.locked;
  wrap.classList.toggle('automation-busy', busy);
  const status = wrap.querySelector('.homeautostatus');
  if (status) {
    status.hidden = !busy;
    const stage = String(lock.stage || '').trim();
    status.innerHTML = busy
      ? `<i></i><span>Hệ thống đang tạo tự động tin này${stage ? ' · ' + esc(stage) : ''}</span>`
        + `<b>${Math.max(0, Math.min(100, +lock.progress || 0))}%</b>` : '';
  }
  wrap.querySelectorAll('.homeaction').forEach(b => { b.disabled = busy; });
}

// The CHO cho job tu dong chua kip tao folder.
//
// Folder chi ra doi o `new_project()`, tuc sau khi doc bai va sau CA HAI luot
// AI viet lai. Truoc day trong khoang do Home khong ve gi ca: bam "Tạo video"
// xong la mot luoi rong, khong the biet link da vao hay bi nuot.
function paintPendingCards(rows) {
  const box = $('homeprojects');
  if (!box) return;
  const want = new Map((rows || []).map(x => [x.id, x]));
  box.querySelectorAll('.homeitem[data-job]').forEach(el => {
    if (!want.has(el.dataset.job)) el.remove();
  });
  // Luoi dang trong (chua co project nao) thi bo dong "chua co project" di,
  // khong thi the cho nam lac long ben duoi mot cau noi khong con dung.
  if (want.size) {
    const empty = box.querySelector('.homeempty');
    if (empty) empty.remove();
  }
  want.forEach((x, id) => {
    let el = box.querySelector(`.homeitem[data-job="${id}"]`);
    if (!el) {
      el = document.createElement('div');
      el.className = 'homeitem automation-busy';
      el.dataset.job = id;
      el.innerHTML = `<div class="homecard pendingcard"><div class="homepreview">
          <span class="homeautostatus"></span></div>
        <div class="homecardbody"><span class="homename">Đang tạo tự động…</span>
          <span class="homepath">chưa tạo project</span>
          <span class="homemeta"></span></div></div>`;
      box.prepend(el);
    }
    const pct = Math.max(0, Math.min(100, +x.progress || 0));
    el.querySelector('.homeautostatus').innerHTML =
      `<i></i><span>${esc(x.stage || 'Đang chuẩn bị')}</span><b>${pct}%</b>`;
    el.querySelector('.homemeta').textContent =
      x.link_kind === 'video' ? 'video đối thủ'
      : x.link_kind === 'facebook' ? 'bài Facebook' : 'bài báo';
  });
}

async function pollHomeProjects() {
  clearTimeout(HOMETIMER);
  if ($('deckhome').style.display === 'none') return;
  try {
    const d = await api('/api/projects');
    const byPath = new Map((d.items || []).map(x => [x.path, x]));
    document.querySelectorAll('.homeitem[data-path]').forEach(wrap => {
      const x = byPath.get(wrap.dataset.path);
      if (x) homeBusyState(wrap, x);
    });
    // Job vua tao xong folder: no roi khoi `pending` va vao `items`, nen phai
    // quet lai ca luoi de the that thay cho the cho.
    const had = document.querySelectorAll('.homeitem[data-job]').length;
    paintPendingCards(d.pending);
    if (had && !(d.pending || []).length) return loadHomeProjects();
  } catch (e) { /* poll trang thai khong duoc pha trang Home */ }
  if ($('deckhome').style.display !== 'none')
    HOMETIMER = setTimeout(pollHomeProjects, 1800);
}

async function openHomeCapCut(x, btn) {
  btn.disabled = true; btn.classList.add('working');
  try {
    const r = await api('/api/capcut-open-project', {method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({folder: x.path})});
    toast(r.message || 'Đã mở CapCut.');
    if (r.restart_required && confirm(
        'CapCut đang chạy nên chưa nạp project mới.\n\nKhởi động lại CapCut ngay?')) {
      const rr = await api('/api/capcut-restart', {method: 'POST',
        headers: {'Content-Type': 'application/json'}, body: '{}'});
      toast(rr.message || 'Đã khởi động lại CapCut.');
    }
  } catch (e) {
    alert('Không mở được project trong CapCut:\n' + e.message);
  } finally {
    btn.classList.remove('working');
    const wrap = btn.closest('.homeitem');
    btn.disabled = !!(wrap && wrap.classList.contains('automation-busy'));
  }
}

function homePreview(x) {
  const p = x.preview;
  if (!p || !p.path) return `<div class="homeplaceholder"><span>M</span></div>`;
  const u = esc(fileURL(p.path));
  return p.kind === 'vid'
    ? `<video src="${u}#t=0.1" muted playsinline preload="metadata"></video>`
    : `<img src="${u}" alt="" loading="lazy">`;
}

async function loadHomeProjects() {
  if (PUBLIC_WEB) return;
  clearTimeout(HOMETIMER);
  const seq = ++HOMESEQ, box = $('homeprojects');
  $('homecount').textContent = 'đang quét…';
  $('deckinfo').textContent = '';
  box.innerHTML = `<div class="homeempty">Đang tìm project trên Desktop…</div>`;
  try {
    const d = await api('/api/projects');
    if (seq !== HOMESEQ || $('deckhome').style.display === 'none') return;
    const items = d.items || [];
    $('homecount').textContent = items.length + ' project';
    $('deckinfo').textContent = items.length + ' project trên Desktop';
    if (!items.length) {
      box.innerHTML = `<div class="homeempty"><div>Chưa có project nào trên Desktop.<br>
        Bấm “+ Tạo project” để bắt đầu.</div></div>`;
      paintPendingCards(d.pending);
      return;
    }
    box.innerHTML = '';
    items.forEach(x => {
      const wrap = document.createElement('div');
      wrap.className = 'homeitem';
      wrap.dataset.path = x.path;
      const b = document.createElement('button');
      b.className = 'homecard';
      b.title = x.path;
      b.setAttribute('aria-label', 'Mở project ' + x.name);
      const dur = x.duration > 0 ? fmtT(x.duration, 1) : 'mới';
      b.innerHTML = `<div class="homepreview">${homePreview(x)}
          <span class="homeduration">${esc(dur)}</span>
          <span class="homeautostatus" hidden></span></div>
        <div class="homecardbody"><span class="homename">${esc(x.name)}</span>
          <span class="homepath">Desktop / ${esc(x.relative)}</span>
          <span class="homemeta">${x.scenes || 0} cảnh</span></div>`;
      b.onclick = async () => {
        b.disabled = true;
        b.classList.add('loading');
        HOMESEQ++;                    // bo response quet Home neu no ve tre
        try { await select(x.path); }
        catch (e) {
          b.disabled = false; b.classList.remove('loading');
          toast('Không mở được project: ' + e.message);
        }
      };
      const del = document.createElement('button');
      del.className = 'homeaction homedel';
      del.title = 'Xoá project “' + x.name + '” khỏi Desktop';
      del.setAttribute('aria-label', 'Xoá project ' + x.name);
      del.innerHTML = ic('trash', 'sm');
      del.onclick = () => delProject(x, del, b);
      const cap = document.createElement('button');
      cap.className = 'homeaction homecapcut';
      cap.title = 'Chỉnh sửa “' + x.name + '” bằng CapCut';
      cap.setAttribute('aria-label', 'Chỉnh sửa bằng CapCut ' + x.name);
      cap.innerHTML = ic('capcut', 'sm');
      cap.onclick = () => openHomeCapCut(x, cap);
      wrap.append(b, cap, del);
      // Che do "Tu dong tao video" chay xong thi ket qua nam ngay trong
      // folder. Khong co nut nay thi phai mo project ra roi tim file — trong
      // khi thu nguoi dung muon lam ngay la XEM no.
      if (x.video && x.video.path) {
        const play = document.createElement('button');
        play.className = 'homeaction homevideo';
        play.title = 'Xem video đã tạo: ' + x.video.name;
        play.setAttribute('aria-label', 'Xem video đã tạo của ' + x.name);
        play.innerHTML = ic('play', 'sm');
        play.onclick = e => {
          e.stopPropagation();          // dung mo ca project
          window.open('/api/file?path=' + encodeURIComponent(x.video.path),
                      '_blank');
        };
        wrap.append(play);
      }
      homeBusyState(wrap, x);
      box.appendChild(wrap);
    });
    HOMETIMER = setTimeout(pollHomeProjects, 1800);
  } catch (e) {
    if (seq === HOMESEQ) {
      $('homecount').textContent = 'lỗi';
      box.innerHTML = `<div class="homeempty"><div>${esc(e.message)}</div></div>`;
    }
  }
}

// Xoa mot project = xoa CA FOLDER cua no tren Desktop. Server bo folder vao
// Thung rac chu khong xoa vinh vien: ca ngay lam viec nam trong do, mot cu bam
// nham khong duoc phep la khong lay lai duoc.
async function delProject(x, del, card) {
  if (!confirm(`Xoá project “${x.name}”?\n\n`
    + `Cả folder Desktop / ${x.relative} sẽ bị xoá — ${x.scenes || 0} cảnh, `
    + `ảnh, giọng đọc, nhạc và mọi bản render nằm trong đó.\n\n`
    + `Folder được chuyển vào Thùng rác nên còn khôi phục được.`)) return;
  del.disabled = true; card.disabled = true;
  card.classList.add('loading');
  try {
    await api('/api/project-delete', {method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({path: x.path})});
  } catch (e) {
    del.disabled = false; card.disabled = false;
    card.classList.remove('loading');
    toast('Không xoá được: ' + e.message);
    return;
  }
  // Khong phai lo project dang mo: nut nay chi co tren the o Home, ma vao
  // Home la clearWorkspace() da dong project roi.
  toast('Đã chuyển “' + x.name + '” vào Thùng rác');
  await loadHomeProjects();
}

async function showHome() {
  if (PUBLIC_WEB) return;
  clearWorkspace('');
  document.body.classList.add('home-open');
  $('decktitle').textContent = 'Home';
  $('deckrefresh').title = 'Quét lại project trên Desktop';
  $('deckempty').style.display = 'none';
  $('deckhome').style.display = '';
  await loadHomeProjects();
}

// Folder do server vua tao chi can select thang. Rail/breadcrumb da bo nen
// khong browse folder cha truoc — lam vay chi xoa workspace mot nhip vo ich.
async function gotoFolder(path, parent) {
  if (PUBLIC_WEB) {
    await select(path);
    const nm = path.replace(/\/+$/, '').split('/').pop();
    history.pushState({project: nm}, '', '/' + encodeURIComponent(nm));
    return path;
  }
  await select(path);
  return path;
}

async function createProjectAt(name, parent) {
  const d = await api('/api/project-new', {method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({name: name || '', parent})});
  return gotoFolder(d.path, d.parent);
}

// Khong con popup chon folder cha: ca UI va server cung chot Desktop.
async function newProject(name) {
  const buttons = [$('newproj'), $('homeNew')].filter(Boolean);
  buttons.forEach(b => { b.dataset.oldText = b.textContent; b.disabled = true;
                         b.textContent = 'đang tạo...'; });
  try { await createProjectAt(name, DESKTOP_PATH); }
  catch (e) { alert('Không tạo được project: ' + e.message); }
  finally { buttons.forEach(b => { b.disabled = false;
                                   b.textContent = b.dataset.oldText || '+ Tạo project'; }); }
}

// O link tren thanh nav: doc bai TRUOC roi mo popup xem lai. Doc truoc vi ten
// bai chinh la ten folder — chua doc thi chua biet dat ten project la gi.
// ---------------------------------------- Che do "Tu dong tao video"
// Mot cong tac, mot duong. Bat len thi ca ba loai link (bao / Facebook /
// video doi thu) deu di qua DUNG MOT endpoint `/api/automation/import-url`
// — cung endpoint ma Hermes/Telegram goi qua `bin/make-tiktok-api build-url`.
// Khong co pipeline rieng cho tung ben: sua mot cho la ca hai cung doi.
const AUTOKEY = 'mtk.autovideo';
let AUTOVIDEO = false;

function autoApply() {
  document.body.classList.toggle('autovideo', AUTOVIDEO);
  const box = $('autotoggle'), btn = $('navgo');
  if (box) box.checked = AUTOVIDEO;
  if (btn) {
    btn.textContent = AUTOVIDEO ? 'Tạo video' : 'Lấy bài';
    btn.title = AUTOVIDEO
      ? 'Dán link → tự chạy hết pipeline và render ra video'
      : 'Đọc bài từ link rồi tạo project mới';
  }
  const inp = $('navurl');
  if (inp) inp.placeholder = AUTOVIDEO
    ? 'Dán link báo / Facebook / TikTok rồi Enter…'
    : 'Dán link bài viết rồi Enter…';
}

function autoInit() {
  try { AUTOVIDEO = localStorage.getItem(AUTOKEY) === '1'; } catch (e) {}
  const box = $('autotoggle');
  if (box) box.onchange = () => {
    AUTOVIDEO = !!box.checked;
    try { localStorage.setItem(AUTOKEY, AUTOVIDEO ? '1' : '0'); } catch (e) {}
    autoApply();
    toast(AUTOVIDEO
      ? 'Đã bật tự động tạo video — dán link là chạy hết pipeline.'
      : 'Đã tắt tự động tạo video — quay lại xem trước từng bước.');
  };
  autoApply();
}

// Mot lan chay tu dong. Job song o SERVER nen dong tab giua chung khong giet
// no; vong hoi nay chi la cho de bao tien do.
async function autoCreate(url) {
  const btn = $('navgo');
  btn.disabled = true;
  const started = await api('/api/automation/import-url', {method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({url, render: true})});
  $('navurl').value = '';
  const kindLabel = {article: 'bài báo', facebook: 'bài Facebook',
                     video: 'video đối thủ'}[started.link_kind] || 'link';
  toast(`Đang tự động tạo video từ ${kindLabel}… có thể mất vài phút.`);
  setDockStatus('đang tạo tự động', 'run', 'Hệ thống đang chạy pipeline tự động');
  let miss = 0;
  for (;;) {
    await new Promise(r => setTimeout(r, 3000));
    let d;
    try { d = await api('/api/job?id=' + encodeURIComponent(started.id)); }
    catch (e) {
      // Mot nhip hoi hong (mang chop nhoang) khong dang bo ca lan chay.
      if (++miss < 8) continue;
      throw e;
    }
    miss = 0;
    if (d.folder) setDockStatus(`đang tạo · ${d.progress || 0}%`, 'run',
                                (d.log || []).slice(-1)[0] || '');
    if (d.status === 'error') throw new Error((d.log || []).slice(-1)[0]
                                              || 'pipeline thất bại');
    if (d.status === 'cancelled') { toast('Đã huỷ.'); return; }
    if (d.status === 'done') {
      btn.disabled = false;
      autoDone(d);
      return;
    }
  }
}

// Xong thi MO THANG project ra, va noi ro co video hay khong. Nguoi dung bam
// mot cai va di lam viec khac — quay lai phai thay ngay ket qua.
function autoDone(d) {
  setDockStatus(null);
  const folder = d.folder || '';
  const video = d.video || '';
  if (video) {
    toast(`Đã tạo xong video trong “${base(folder)}” — bấm biểu tượng ▶ trên `
          + `thẻ project ở Home để xem.`);
  } else {
    toast(`Đã dựng xong project “${base(folder)}” (chưa render được video — `
          + `mở ra bấm Tạo clip).`);
  }
  if (folder) select(folder).catch(e => toast('Không mở được project: ' + e.message));
  else showHome();
}

async function navFetch() {
  const url = $('navurl').value.trim();
  if (!url.startsWith('http')) {
    alert('Dán link bài viết vào ô đó trước (bắt đầu bằng http).'); return;
  }
  const btn = $('navgo'), lbl = btn.textContent;
  // Cong tac "Tu dong tao video" bat: BA loai link deu di chung mot duong,
  // khong con re nhanh Facebook / video doi thu o day nua.
  if (AUTOVIDEO) {
    try { await autoCreate(url); }
    catch (e) {
      setDockStatus(null);
      btn.disabled = false;
      toast('Tự động tạo video thất bại: ' + e.message);
    }
    btn.disabled = false; btn.textContent = lbl;
    return;
  }
  // Link Facebook: KHÔNG đọc trước ở đây. Bước đọc của nó có thể mất vài phút
  // (tải video, nghe, xem hình) và phải huỷ được — mà nút Huỷ và thanh tiến
  // độ thì nằm trong popup. Nên mở popup rồi để chính nó chạy bước đọc.
  //
  // Đổi lại thì lúc này chưa biết tiêu đề, tức chưa biết đặt tên project là
  // gì. Truyền chuỗi rỗng: `pend` khác null nghĩa là "tạo project mới", và
  // openArticle() điền tên thật vào sau khi đọc xong.
  if (isFbUrl(url)) {
    if (!(FBC && FBC.ready)) {
      alert((FBC && FBC.why) || 'Chưa nhập được bài Facebook.'); return;
    }
    const busyFb = cur && curInfo && (curInfo.sources.length
      || (curInfo.voices || []).length || curInfo.hook || curInfo.script);
    const moiFb = !cur || (busyFb && !confirm(
        `Nhập bài vào folder đang mở “${base(cur)}”?\n\n`
        + 'Bấm Huỷ để tạo một project mới cho bài này.'));
    $('navurl').value = '';
    openArticle(null, moiFb ? '' : null);
    const box = $('aurl');
    if (box) { box.value = url; $('ago').click(); }
    return;
  }
  // Link TikTok/YouTube = video đối thủ: vào thẳng timeline (kieu job Nhap
  // bai tu Telegram), moi buoc chay realtime tren dock.
  if (isVideoHost(url)) {
    $('navurl').value = '';
    startCompetitorTimeline(url);
    return;
  }
  btn.disabled = true; btn.textContent = 'đang đọc...';
  try {
    const art = await api('/api/article-fetch', {method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({url})});
    // Folder dang mo ma da co bai roi thi hoi lai — khong tu tien do bai moi
    // de len cong dang lam do.
    const busy = cur && curInfo && (curInfo.sources.length || (curInfo.voices || []).length
                                    || curInfo.hook || curInfo.script);
    const moi = !cur || (busy && !confirm(
        `Nhập bài vào folder đang mở “${base(cur)}”?\n\n`
        + 'Bấm Huỷ để tạo một project mới cho bài này.'));
    $('navurl').value = '';
    // Can project moi thi CHI GHI NHO ten, chua tao gi ca. Folder chi ra doi
    // luc bam Ap dung, do chinh job tao — dong popup lai thi khong con dau vet
    // nao tren dia.
    openArticle(art, moi ? art.title : null);
  } catch (e) { alert('Không đọc được bài:\n' + e.message); }
  btn.disabled = false; btn.textContent = lbl;
}

// Nap lai danh sach file + do dai video roi noi ten file vao cuoi timeline.
// Dung chung cho ca "them file co san" lan "tai tu link".
async function appendSrc(names) {
  names = (Array.isArray(names) ? names : [names]).filter(Boolean);
  if (!names.length) return;
  curInfo = await api('/api/folder?path=' + encodeURIComponent(cur));
  const d = await api('/api/plan?path=' + encodeURIComponent(cur));
  MENUS = d.menus; ALLM = d.all; VIDS = d.vids || {}; ZOOM = d.zoom || {}; BVIDS = d.bvids || {};
  VTOTAL = trackEnd(VO);
  // Chan canh tro toi file khong co trong folder. Vua doc lai curInfo o tren
  // nen day la danh sach that; mot canh mo coi thi preview den si va render
  // chet dung o do, ma khong co dong nao noi vi sao. Lop chan thu hai sau
  // drawSourceBox(): bang source ve tu curInfo, nhung o vuong co the la ban
  // ve cua mot project truoc do van con nam trong DOM.
  const have = new Set((curInfo.sources || []).map(base));
  const miss = names.filter(n => !have.has(n));
  names = names.filter(n => have.has(n));
  if (miss.length) toast('Không còn file: ' + miss.join(', '));
  if (!names.length) { drawSourceBox(true); return; }
  if (!PLAN) PLAN = [];
  names.forEach(n => {
    const vd = VIDS[n];
    PLAN.push({src: n, in: 0,
               dur: vd ? Math.round(vd * 100) / 100 : 4,
               motion: vd ? 'still' : ((MENUS[n] || ['still'])[0])});
  });
  fixMotions();
  SEL = PLAN.length - 1; SELKIND = 'scene';
  drawAll();
  savePlanSoon();
}

// ============================================================== xem thu
// Cac chuyen dong cat TRAN KHUNG (pan_*): khong co vien nen de ma lo ra, nen
// "Co (%)" va "Can khung" khong co tac dung — engine bo qua chuoi fit o day
// (xem USES_FIT ben make_tiktok.py). Hang property noi ro thay vi de nguoi
// dung go mot con so roi khong thay gi doi.
const FILLM = ['pan_lr', 'pan_rl', 'pan_ud', 'pan_du'];

function motionAt(m, amt, u) {
  const a = amt || 0, L = (x, y) => x + (y - x) * u;
  switch (m) {
    case 'zoom_in':   return {z: L(1, 1 + a), ox: 50, oy: 50};
    case 'zoom_out':  return {z: L(1 + a, 1), ox: 50, oy: 50};
    case 'drift_l2r': return {z: L(1 + a * .6, 1 + a), ox: L(0, 100), oy: 50};
    case 'drift_r2l': return {z: L(1 + a, 1 + a * .6), ox: L(100, 0), oy: 50};
    case 'drift_up':  return {z: L(1 + a * .6, 1 + a), ox: 50, oy: L(100, 0)};
    case 'pan_lr':    return {fill: 'h', px: L(10, 90), py: 50};
    case 'pan_rl':    return {fill: 'h', px: L(90, 10), py: 50};
    case 'pan_ud':    return {fill: 'v', px: 50, py: L(10, 90)};
    case 'pan_du':    return {fill: 'v', px: 50, py: L(90, 10)};
    default:          return {z: 1, ox: 50, oy: 50};
  }
}

// PHAI trung PAN_OVER / PAN_AR_CAP ben make_tiktok.py — cung mot bai hoc voi
// OV_FX: lech mot con so la xem thu mot dang, render mot neo.
const PAN_OVER = 1.18, PAN_AR_CAP = 4;

// Dat lop phu cua mot canh pan_* dung nhu pan_chain() ben engine.
//
// Ban cu chi dat `object-fit:cover` roi day `object-position: px% py%`. Cover
// cho dung ty le, va % cua object-position dung bang `(anh - khung) * p` — tuc
// trung khit voi `(iw-ow)*(a+b*t/dur)` cua engine. Nhung no chi dung khi anh
// SAU cover con du ra o chieu dang truot. Anh doc + lia ngang thi cover cho be
// ngang dung bang khung, du ra = 0, object-position khong nhuc nhich duoc mot
// pixel nao: khung xem thu dung hinh. Ma engine (ban moi) van truot — hai ben
// lech nhau.
//
// Nen o day tinh thang kich thuoc phu bi roi dat bang transform tren
// `.pvmotion`: scale de anh thanh dung Fw x Fh, translate de dua dung khung
// `p` xuong duoi cua so. `cover` giu lai de lo ty le cuc doan bi cat giua,
// dung viec PRECROP lam ben engine.
function panPlace(el, mv, bw, bh, cropAr) {
  const w = el.naturalWidth || el.videoWidth || 0;
  const h = el.naturalHeight || el.videoHeight || 0;
  if (!w || !h || !bw || !bh) return null;   // chua tai xong — frame sau do lai
  // Co "Cat ty le" thi engine cat GIUA anh truoc roi moi pan tren phan con lai
  // (crop_box + `pre` trong build_custom_scene). Lay dung ty le do lam ty le
  // nguon; `object-fit:cover` tren mot hop dung ty le ay cat giua y het.
  const ar = Math.max(1 / PAN_AR_CAP, Math.min(PAN_AR_CAP, cropAr || w / h));
  const tw = bw * (mv.fill === 'h' ? PAN_OVER : 1);
  const th = bh * (mv.fill === 'v' ? PAN_OVER : 1);
  const k = Math.max(tw / ar, th);           // chieu cao anh sau khi phu kin
  const fw = k * ar, fh = k;
  return {fw, fh,
          tx: (fw - bw) * (0.5 - mv.px / 100),
          ty: (fh - bh) * (0.5 - mv.py / 100)};
}

// Tra lop .pvmotion ve hop mac dinh (inset:0). PHAI goi o MOI nhanh khong
// pan — bo sot mot nhanh thi chuyen tu mot canh pan sang canh zoom la canh
// sau van giu nguyen cai hop phu bi cua canh truoc.
function panReset(motion) {
  const st = motion.style;
  st.left = st.top = st.right = st.bottom = st.width = st.height = '';
}

// Ap ket qua tren len cap (the anh, lop .pvmotion). Tra false = chua do duoc,
// nguoi goi roi ve duong object-position cu cho frame nay.
function panApply(el, motion, mv, bw, bh, cropAr) {
  const g = panPlace(el, mv, bw, bh, cropAr);
  if (!g) return false;
  el.style.objectFit = 'cover';
  el.style.objectPosition = '50% 50%';
  // Lop .pvmotion mang DUNG kich thuoc phu bi (fw x fh) roi chi tinh tien.
  //
  // KHONG duoc dung `scale(sx, sy)` voi hai he so khac nhau: the anh da
  // `object-fit:cover` trong hop bw x bh roi, keo hai he so khac nhau len ket
  // qua do la GIAN anh ra. Do duoc tren anh 16:9 lia ngang: sx = 3,1585 con
  // sy = 1,0000 — anh bi keo ngang hon ba lan. Ban render thi KHONG he meo
  // (`force_original_aspect_ratio=increase`), nen day thuan tuy la loi cua
  // khung xem thu.
  //
  // Hop fw x fh co dung ty le nguon (fw/fh = ar), nen `cover` tren no chi la
  // mot phep cat giua — dung viec PRECROP / crop_box lam ben engine — va
  // khong con phep phong nao de ma lech hai truc.
  motion.style.left = ((bw - g.fw) / 2).toFixed(2) + 'px';
  motion.style.top = ((bh - g.fh) / 2).toFixed(2) + 'px';
  motion.style.width = g.fw.toFixed(2) + 'px';
  motion.style.height = g.fh.toFixed(2) + 'px';
  motion.style.right = motion.style.bottom = 'auto';
  setTF(motion, '50% 50%', `translate(${g.tx.toFixed(2)}px,${g.ty.toFixed(2)}px)`);
  return true;
}

function sceneAt(t) {
  let acc = 0;
  for (let i = 0; i < PLAN.length; i++) {
    if (t < acc + PLAN[i].dur) return {i, u: (t - acc) / PLAN[i].dur};
    acc += PLAN[i].dur;
  }
  // Khong kep thoi gian sau track Canh chinh vao canh cuoi. Timeline co the
  // dai hon canh vi nhac/giong/hook; tra -1 de preview ve nen trong thay vi
  // giu lai frame video cu cho den het timeline.
  return {i: -1, u: 0};
}

// Hai tang canh cua khung xem thu. Tang A la tang goc va la tang duy nhat khi
// khong co chuyen canh; tang B chi bat len trong cua so chuyen canh va mang
// canh SAP toi. `cur` la chi so canh dang duoc ve o tang do — cache de khong
// gan lai `src` mot lan moi frame.
const DECK_A = {img: 'pvimg', vid: 'pvvid', bg: 'pvbg', bgv: 'pvbgvid',
                wrap: 'pvzoom', motion: 'pvmotion', cur: -1};
const DECK_B = {img: 'pvimg2', vid: 'pvvid2', bg: 'pvbg2', bgv: 'pvbgvid2',
                wrap: 'pvzoom2', motion: 'pvmotion2', cur: -1};
let pvNow = -1;                        // canh playhead dang chay qua
const pvReset = () => { DECK_A.cur = DECK_B.cur = pvNow = -1; };

// Khung hien thi cua Canh chinh. `scale=100` van giu nghia cu: vua source
// trong khung 9:16; crop thi ty le crop tro thanh ty le cua hop. Vi tri x/y
// neo theo TAM hop, cung he toa do voi B-roll.
// Ty le do o "Cat ty le" chi dinh, 0 = de nguyen ban.
function cropAr(s) {
  const cr = String(s.crop || '').split(':').map(Number);
  return (cr.length === 2 && cr[0] > 0 && cr[1] > 0) ? cr[0] / cr[1] : 0;
}

function sceneBox(s, el = null) {
  let ar = cropAr(s);
  if (!ar && el) {
    const w = el.videoWidth || el.naturalWidth || 0;
    const h = el.videoHeight || el.naturalHeight || 0;
    if (w && h) ar = w / h;
  }
  if (!ar) ar = 1080 / 1920;
  let w = PVW, h = w / ar;
  if (h > PVH) { h = PVH; w = h * ar; }
  const sc = Math.max(5, Math.min(400, s.scale == null ? 100 : s.scale)) / 100;
  w *= sc; h *= sc;
  const x = s.x == null ? 50 : s.x;
  const defY = s.align === 'top' ? h / PVH * 50
             : s.align === 'bottom' ? 100 - h / PVH * 50 : 50;
  const y = s.y == null ? defY : s.y;
  return {x, y, w, h, l: x / 100 * PVW - w / 2,
          t: y / 100 * PVH - h / 2};
}

function sceneCustom(s) {
  return !!(s && (s.frame || s.x != null || s.y != null || s.crop
    || Number(s.round || 0) > 0 || (s.anim_in && s.anim_in !== 'none')
    || (s.anim_out && s.anim_out !== 'none')));
}

function sceneMakeCustom(s) {
  if (!s) return;
  const el = VIDS[s.src] ? $('pvvid') : $('pvimg');
  const b = sceneBox(s, el);
  s.frame = true;
  if (s.x == null) s.x = Math.round(b.x * 10) / 10;
  if (s.y == null) s.y = Math.round(b.y * 10) / 10;
  if (s.crop == null) s.crop = '';
  if (s.round == null) s.round = 0;
  if (!s.anim_in) s.anim_in = 'none';
  if (!s.anim_out) s.anim_out = 'none';
  if (s.adur == null) s.adur = 0.5;
}

// Bien do — khop dung forced_amt() ben make_tiktok: anh nho ma van chon chuyen
// dong thi muon bien do toi thieu, khong thi drift se dung im.
function amtFor(name, m) {
  if (VIDS[name] || m === 'still') return 0;
  const a = ZOOM[name] || 0;
  return a >= 0.04 ? a : 0.10;
}

// scale(1) van bat trinh duyet dung mot lop composite rieng cho ca khung —
// voi canh video (khong co chuyen dong) thi 'none' de compositor dan thang
// khung hinh da giai ma, khong phai ve lai qua mot lop trung gian.
const scaleTF = z => Math.abs(z - 1) < 0.0005 ? 'none' : `scale(${z.toFixed(4)})`;

// Ghi lai style chi khi gia tri that su doi. paintStage chay 60 lan/giay, ma
// canh video thi transform dung yen suot — ghi de cung mot chuoi van bat
// trinh duyet phan tich lai va danh dau can ve lai.
function setTF(el, origin, tf) {
  if (origin != null && el._tfo !== origin) {
    el.style.transformOrigin = origin; el._tfo = origin;
  }
  if (el._tf !== tf) { el.style.transform = tf; el._tf = tf; }
}

// ------------------------------------------- b-roll + chu tren khung xem thu
// Moi clip mot the <img>. Dung lai the cu khi bo clip khong doi: paintStage
// chay 60 lan/giay, dung san the roi thi moi frame chi con ghi opacity va
// transform — gan lai src la trinh duyet tai lai anh, khung se nhap nhay.
// Chi la so tam cho frame dau; buildOverlayEls do lai tu #pvov ngay sau do,
// vi be ngang khung do --pvw quyet dinh (co gian theo be ngang cua so).
let PVW = 300, PVH = 533, ovSig = '';
// Danh sach the <img> cua cac lop phu. PHAI giu rieng, khong duyet
// #pvov.children: trong do con co khung chon, dau neo, vach can giua — nhung
// the khong co _clip, duyet trung phai la vang ngay giua luc ve.
let ovEls = [];

// Preview Remotion dung DOM/CSS cuc bo, khong khoi dong Node va khong render
// truoc mot file video. Node chi van duoc goi o route khoi tao va luc Tao clip;
// khung xem thu doc thang manifest REM dang co trong workspace.
let remPreviewEls = [], remPreviewSig = '', remPreviewHost = null;

function remPreviewURL(src) {
  const p = String(src || '').trim();
  if (!p) return '';
  return fileURL(p.startsWith('/') ? p : cur + '/' + p);
}

// Frame trong clip tai giay t, hoac null neu t nam ngoai clip. Clip dung
// at/dur giay nhu moi layer khac; frame chi la don vi ben trong Remotion.
function remClipFrame(c, t) {
  const at = +c.at || 0, dur = Math.max(0.05, +c.dur || 0);
  if (t < at || t >= at + dur) return null;
  return Math.floor((t - at) * remotionFps());
}

// Bang duong cong spring cua Remotion, LAY TU CHINH `spring()` cua no chu
// khong tinh tay: 193 mau tren u = frame/span, u chay 0 -> 1.5 (u >= 1.5 thi
// spring da dung han o 1). Chi so la `damping`, dung dung bon gia tri ma
// motion.ts dang dung. Sinh o fps 30; measureSpring() lam tron do dai tu nhien
// ve so frame nen o fps khac duong cong lech vai phan nghin — khung xem thu
// chi de nhin, ban render moi la chuan.
const REM_SPRING = {
  9: [0,0.00427,0.01658,0.03618,0.06231,0.09422,0.13118,0.16503,0.21738,0.26526,0.31544,0.36734,0.42036,0.47397,0.52434,0.58102,0.63357,0.68495,0.73483,0.78291,0.82893,0.87266,0.91393,0.95258,0.98851,1.02163,1.05188,1.07925,1.10373,1.12537,1.14419,1.16028,1.17372,1.1846,1.19305,1.19919,1.20316,1.20509,1.20514,1.20387,1.2002,1.19552,1.18957,1.18251,1.17448,1.16563,1.15671,1.14603,1.13554,1.12476,1.1138,1.10277,1.09177,1.08088,1.07019,1.05978,1.04971,1.04003,1.0308,1.02205,1.01383,1.00616,0.99905,0.99253,0.9866,0.98126,0.97651,0.97235,0.96875,0.96571,0.9632,0.96152,0.9597,0.95866,0.95804,0.95783,0.958,0.9585,0.95925,0.9604,0.96174,0.96328,0.96502,0.9669,0.96892,0.97103,0.97321,0.97545,0.97771,0.97997,0.98222,0.98444,0.98661,0.98872,0.99075,0.99269,0.99454,0.99629,0.99792,0.99944,1.00085,1.00213,1.00329,1.00416,1.00524,1.00604,1.00673,1.0073,1.00776,1.00813,1.00838,1.00856,1.00865,1.00865,1.00858,1.00845,1.00826,1.00801,1.00771,1.00737,1.007,1.0066,1.00618,1.00574,1.00528,1.00482,1.00436,1.00389,1.00343,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
  11: [0,0.00259,0.01007,0.02203,0.03806,0.05777,0.08078,0.1067,0.13519,0.15888,0.1985,0.23268,0.26815,0.30462,0.34183,0.37953,0.4175,0.45551,0.49036,0.53091,0.56795,0.60434,0.63994,0.67464,0.70833,0.74091,0.7723,0.80243,0.83125,0.85872,0.88478,0.90943,0.93264,0.9544,0.97472,0.9936,1.01106,1.02712,1.0418,1.05514,1.06716,1.07563,1.08745,1.0958,1.10301,1.10915,1.11425,1.11838,1.12158,1.12392,1.12535,1.12621,1.12627,1.12568,1.1245,1.12277,1.12054,1.11788,1.11481,1.1114,1.10768,1.1037,1.09949,1.0951,1.09057,1.08592,1.08119,1.07641,1.07161,1.06681,1.06204,1.05732,1.05267,1.04912,1.04366,1.03933,1.03513,1.03108,1.02718,1.02344,1.01987,1.01647,1.0135,1.01021,1.00736,1.00468,1.00219,0.99988,0.99775,0.99579,0.99401,0.99239,0.99094,0.98964,0.9885,0.98751,0.98665,0.98593,0.98534,0.98487,0.98451,0.98425,0.9841,0.98404,0.98407,0.98415,0.98436,0.9846,0.9849,0.98526,0.98567,0.98612,0.9866,0.98712,0.98761,0.98822,0.9888,0.98939,0.98999,0.9906,0.9912,0.99181,0.99241,0.993,0.99358,0.99415,0.99471,0.99525,0.99578,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
  12: [0,0.00258,0.01002,0.02188,0.03772,0.05712,0.0797,0.10508,0.13288,0.15594,0.1944,0.22749,0.26174,0.29687,0.33264,0.36881,0.40516,0.44149,0.47474,0.51338,0.54862,0.58321,0.61701,0.64994,0.68189,0.71278,0.74254,0.77112,0.79847,0.82456,0.84935,0.87283,0.89499,0.91583,0.93535,0.95356,0.97049,0.98615,1.00056,1.01377,1.0258,1.03436,1.04648,1.05521,1.06293,1.06969,1.07552,1.08048,1.08462,1.08797,1.09042,1.09255,1.09386,1.09459,1.09478,1.09446,1.09369,1.09251,1.09096,1.08908,1.08689,1.08445,1.08179,1.07893,1.07591,1.07276,1.0695,1.06616,1.06276,1.05933,1.05588,1.05244,1.04902,1.04639,1.04231,1.03904,1.03584,1.03274,1.02972,1.02681,1.024,1.02131,1.01894,1.01628,1.01395,1.01174,1.00966,1.0077,1.00587,1.00416,1.00258,1.00111,0.99976,0.99852,0.9974,0.99638,0.99547,0.99466,0.99394,0.99331,0.99277,0.99231,0.99193,0.99162,0.99138,0.99124,0.99109,0.99103,0.99102,0.99105,0.99113,0.99125,0.9914,0.99159,0.99178,0.99203,0.99229,0.99256,0.99285,0.99315,0.99346,0.99378,0.9941,0.99442,0.99475,0.99508,0.9954,0.99572,0.99604,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
  14: [0,0.00146,0.00568,0.01246,0.02158,0.03284,0.04605,0.06104,0.07763,0.09565,0.11494,0.13536,0.15031,0.17901,0.20199,0.22557,0.24964,0.27409,0.29382,0.32377,0.34882,0.37389,0.39892,0.42384,0.44594,0.47307,0.49728,0.52116,0.54465,0.56772,0.59008,0.61246,0.63407,0.65515,0.67566,0.69559,0.71493,0.73367,0.75179,0.76929,0.78616,0.80241,0.81803,0.83302,0.84738,0.86113,0.87426,0.88679,0.89872,0.91006,0.92083,0.93102,0.94067,0.94978,0.95836,0.96642,0.97399,0.98108,0.9877,0.99386,0.99959,1.0049,1.0098,1.01431,1.01845,1.02223,1.02567,1.02745,1.03158,1.03408,1.0363,1.03825,1.03995,1.04093,1.04264,1.04366,1.04447,1.0451,1.04555,1.04578,1.04597,1.04597,1.04583,1.04557,1.04519,1.0448,1.04415,1.04349,1.04276,1.04196,1.0411,1.04024,1.03922,1.03821,1.03717,1.0361,1.035,1.03388,1.03275,1.0316,1.03045,1.0293,1.02815,1.027,1.02586,1.02473,1.02361,1.0225,1.02141,1.02034,1.0193,1.01827,1.01726,1.01628,1.01533,1.0144,1.0135,1.01262,1.01178,1.01096,1.01017,1.00941,1.00868,1.00798,1.00731,1.00666,1.00605,1.00546,1.0049,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1]
};
const REM_SPRING_STEP = 128;         // = SPAN luc sinh bang: u = i / 128

function remSpring(damping, u) {
  const tab = REM_SPRING[damping];
  if (!tab) return Math.max(0, Math.min(1, u));
  const i = u * REM_SPRING_STEP;
  if (i >= tab.length - 1) return 1;
  if (i <= 0) return tab[0];
  const k = Math.floor(i);
  return tab[k] + (tab[k + 1] - tab[k]) * (i - k);
}

// Ban sao cua motionStyle() trong remotion-v2/src/motion.ts. HAI BEN PHAI KHOP:
// ben kia quyet dinh video xuat ra, ben nay quyet dinh khung xem thu. Sua mot
// preset thi sua ca hai, roi chay `npm test` trong remotion-v2 — bai kiem
// preview-parity boc thang ham nay ra khoi app.js va so tung frame.
// Cung chu ky voi motionStyle(motion, frame, durationInFrames, motionFrames)
// ben motion.ts de bai kiem parity goi duoc ca hai voi y het doi so.
function remMotionAt(motion, frame, durationInFrames, motionFrames) {
  const dur = Math.max(1, Math.round(+durationInFrames || 1));
  const span = Math.max(1, Math.min(Math.round(+motionFrames || 15), dur));
  const raw = Math.max(0, Math.min(1, frame / span));
  const p = 1 - Math.pow(1 - raw, 3);       // Easing.out(Easing.cubic)
  const fade = Math.max(0, Math.min(1, frame / (span * 0.6)));
  const rest = 1 - p;
  const u = frame / span;
  const S = 80, B = 140;                    // = SLIDE / BOUNCE ben motion.ts
  // makeTransform() cua @remotion/animation-utils in scale ra HAI doi so
  // (`scale(1.2, 1.2)`). Hai ben in giong het nhau thi bai kiem parity so
  // duoc thang chuoi, khong phai chuan hoa truoc — bot mot cho de sai.
  const sc = v => `scale(${v}, ${v})`;
  switch (motion || 'none') {
    case 'fade':        return {opacity: p, transform: ''};
    case 'slide-up':    return {opacity: p, transform: `translateY(${rest * S}px)`};
    case 'slide-down':  return {opacity: p, transform: `translateY(${-rest * S}px)`};
    case 'slide-left':  return {opacity: p, transform: `translateX(${rest * S}px)`};
    case 'slide-right': return {opacity: p, transform: `translateX(${-rest * S}px)`};
    case 'zoom-in':     return {opacity: p, transform: sc(.85 + p * .15)};
    case 'zoom-out':    return {opacity: p, transform: sc(1.15 - p * .15)};
    case 'pop':
      return {opacity: fade, transform: sc(.6 + remSpring(9, u) * .4)};
    case 'bounce-up':
      return {opacity: fade, transform: `translateY(${(1 - remSpring(11, u)) * B}px)`};
    case 'rotate-in': {
      const s = remSpring(12, u);
      return {opacity: fade,
              transform: `rotate(${(1 - s) * -14}deg) ` + sc(.9 + s * .1)};
    }
    case 'flip-x':
      return {opacity: fade,
              transform: `perspective(1200px) rotateX(${(1 - remSpring(14, u)) * 90}deg)`};
    case 'flip-y':
      return {opacity: fade,
              transform: `perspective(1200px) rotateY(${(1 - remSpring(14, u)) * 90}deg)`};
    case 'blur-in':
      return {opacity: p, transform: sc(1.04 - p * .04),
              filter: `blur(${(rest * 18).toFixed(2)}px)`};
    default:            return {opacity: 1, transform: ''};
  }
}

function stopRemotionPreview() {
  for (const el of remPreviewEls) {
    const m = el._media;
    if (m && m.tagName === 'VIDEO' && !m.paused) m.pause();
  }
}

function buildRemotionEls(host) {
  if (!host) return;
  const sig = cur + '|' + JSON.stringify(REM || null);
  if (host === remPreviewHost && host.isConnected && sig === remPreviewSig) return;
  stopRemotionPreview();
  remPreviewHost = host; remPreviewSig = sig;
  host.innerHTML = ''; remPreviewEls = [];
  for (const c of remotionArr()) {
    const el = document.createElement('div');
    el.className = `rempvitem rempv-${c.type}`;
    el._clip = c;
    // Ban dung khong chay duoc React, nen element hien bang ANH XEM TRUOC cua
    // chinh no. Cho dat, co, nhip, hieu ung thi van tinh that — chi phan ruot
    // cua element la mot khung dung yen.
    if (c.type === 'element') {
      const meta = remEl(c.el);
      const media = document.createElement('img');
      media.className = 'rempvmedia';
      media.draggable = false;
      if (meta && meta.poster) media.src = meta.poster;
      el._media = media; el.appendChild(media);
    } else if (c.type === 'text') {
      el.textContent = String(c.text || '');
    } else if (c.type === 'image' || c.type === 'video') {
      const media = document.createElement(c.type === 'video' ? 'video' : 'img');
      media.className = 'rempvmedia'; media._rem = true;
      const url = remPreviewURL(c.src);
      if (url) media.src = url;
      if (c.type === 'video') {
        media.playsInline = true; media.preload = 'auto'; media.muted = false;
      }
      el._media = media; el.appendChild(media);
    }
    // Giong the b-roll: chi the DANG CHON moi nhan chuot, nen no khong cuop
    // cu bam cua lop phu khac. Class 'sel' do paintOvEdit dat.
    el.onmousedown = ev => { if (el.classList.contains('sel')) ovDrag(ev, 'move'); };
    const loaded = () => { el._bb = undefined; paintOvEdit(); };
    if (el._media) el._media.onload = loaded;
    host.appendChild(el); remPreviewEls.push(el);
  }
}

function ovKinds() {                  // b-roll ve truoc, chu de len tren
  return [['broll', BR], ['text', TX]];
}

function buildOverlayEls() {
  const box = $('pvov');
  if (!box) return;
  // Do tren CHINH #pvov, khong do tren #stage: stage co vien 1px nen
  // getBoundingClientRect() cua no rong hon vung toa do cua lop phu 2px —
  // bien do truot se lech ~1% so voi ban render.
  //
  // Va do bang offsetWidth/offsetHeight (kich thuoc BO CUC), khong phai
  // getBoundingClientRect(): khung xem thu co the dang bi phong to bang
  // Ctrl+lan chuot (transform:scale tren #stage). Rect thi da nhan muc phong
  // vao, ma PVW lai duoc dung de tinh px BEN TRONG chinh cai da phong do — lay
  // rect la bien do truot bi nhan hai lan.
  if (box.offsetWidth) { PVW = box.offsetWidth; PVH = box.offsetHeight; }
  const items = [];
  for (const [kind, arr] of ovKinds())
    arr.forEach((c, k) => {
      if (layOff(kind)) return;         // layer dang tat mat
      if (kind === 'text' && !String(c.text || '').trim()) return;
      const sts = kind === 'text' ? fxStages(c) : null;
      if (sts) {    // preset: mot clip -> nhieu the, thu tu mang la thu tu chong lop
        const bx = fxBoxes(c) || {};
        sts.forEach(st => items.push({kind, k, c, st, part: st.part,
                                      box: bx[st.part], url: textURL(c, st.part)}));
      } else
        items.push({kind, k, c,
                    url: kind === 'text' ? textURL(c) : fileURL(cur + '/' + c.src)});
    });
  // Chu ky gom moi thu quyet dinh CAI GI duoc ve — khong gom at/dur vi cho dat
  // tren timeline do paintOverlays lo, doi cho khong can dung lai the.
  const sig = items.map(x => x.kind + '|' + x.url + '|'
    + [x.c.x, x.c.y, x.c.scale, x.c.crop, x.c.round, x.c.in,
       x.c.volume_db, !!BVIDS[x.c.src]].join(',')).join('\n');
  if (sig === ovSig) {
    let host = $('pvrem');
    if (!host) {
      host = document.createElement('div'); host.id = 'pvrem'; host.className = 'pvrem';
      box.appendChild(host); remPreviewSig = '';
    }
    buildRemotionEls(host);
    return;
  }
  ovSig = sig;
  stopRemotionPreview(); remPreviewHost = null; remPreviewSig = '';
  box.innerHTML = '';
  ovEls = [];
  for (const x of items) {
    const isBvid = x.kind === 'broll' && !!BVIDS[x.c.src];
    const el = document.createElement(isBvid ? 'video' : 'img');
    el.src = x.url;
    if (isBvid) {
      el.muted = false; el.playsInline = true; el.preload = 'auto';
      el.volume = previewGain(x.c.volume_db == null ? -25 : x.c.volume_db);
    }
    if (x.kind === 'text') {
      // Cac lop cua mot preset la anh NHO dat o mot cho cu the (xem chu thich
      // o GRAD_W trong text_render.py) — box lay tu server. Chua do xong thi
      // tam phu kin khung; fxBoxes() se dung lai the ngay khi co so.
      el.style.cssText = x.box ? fxBoxCss(x.box)
                               : 'left:0;top:0;width:100%;height:100%';
      // `_part` / `_st`: the nay la MOT lop cua mot the chu dung preset.
      // `_clip` van tro toi clip THAT — moi cho khac trong ban dung deu tim
      // the theo `el._clip === c` (ovStyleDirty, syncOvEl, ovSelEl...), doi
      // sang clip ao la ba lop cung rot khoi tam ngam cua chung.
      if (x.part) { el._part = x.part; el._st = x.st; }
    } else {
      el.style.cssText = `left:${x.c.x == null ? 50 : x.c.x}%;top:${
        x.c.y == null ? 50 : x.c.y}%;width:${x.c.scale == null ? 60 : x.c.scale}%;
        height:auto;border-radius:${Math.max(0, Math.min(50, x.c.round || 0))}%`;
      const cr = String(x.c.crop || '').split(':').map(Number);
      if (cr.length === 2 && cr[0] > 0 && cr[1] > 0) {
        // Chieu cao % khung = be rong % * (W/H) / ti le crop.
        el.style.height = `${(x.c.scale || 60) * (1080 / 1920) * cr[1] / cr[0]}%`;
        el.style.objectFit = 'cover';
      }
      el._c = true;                   // can neo theo TAM anh
      el._vid = isBvid;
    }
    // Thu tu noi bo: B-roll (0) -> Remotion (1) -> Chu (2). Hook/Nguon van
    // la sibling z-index 3/4 nam tren ca #pvov nhu truoc.
    el.style.zIndex = x.kind === 'text' ? 2 : 0;
    el._clip = x.c;
    // Anh ve xong moi biet ty le that -> ve lai khung chon. Khong co dong nay
    // thi khung chon giu nguyen kich thuoc doan luc anh chua tai.
    const loaded = () => { el._bb = undefined; paintOvEdit(); };
    if (isBvid) el.onloadedmetadata = loaded; else el.onload = loaded;
    // pointer-events chi bat cho the DANG CHON (class 'sel' do paintOvEdit dat),
    // nen handler nay khong the cuop chuot cua cac lop phu khac.
    el.onmousedown = ev => { if (el.classList.contains('sel')) ovDrag(ev, 'move'); };
    box.appendChild(el);
    ovEls.push(el);
  }
  const host = document.createElement('div');
  host.id = 'pvrem'; host.className = 'pvrem';
  box.appendChild(host); buildRemotionEls(host);
}

// Dat lai vi tri / do mo cua cac lop phu theo giay t. Cong thuc lay tu ovAt(),
// vi tri tinh ra PIXEL cua khung xem thu — ben render tinh ra pixel cua khung
// 1080x1920, hai ben cung mot ty le nen ket qua trung nhau.
// The <img> dai dien cho mot clip. Clip dung preset co NHIEU the — tra ve dung
// the CHU: khung chon, hop alpha va moi phep can le deu do tren vung chu, khong
// phai tren tam gradient phu kin khung (no luon la ca khung, do ra vo nghia).
const ovElOf = c => ovEls.find(x => x._clip === c
                                 && (!x._part || x._part === 'text'))
                 || remPreviewEls.find(x => x._clip === c) || null;

function paintOverlays(t) {
  for (const el of ovEls) {
    const st = ovAt(el._st ? fxPartClip(el._clip, el._st) : el._clip, t);
    if (!st) {
      if (el._vid && !el.paused) el.pause();
      el._active = false;
      if (el.style.display !== 'none') el.style.display = 'none';
      continue;
    }
    if (el.style.display === 'none') el.style.display = '';
    if (el._c) {
      const rr = Math.max(0, Math.min(50, el._clip.round || 0));
      const er = el.getBoundingClientRect();
      const br = `${(rr / 100 * Math.min(er.width, er.height)).toFixed(2)}px`;
      if (el._br !== br) { el.style.borderRadius = br; el._br = br; }
    }
    if (el._vid) {
      const want = (el._clip.in || 0) + (t - (el._clip.at || 0));
      const drift = (el.currentTime || 0) - want;
      // Chi seek khi clip vua hien hoac lech rat xa. Trong luc phat, sua sai
      // so nho bang playbackRate de khong bat decoder nhay keyframe lien tuc.
      if (!el._active || Math.abs(drift) > (PVRUN ? 0.75 : 0.02)) {
        try { el.currentTime = Math.max(0, want); } catch (e) {}
      }
      if (PVRUN) {
        el.playbackRate = Math.abs(drift) < 0.04 ? 1 : (drift > 0 ? 0.96 : 1.04);
        if (el.paused) el.play().catch(() => {});
      } else {
        if (!el.paused) el.pause();
        if (el.playbackRate !== 1) el.playbackRate = 1;
      }
      el._active = true;
    }
    const a = st.alpha.toFixed(3);
    if (el._a !== a) { el.style.opacity = a; el._a = a; }
    const tf = (el._c ? 'translate(-50%,-50%) ' : '')
      + `translate(${(st.dx * PVW).toFixed(2)}px,${(st.dy * PVH).toFixed(2)}px)`;
    if (el._tf !== tf) { el.style.transform = tf; el._tf = tf; }
  }
  paintRemotion(t);
}

function paintRemotion(t) {
  const host = $('pvrem');
  if (!host) return;
  const arr = remotionArr(), fps = remotionFps();
  // Khong con "do dai container" rieng: clip nao dang chay thi layer con song,
  // dung nhu b-roll va the chu.
  const rootOn = !!REM && arr.length > 0 && !layOff('remotion')
                 && arr.some(c => remClipFrame(c, t) != null);
  if (!rootOn) {
    host.style.display = 'none'; stopRemotionPreview(); return;
  }
  host.style.display = '';
  const rw = Math.max(1, +(REM.width || 1080));
  const rh = Math.max(1, +(REM.height || 1920));
  const scale = PVW / rw;
  host.style.height = `${(PVW * rh / rw / Math.max(1, PVH) * 100).toFixed(4)}%`;
  host.style.backgroundColor = 'transparent';
  host.style.backgroundColor = REM.background || 'transparent';

  for (const el of remPreviewEls) {
    const c = el._clip, local = remClipFrame(c, t), media = el._media;
    if (local == null) {
      el.style.display = 'none';
      if (media && media.tagName === 'VIDEO' && !media.paused) media.pause();
      el._active = false;
      continue;
    }
    el.style.display = 'block';
    // Dat bang % khung y het b-roll: x/y la TAM, scale la be ngang. Nho vay
    // khung chon, keo, phong, can le dung chung code voi hai layer kia.
    const num = (v, d) => Number.isFinite(+v) ? +v : d;
    el.style.left = `${num(c.x, 50)}%`;
    el.style.top = `${num(c.y, 50)}%`;
    el.style.width = `${num(c.scale, 60)}%`;
    el.style.height = 'auto';
    const radius = Math.max(0, Math.min(50, num(c.round, 0)));
    el.style.borderRadius = radius + '%';
    el.style.overflow = radius ? 'hidden' : 'visible';
    el.style.zIndex = String(arr.indexOf(c));

    const mot = remMotionAt(c.anim_in, local,
      Math.max(1, Math.round((+c.dur || 1) * fps)),
      Math.max(1, Math.round((+c.adur || .5) * fps)));
    // Moi do dai TINH BANG PIXEL trong transform deu la pixel cua khung
    // composition (1080x1920), phai quy ve pixel cua khung xem thu. Ke ca
    // `perspective`: de nguyen 1200px tren mot the rong ~310px thi cu lat
    // trong preview phang hon han ban render. Dung co `g` — mot preset chi co
    // mot phep moi loai, nhung de sot thi lan sau them preset la lech ngay.
    const motionTf = mot.transform
      .replace(/translateY\(([-0-9.]+)px\)/g, (_, n) => `translateY(${(+n * scale).toFixed(3)}px)`)
      .replace(/translateX\(([-0-9.]+)px\)/g, (_, n) => `translateX(${(+n * scale).toFixed(3)}px)`)
      .replace(/perspective\(([-0-9.]+)px\)/g, (_, n) => `perspective(${(+n * scale).toFixed(3)}px)`);
    // blur cung la pixel cua composition. Khong dat lai '' thi clip doi tu
    // blur-in sang preset khac van dinh nguyen do mo cu.
    el.style.filter = mot.filter
      ? mot.filter.replace(/blur\(([-0-9.]+)px\)/g,
          (_, n) => `blur(${(+n * scale).toFixed(3)}px)`)
      : '';
    // Hop neo theo TAM (giong b-roll), nen phai dua goc tren-trai ve tam
    // truoc moi phep khac — dung thu tu ma ManifestComposition dang dung.
    el.style.transform = ['translate(-50%, -50%)', motionTf]
      .filter(Boolean).join(' ');
    el.style.opacity = String(mot.opacity);

    if (c.type === 'text') {
      el.style.color = c.color || '#ffffff';
      el.style.fontFamily = c.fontFamily || 'Arial, sans-serif';
      el.style.fontSize = `${Math.max(1, num(c.fontSize, 72)) * scale}px`;
      el.style.fontWeight = c.fontWeight == null ? '700' : String(c.fontWeight);
      el.style.lineHeight = String(num(c.lineHeight, 1.15));
      el.style.textAlign = c.textAlign || 'left';
      el.style.backgroundColor = c.backgroundColor || 'transparent';
      el.style.padding = `${Math.max(0, num(c.padding, 0)) * scale}px`;
      el.style.whiteSpace = 'pre-wrap';
    } else if (media) {
      media.style.objectFit = c.fit || 'cover';
      if (media.tagName === 'VIDEO') {
        const want = (Math.max(0, num(c.trimBefore, 0)) + local) / fps;
        const drift = (media.currentTime || 0) - want;
        media.volume = Math.max(0, Math.min(1, num(c.volume, 1)));
        if (!el._active || Math.abs(drift) > (PVRUN ? .75 : .02)) {
          try { media.currentTime = want; } catch (e) {}
        }
        if (PVRUN) {
          media.playbackRate = Math.abs(drift) < .04 ? 1 : (drift > 0 ? .96 : 1.04);
          if (media.paused) media.play().catch(() => {});
        } else {
          if (!media.paused) media.pause();
          if (media.playbackRate !== 1) media.playbackRate = 1;
        }
      }
    }
    el._active = true;
  }
}

// ------------------------------------- keo thang tren khung de dat vi tri
// O nhap X/Y van con, nhung cach chinh la keo. Chi clip DANG CHON va DANG hien
// tai playhead moi keo duoc — keo mot clip khong nhin thay thi khong biet minh
// dang lam gi.
function ovSelEl() {
  if (SELKIND === 'scene') {
    const hit = PLAN && PLAN.length ? sceneAt(PVT) : {i: -1};
    if (hit.i !== SEL) return null;
    const el = $('pvzoom');
    el._clip = PLAN[SEL]; el._scene = true;
    return el;
  }
  if (!OV_KINDS.has(SELKIND)) return null;
  const c = ovArr(SELKIND)[SELI];
  if (!c || !ovAt(c, PVT)) return null;
  return ovElOf(c);
}

// Hop vien cua the chu: PNG kin khung nhung phan lon trong suot, doc alpha ra
// canvas de biet chu that su nam o dau. Anh cung goc nen canvas khong bi nhiem.
function textBBox(el) {
  if (el._bb !== undefined) return el._bb;
  if (!el.complete || !el.naturalWidth) return null;
  try {
    const w = 108, h = 192;
    const cv = document.createElement('canvas');
    cv.width = w; cv.height = h;
    const cx = cv.getContext('2d', {willReadFrequently: true});
    cx.drawImage(el, 0, 0, w, h);
    const d = cx.getImageData(0, 0, w, h).data;
    let x0 = w, y0 = h, x1 = -1, y1 = -1;
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      if (d[(y * w + x) * 4 + 3] > 12) {
        if (x < x0) x0 = x; if (x > x1) x1 = x;
        if (y < y0) y0 = y; if (y > y1) y1 = y;
      }
    }
    el._bb = x1 < 0 ? null
      : {x: x0 / w, y: y0 / h, w: (x1 - x0 + 1) / w, h: (y1 - y0 + 1) / h};
  } catch (e) { el._bb = null; }
  return el._bb;
}

// Ve khung chon + dau neo + vach can giua. Goi moi frame nen chi ghi khi doi.
function paintOvEdit() {
  const box = $('pvedit'), el = ovSelEl();
  $('pvov').classList.toggle('edit', !!el);
  $('pvzoom').classList.toggle('scene-edit', !!el && !!el._scene);
  let ui = box.querySelector('.ovbox'), pin = box.querySelector('.ovpin');
  for (const x of ovEls) x.classList.toggle('sel', x === el);
  // The cua layer Remotion nam o host rieng nhung cung luat: chi the DANG
  // CHON moi nhan chuot, nen no khong cuop cu bam cua lop phu khac.
  for (const x of remPreviewEls) x.classList.toggle('sel', x === el);
  if (!el) {
    if (ui) ui.remove();
    if (pin) pin.remove();
    return;
  }
  const c = el._clip, isTx = SELKIND === 'text', isScene = SELKIND === 'scene';
  // Khung scene do truc tiep tu DOM da gom chuyen dong vao/ra; B-roll/text
  // van can cong vector hieu ung vi hop cua chung dat theo toa do goc.
  const st = isScene ? {dx: 0, dy: 0} : (ovAt(c, PVT) || {dx: 0, dy: 0});
  // Dung lai the cu, NHUNG phai dung lai ca ruot khi doi loai clip: b-roll co
  // tay nam goc de phong, the chu thi khong. Truoc day chi tao mot lan nen
  // chon chu roi chon b-roll la mat tay nam, va nguoc lai thi thua mot tay nam
  // khong lam gi.
  if (!ui) {
    ui = document.createElement('div');
    ui.className = 'ovbox';
    box.appendChild(ui);
  }
  if (ui._kind !== SELKIND) {
    ui._kind = SELKIND;
    ui.innerHTML = isTx
      ? '<b class="txw txwl" title="Kéo để đổi bề ngang chữ"></b>'
        + '<b class="txw txwr" title="Kéo để đổi bề ngang chữ"></b>'
      : '<b class="ovsize nw" title="Kéo góc để đổi cỡ"></b>'
        + '<b class="ovsize ne" title="Kéo góc để đổi cỡ"></b>'
        + '<b class="ovsize sw" title="Kéo góc để đổi cỡ"></b>'
        + '<b class="ovsize se" title="Kéo góc để đổi cỡ"></b>';
    if (isTx) ui.querySelectorAll('.txw').forEach(h => {
      h.onmousedown = e => ovDrag(e, 'textw');
    });
    else ui.querySelectorAll('.ovsize').forEach(h => {
      h.onmousedown = e => ovDrag(e, 'size');
    });
  }
  // b-roll: hop chinh la o cua anh. the chu: hop la vung chu thuc te doc tu alpha
  let L, T, Wd, Hg;
  if (isTx) {
    const bb = textBBox(el);
    if (!bb) { ui.style.display = 'none'; }
    else {
      ui.style.display = '';
      // Khung ngang la BE RONG WRAP, khong phai rieng pixel chu dang co.
      // Nho vay hai tay nam the hien dung thu se thay doi: keo hep thi Pillow
      // tu xuong dong, keo rong thi chu dan ra tren it dong hon. O che do w tu
      // dong thi chinh o wrap da om sat chu, nen hai thu la mot.
      Wd = textWrapW(c);
      L = (c.x == null ? 50 : c.x) - Wd / 2;
      T = bb.y * 100; Hg = bb.h * 100;
    }
  } else if (isScene) {
    // #pvzoom co the van kin canvas trong che do chuyen dong cu. sceneBox()
    // moi la hop noi dung that sau crop/scale va co the vuot ra ngoai Preview.
    const sb = sceneBox(c, VIDS[c.src] ? $('pvvid') : $('pvimg'));
    L = sb.l / PVW * 100; T = sb.t / PVH * 100;
    Wd = sb.w / PVW * 100; Hg = sb.h / PVH * 100;
  } else {
    // Chieu cao lay tu chinh the anh (height:auto nen no theo ty le that), dung
    // tinh tu naturalWidth: luc anh chua tai xong naturalWidth = 0, tinh ra hop
    // vuong sai hoan toan. Chua do duoc thi danh dau de lan sau ve lai, khong
    // duoc cache — cache lai la hop giu nguyen so sai cho toi khi bam cho khac.
    const h = el.offsetHeight;              // BO CUC, xem clipFrame()
    Wd = c.scale;
    Hg = h ? h / PVH * 100 : c.scale;
    if (!h) ui._s = null;
    L = (c.x == null ? 50 : c.x) - Wd / 2;
    T = (c.y == null ? 50 : c.y) - Hg / 2;
  }
  if (L != null) {
    const s = `left:${L + st.dx * 100}%;top:${T + st.dy * 100}%;`
            + `width:${Wd}%;height:${Hg}%`;
    if (ui._s !== s) { ui.style.cssText = s; ui._s = s; }
  }
  if (isTx) {
    if (!pin) { pin = document.createElement('div'); pin.className = 'ovpin';
                box.appendChild(pin); }
    const ps = `left:${(c.x == null ? 50 : c.x) + st.dx * 100}%;`
             + `top:${(c.y == null ? 50 : c.y) + st.dy * 100}%`;
    if (pin._s !== ps) { pin.style.cssText = ps; pin._s = ps; }
  } else if (pin) pin.remove();
}

function snapGuide(vert, on) {
  const box = $('pvedit');
  const id = vert ? 'ovsnapv' : 'ovsnaph';
  let g = box.querySelector('#' + id);
  if (!on) { if (g) g.remove(); return; }
  if (!g) {
    g = document.createElement('div');
    g.className = 'ovsnap'; g.id = id;
    g.style.cssText = vert ? 'left:50%;top:0;bottom:0;width:1px'
                           : 'top:50%;left:0;right:0;height:1px';
    box.appendChild(g);
  }
}

function ovDrag(e, mode) {
  const kind = SELKIND;
  const c = kind === 'scene' ? PLAN[SEL] : ovArr(kind)[SELI];
  if (!c) return;
  if (kindLock(kind)) return;         // khoa layer thi khoa ca duong keo nay
  e.preventDefault(); e.stopPropagation();
  const isTx = kind === 'text', isScene = kind === 'scene';
  if (isScene) sceneMakeCustom(c);
  const x0 = c.x == null ? 50 : c.x, y0 = c.y == null ? 50 : c.y;
  const s0 = c.scale, mx = e.clientX, my = e.clientY;
  const r = $('pvov').getBoundingClientRect();
  const picked = ovSelEl();
  const pickedRect = picked && !isScene ? picked.getBoundingClientRect() : null;
  const size0 = isScene ? sceneBox(c, VIDS[c.src] ? $('pvvid') : $('pvimg'))
    : pickedRect ? {w: pickedRect.width, h: pickedRect.height} : null;
  const cx0 = pickedRect && !isScene ? pickedRect.left + pickedRect.width / 2
                                    : r.left + r.width * (x0 / 100);
  const cy0 = pickedRect && !isScene ? pickedRect.top + pickedRect.height / 2
                                    : r.top + r.height * (y0 / 100);
  const halfW0 = Math.max(2, size0 ? size0.w / 2 : 2);
  const halfH0 = Math.max(2, size0 ? size0.h / 2 : 2);
  // Chia cho khoang cach ngay luc bam de khong bi nhay scale khi tay nam 9px
  // nam lech ra ngoai vien. Cong thuc dung ca X/Y nen ca bon goc deu tu nhien.
  const cornerD0 = Math.max(Math.abs(mx - cx0) / halfW0,
                            Math.abs(my - cy0) / halfH0, 0.05);
  const scale0 = Number.isFinite(+s0) ? +s0 : (isScene ? 100 : 60);
  const dragHost = isScene ? $('pvzoom') : $('pvov');
  dragHost.classList.add('drag');
  const snap = (v, m) => Math.abs(v - m) < 1.2 ? m : v;
  const move = ev => {
    if (mode === 'size') {
      // neo la TAM anh nen keo goc la phong deu ca hai ben quanh tam
      const cornerD = Math.max(Math.abs(ev.clientX - cx0) / halfW0,
                               Math.abs(ev.clientY - cy0) / halfH0);
      const hi = isScene ? 400 : 200;
      c.scale = Math.max(5, Math.min(hi,
        Math.round(scale0 * cornerD / cornerD0 * 10) / 10));
    } else if (mode === 'textw') {
      // Hai tay nam cung doi bề ngang quanh TAM x; khong scale/meo PNG.
      // text_render.py se wrap lai theo w moi, nen hep -> nhieu dong, rong ->
      // it dong. Lam tron 0.1% de keo muot ma plan khong day so rac.
      const cx = r.left + r.width * (x0 / 100);
      c.w = Math.max(10, Math.min(100,
        Math.round(Math.abs(ev.clientX - cx) * 2 / r.width * 1000) / 10));
    } else {
      let nx = x0 + (ev.clientX - mx) / r.width * 100;
      let ny = y0 + (ev.clientY - my) / r.height * 100;
      nx = snap(nx, 50); ny = snap(ny, 50);
      snapGuide(true, Math.abs(nx - 50) < 0.001);
      snapGuide(false, Math.abs(ny - 50) < 0.001);
      c.x = Math.max(0, Math.min(100, Math.round(nx * 10) / 10));
      c.y = Math.max(0, Math.min(100, Math.round(ny * 10) / 10));
    }
    if (isTx) { ovStyleDirty(c); }
    else if (isScene) { paintStage(PVT); }
    else { syncOvEl(c); }
    paintOvEdit();
    syncOvFields(c, isTx, kind);
  };
  const up = () => {
    document.removeEventListener('mousemove', move);
    document.removeEventListener('mouseup', up);
    dragHost.classList.remove('drag');
    snapGuide(true, false); snapGuide(false, false);
    // Keo tren Preview chi doi x/y/scale/frame; khong gia tri nao trong do
    // quyet dinh hinh hoc hay noi dung cua clip tren timeline. Goi redraw() o
    // day se huy va tao lai tat ca thumbnail (dac biet cac the <video>) moi
    // lan tha chuot, lam ca layer chop mot cai du state khong doi. Preview va
    // khung chon da duoc cap nhat tung frame o move(), chi can chot autosave.
    savePlanSoon();
  };
  document.addEventListener('mousemove', move);
  document.addEventListener('mouseup', up);
}

// Trong lúc kéo chỉ sửa style của the dang co, KHONG redraw ca ban dung: redraw
// dung lai toan bo track va tai lai anh, keo se giat.
function syncOvEl(c) {
  // The cua layer Remotion nam o mot host khac (#pvrem) nhung dung cung he %,
  // nen keo/phong tren khung xem thu di chung mot duong voi b-roll.
  for (const el of remPreviewEls) {
    if (el._clip !== c) continue;
    el.style.left = c.x + '%'; el.style.top = c.y + '%';
    el.style.width = c.scale + '%';
  }
  for (const el of ovEls) {
    if (el._clip !== c) continue;
    el.style.left = c.x + '%'; el.style.top = c.y + '%';
    el.style.width = c.scale + '%';
    if (c.crop) {
      const r = c.crop.split(':').map(Number);
      el.style.height = `${c.scale * (1080 / 1920) * r[1] / r[0]}%`;
    }
  }
}

// The chu doi vi tri la doi ca tam PNG (Pillow ve chu o dung toa do do), nen
// phai xin anh moi. Cho im 180ms roi moi xin de keo khong ban hang chuc request.
//
// GOM THEO TAP, khong phai theo mot clip. Ban cu giu dung mot clip trong closure
// va `clearTimeout` moi lan goi — dung cho viec no sinh ra (keo MOT clip), nhung
// sai han khi nhieu clip cung doi trong mot nhip: can le / can deu goi ham nay
// cho tung the chu trong vung chon, va moi lan goi HUY lan truoc, nen chi tam
// PNG cua clip CUOI CUNG duoc ve lai. Cac the con lai giu nguyen anh cu — toa
// do da doi trong plan ma tren man hinh khong nhuc nhich.
//
// Nguy hon la lan bam ke tiep: `_bb` cua chung da duoc day theo (xem nudgeClip)
// nen phep tinh tuong chung DA di chuyen, trong khi pixel thi chua. Moi lan bam
// vi vay ra mot ket qua khac — dung trieu chung "bam lan 2 lan 3 lai khac di".
let ovTm = null, ovDirty = new Set();
function ovStyleDirty(c) {
  ovDirty.add(c);
  clearTimeout(ovTm);
  ovTm = setTimeout(() => {
    const want = ovDirty;
    ovDirty = new Set();
    for (const el of ovEls)
      if (want.has(el._clip)) {
        el._bb = undefined;
        // Tam gradient khong dinh gi toi chu hay cho dat — xin lai la mot vong
        // len server cho dung tam anh vua co.
        if (el._part !== 'bg') el.src = textURL(el._clip, el._part);
      }
    ovSig = '';                       // buoc buildOverlayEls dung lai chu ky moi
    // Clip dung preset: doi x/y/chu la CHO DAT cua tung lop cung doi, ma so do
    // chi bo ve moi biet. Doi src thoi thi anh moi ve dung o cho cu.
    let fx = false;
    want.forEach(c => { if (fxOf(c)) { fxBoxes(c); fx = true; } });
    if (fx) { buildOverlayEls(); paintStage(PVT); paintOvEdit(); }
  }, 180);
}

// Hang property khong con o Ngang/Doc — chi con o duy nhat can dong bo trong
// luc keo la "Cỡ (%)" cua b-roll, va hai o X/Y trong popup kieu chu neu no
// dang mo.
function syncOvFields(c, isTx, kind = SELKIND) {
  if (isTx) {
    const x = $('tsX'), y = $('tsY'), w = $('tsWi');
    if (x) x.value = c.x;
    if (y) y.value = c.y;
    if (w) w.value = textStyle(c).w;
  } else if (kind === 'scene' && $('ispsc')) {
    $('ispsc').value = c.scale;
  } else if ($('ovS')) {
    $('ovS').value = c.scale;
  }
}

// Phim mui ten day tung buoc nho — keo chuot tren khung 186px thi 1px da la
// nua phan tram, khong tia duoc.
document.addEventListener('keydown', e => {
  if (SELKIND !== 'scene' && SELKIND !== 'broll' && SELKIND !== 'text') return;
  if ($('mask')) return;                      // dang mo popup
  const t = e.target.tagName;
  if (t === 'INPUT' || t === 'TEXTAREA' || t === 'SELECT') return;
  const d = {ArrowLeft: [-1, 0], ArrowRight: [1, 0],
             ArrowUp: [0, -1], ArrowDown: [0, 1]}[e.key];
  if (!d) return;
  const c = SELKIND === 'scene' ? PLAN[SEL] : ovArr(SELKIND)[SELI];
  if (!c) return;
  if (kindLock(SELKIND)) { e.preventDefault(); toast('Layer đang khoá'); return; }
  e.preventDefault();
  if (SELKIND === 'scene') sceneMakeCustom(c);
  const step = e.shiftKey ? 0.25 : 1;
  c.x = Math.max(0, Math.min(100,
    Math.round(((c.x == null ? 50 : c.x) + d[0] * step) * 100) / 100));
  c.y = Math.max(0, Math.min(100,
    Math.round(((c.y == null ? 50 : c.y) + d[1] * step) * 100) / 100));
  redraw();
});

// Phim tat cua ban dung — chi an khi CHUOT dang o trong panel Ban dung.
// Do bang :hover chu khong theo o dang duoc chon: vua bam mot nut tren thanh
// cong cu xong thi tieu diem con nam o nut do, ma phim cach luc do phai la
// play chu khong phai bam lai chinh nut vua bam.
function deckKey(e) {
  if ($('mask')) return false;                // dang mo popup
  const t = e.target;
  if (t.isContentEditable) return false;
  const tag = t.tagName;
  // O nhap co nep hoan tac rieng cua trinh duyet, dung gianh cua no
  if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return false;
  const deck = $('p-deck');
  if (!deck || !deck.matches(':hover')) return false;
  // Project vua xoa layer cuoi van can Ctrl/Cmd+Z va Ctrl/Cmd+V de khoi phuc.
  // Rieng play tu tu kiem tra hasAnyLayer()/planTotal() trong pvPlay().
  return !!cur && Array.isArray(PLAN);
}

// Phim cach = phat/dung khung xem thu. preventDefault chan ca hai nep mac dinh
// cua trinh duyet: cuon trang, va kich hoat nut dang co tieu diem (voi <button>
// nep nay no chay o keyup, chan tu keydown la du).
document.addEventListener('keydown', e => {
  if (e.code !== 'Space' && e.key !== ' ') return;
  if (e.metaKey || e.ctrlKey || e.altKey) return;
  if (!deckKey(e)) return;
  e.preventDefault();
  pvPlay();
});

// Esc = thoat che do chon vung voice. Khong qua deckKey(): Esc la phim
// "huy" chung, phai an ke ca khi con tro da roi khoi panel Ban dung.
document.addEventListener('keydown', e => {
  if (e.key === 'Escape' && VSEL && !$('mask')) { e.preventDefault(); vselExit(); }
});

// Khoa o MOT cong chung, khong dua vao danh sach CSS tung panel: UI them nut
// moi sau nay cung khong duoc lot. Chi ba thao tac chi-de-xem con hoat dong:
// ve Home, phat/dung preview, va xem toan man hinh.
const AUTO_VIEW_ONLY = '#workhome,#tlplay,#pvfs';
function automationViewTarget(t) {
  return t && t.closest && t.closest(AUTO_VIEW_ONLY);
}
function blockAutomationPointer(e) {
  if (!AUTLOCK || !$('deckwrap')?.contains(e.target) || automationViewTarget(e.target)) return;
  e.preventDefault(); e.stopImmediatePropagation();
}
['pointerdown','mousedown','touchstart','click','dblclick','contextmenu',
 'dragstart','dragover','drop','change','input','beforeinput'].forEach(type =>
  document.addEventListener(type, blockAutomationPointer, {capture:true, passive:false}));
document.addEventListener('keydown', e => {
  if (!AUTLOCK || automationViewTarget(e.target)) return;
  const deck = $('p-deck'), inside = deck && deck.contains(e.target);
  if (!inside && !(deck && deck.matches(':hover'))) return;
  if (e.code === 'Space' || e.key === 'Escape' || e.key === 'Tab') return;
  const k = (e.key || '').toLowerCase();
  const editKey = ['arrowleft','arrowright','arrowup','arrowdown','delete',
                   'backspace','enter'].includes(k)
    || ((e.ctrlKey || e.metaKey) && ['c','v','x','z'].includes(k))
    || e.target.matches?.('input,textarea,select,[contenteditable="true"]');
  if (editKey) { e.preventDefault(); e.stopImmediatePropagation(); }
}, true);

// Ctrl/Cmd + C / V = chep / dan ca clip. deckKey() da chan khi tieu diem nam
// trong o nhap, nen khong gianh mat Ctrl+C cua nguoi dang boi chu.
document.addEventListener('keydown', e => {
  const k = (e.key || '').toLowerCase();
  if (k !== 'c' && k !== 'v') return;
  if (!(e.ctrlKey || e.metaKey) || e.shiftKey || e.altKey) return;
  if (AUTLOCK || !deckKey(e)) return;
  if (k === 'c' ? copyClips() : pasteClips()) e.preventDefault();
});

// Del / Backspace = bo clip dang chon (hoac ca vung chon nhieu).
document.addEventListener('keydown', e => {
  if (e.key !== 'Delete' && e.key !== 'Backspace') return;
  if (e.metaKey || e.ctrlKey || e.altKey) return;
  if (AUTLOCK || !deckKey(e)) return;
  e.preventDefault();
  delSel();
});

// Ctrl+Z (va Cmd+Z cho quen tay tren macOS) = hoan tac mot buoc.
// Shift+Ctrl+Z bo qua: chua co lam lai, de nguyen cho trinh duyet.
document.addEventListener('keydown', e => {
  if ((e.key || '').toLowerCase() !== 'z') return;
  if (!(e.ctrlKey || e.metaKey) || e.shiftKey || e.altKey) return;
  if (AUTLOCK || !deckKey(e)) return;
  e.preventDefault();
  if (!undo()) toast('Không còn bước nào để hoàn tác');
});

// ======================================== phong to khung xem thu (chi de nhin)
// Ctrl/⌘ + lan chuot khi con tro nam trong vung Preview: phong to/thu nho, va
// diem dang o duoi con tro dung yen. Day thuan tuy la kinh lup — khong mot gia
// tri nao trong plan doi theo, va moi phep tinh toa do ben trong van chay tren
// kich thuoc BO CUC (PVW/PVH doc bang offsetWidth, xem buildOverlayEls).
//
// Dat bang transform tren #stage thay vi doi --pvw: doi be ngang that se lam
// ca cot bo cuc lai, anh/video tai lai, va o bo cuc man hinh hep .stage con bi
// chieu cao quyet dinh be ngang chu khong nguoc lai.
let PVZ = 1, PVZX = 0, PVZY = 0;
const PVZ_MIN = 1, PVZ_MAX = 8;

function pvZoomApply() {
  const st = $('stage'), tag = $('pvzt');
  if (!st) return;
  if (PVZ <= 1.001) { PVZ = 1; PVZX = PVZY = 0; }
  st.style.transform = PVZ === 1 ? ''
    : `translate(${PVZX.toFixed(1)}px,${PVZY.toFixed(1)}px) scale(${PVZ.toFixed(3)})`;
  if (st.parentElement) st.parentElement.classList.toggle('zoomed', PVZ !== 1);
  if (tag) {
    tag.classList.toggle('on', PVZ !== 1);
    tag.textContent = Math.round(PVZ * 100) + '%';
  }
}

// Giu khung phu kin cot Preview khi da phong to: keo qua mep chi de lo nen den
// thi khong con biet minh dang nhin phan nao cua khung hinh nua.
function pvZoomClamp() {
  const st = $('stage'), col = st && st.parentElement;
  if (!st || !col) return;
  const cr = col.getBoundingClientRect();
  const bw = st.offsetWidth, bh = st.offsetHeight;
  if (!bw || !bh) return;
  const r = st.getBoundingClientRect();
  const ccx = r.left + r.width / 2 - PVZX;     // tam BO CUC cua stage
  const ccy = r.top + r.height / 2 - PVZY;
  const half = (base, colLo, colHi, cc, cur) => {
    const h = base * PVZ / 2;
    if (base * PVZ <= colHi - colLo) return 0;   // nho hon cot -> de no tu giua
    return Math.max(colHi - cc - h, Math.min(colLo - cc + h, cur));
  };
  PVZX = half(bw, cr.left, cr.right, ccx, PVZX);
  PVZY = half(bh, cr.top, cr.bottom, ccy, PVZY);
}

function pvZoomAt(cx, cy, f) {
  const st = $('stage');
  if (!st || !st.offsetWidth) return;
  const z0 = PVZ;
  const z1 = Math.max(PVZ_MIN, Math.min(PVZ_MAX, z0 * f));
  if (Math.abs(z1 - z0) < 1e-4) return;
  const r = st.getBoundingClientRect();
  // ty le cua diem duoi con tro trong khung hien tai — phai giu nguyen sau khi
  // phong, do moi la "chuot o dau zoom o do"
  const fx = (cx - r.left) / r.width, fy = (cy - r.top) / r.height;
  const bw = st.offsetWidth, bh = st.offsetHeight;
  const ccx = r.left + r.width / 2 - PVZX, ccy = r.top + r.height / 2 - PVZY;
  PVZ = z1;
  PVZX = (cx - fx * bw * z1 + bw * z1 / 2) - ccx;
  PVZY = (cy - fy * bh * z1 + bh * z1 / 2) - ccy;
  pvZoomClamp();
  pvZoomApply();
}

function initPvZoom() {
  const col = $('stage') && $('stage').parentElement;
  if (!col) return;
  col.addEventListener('wheel', e => {
    if (!e.ctrlKey && !e.metaKey) return;      // lan chuot tran van la cuon trang
    e.preventDefault();
    pvZoomAt(e.clientX, e.clientY, e.deltaY < 0 ? 1.12 : 1 / 1.12);
  }, {passive: false});
  // Keo voi CUNG phim bam do de di chuyen trong khung da phong. Phong to ma
  // khong keo duoc thi muon nhin goc khac phai zoom ra roi zoom lai o cho khac.
  // Dung Ctrl/⌘ nen khong bao gio cuop mat cu keo clip binh thuong.
  col.addEventListener('mousedown', e => {
    if (PVZ === 1 || !(e.ctrlKey || e.metaKey) || e.button !== 0) return;
    e.preventDefault(); e.stopPropagation();
    const x0 = e.clientX, y0 = e.clientY, ox = PVZX, oy = PVZY;
    col.classList.add('panning');
    const move = ev => {
      PVZX = ox + (ev.clientX - x0);
      PVZY = oy + (ev.clientY - y0);
      pvZoomClamp(); pvZoomApply();
    };
    const up = () => {
      col.classList.remove('panning');
      document.removeEventListener('mousemove', move);
      document.removeEventListener('mouseup', up);
    };
    document.addEventListener('mousemove', move);
    document.addEventListener('mouseup', up);
  }, true);
  const tag = $('pvzt');
  if (tag) tag.onclick = () => { PVZ = 1; PVZX = PVZY = 0; pvZoomApply(); };
}
initPvZoom();

// ------------------------------------------- chuyen canh tren khung xem thu
// Cua so chuyen canh cua ranh gioi i la [T, T+td] — dung mo hinh cua engine:
// phan chong lap cua xfade an vao phan NOI DAI cua canh trai (xem stitch()
// ben make_tiktok.py), chu khong nam giua giay ranh gioi.
function trAt(t) {
  if (!PLAN || PLAN.length < 2 || layOff('src')) return null;
  let acc = 0;
  for (let i = 1; i < PLAN.length; i++) {
    acc += PLAN[i - 1].dur;
    const tr = PLAN[i].tr;
    if (tr && t >= acc && t < acc + tr.dur)
      return {i, at: acc, td: tr.dur, fx: tr.fx, p: (t - acc) / tr.dur};
  }
  return null;
}

// Nhung kieu KHONG phai mot mat na alpha: hai tang truot qua nhau. Ve bang
// mat na thi chung ra giong mot cu lau, sai han cam giac. `a`/`b` la huong
// truot cua tang duoi / tang tren, tinh theo be ngang & chieu cao khung.
const TX_MOVE = {
  slideleft:   {a: [-1, 0], b: [ 1, 0]},
  slideright:  {a: [ 1, 0], b: [-1, 0]},
  slideup:     {a: [0, -1], b: [0,  1]},
  slidedown:   {a: [0,  1], b: [0, -1]},
  coverleft:   {a: [0,  0], b: [ 1, 0]},
  coverright:  {a: [0,  0], b: [-1, 0]},
  coverup:     {a: [0,  0], b: [0,  1]},
  coverdown:   {a: [0,  0], b: [0, -1]},
  revealleft:  {a: [-1, 0], b: [0,  0]},
  revealright: {a: [ 1, 0], b: [0,  0]},
  revealup:    {a: [0, -1], b: [0,  0]},
  revealdown:  {a: [0,  1], b: [0,  0]},
};
const TRMASK_N = 24;                   // PHAI trung MASK_N ben webui.py

// Moi kieu con lai duoc ve bang MAT NA sinh tu chinh ffmpeg: chay xfade giua
// mot khung den va mot khung trang thi ra dung profile alpha cua kieu do. Nho
// vay khong phai viet tay 46 cong thuc CSS — thu duy nhat co the sai la mot
// cong thuc chep lai khong khop voi ffmpeg, va o day khong con cong thuc nao
// de chep sai.
function trPaint(st) {
  const A = $('pvdeckA'), B = $('pvdeckB');
  if (!A || !B) return;
  const mask = v => { B.style.webkitMaskImage = B.style.maskImage = v; };
  if (!st) {
    B.classList.add('off');
    A.style.transform = B.style.transform = '';
    mask('');
    return;
  }
  B.classList.remove('off');
  const mv = TX_MOVE[st.fx];
  if (mv) {
    mask('');
    A.style.transform = `translate(${(mv.a[0] * st.p * PVW).toFixed(1)}px,${
      (mv.a[1] * st.p * PVH).toFixed(1)}px)`;
    B.style.transform = `translate(${(mv.b[0] * (1 - st.p) * PVW).toFixed(1)}px,${
      (mv.b[1] * (1 - st.p) * PVH).toFixed(1)}px)`;
    return;
  }
  A.style.transform = B.style.transform = '';
  const idx = Math.max(0, Math.min(TRMASK_N - 1, Math.floor(st.p * TRMASK_N)));
  mask(`url("/api/xfade-mask?fx=${encodeURIComponent(st.fx)}")`);
  B.style.webkitMaskRepeat = B.style.maskRepeat = 'no-repeat';
  // PVW/PVH doc bang offsetWidth nen la toa do CHUA nhan muc phong cua khung
  // xem thu — dung he quy chieu voi moi phep do khac ben trong #stage.
  B.style.webkitMaskSize = B.style.maskSize = `${(TRMASK_N * PVW).toFixed(1)}px 100%`;
  B.style.webkitMaskPosition = B.style.maskPosition = `${(-idx * PVW).toFixed(1)}px 0`;
}

// Ve MOT canh vao MOT tang. Tach ra khoi paintStage() de hai tang di qua dung
// cung mot duong — neu khong thi canh o tang B se duoc ve bang mot ban sao cua
// logic nay, va hai ban sao se troi khoi nhau ngay lan sua dau tien.
// O "can them source": co cho va do dai tren timeline nhung chua co file nao.
// Khung xem thu ve mot mang trong — KHONG duoc di tiep vao paintDeck(), o do
// srcURL('') se cho ra mot request anh hong moi frame.
function deckBlank(D) {
  const img = $(D.img), vid = $(D.vid), bg = $(D.bg), bgv = $(D.bgv);
  const wrap = $(D.wrap), motion = $(D.motion);
  img.style.display = 'none';
  vid.style.display = 'none'; vid.pause();
  bgv.style.display = 'none'; bgv.pause();
  bg.classList.remove('plain');
  bg.style.backgroundImage = 'none';
  setTF(bg, null, 'none');
  wrap.style.inset = '0'; wrap.style.left = wrap.style.top = '';
  wrap.style.width = wrap.style.height = '';
  wrap.style.borderRadius = '0'; wrap.style.opacity = '1';
  wrap.classList.remove('scene-edit');
  setTF(wrap, null, 'none'); setTF(motion, null, 'none'); panReset(motion);
  D.cur = -1;                      // canh sau phai duoc nap lai tu dau
}

function paintDeck(D, i, u, bgOn, editable) {
  const s = PLAN[i];
  if (s.need) { deckBlank(D); return; }
  const img = $(D.img), vid = $(D.vid), bg = $(D.bg), bgv = $(D.bgv);
  const wrap = $(D.wrap), motion = $(D.motion);
  const isVid = !!VIDS[s.src];
  const mv = motionAt(s.motion, amtFor(s.src, s.motion), u);
  const custom = sceneCustom(s);
  if (i !== D.cur) {
    D.cur = i;
    // Co anh nen thi lay lam nen, KHONG blur. Khong co thi giu nep cu: blur
    // chinh source. mv.fill = motion pan_* cat full-bleed, khong lo vien.
    const ownBg = bgOn ? `url("${fileURL(curInfo.bgimg)}")` : '';
    bg.classList.toggle('plain', bgOn);
    if (isVid) {
      img.style.display = 'none'; vid.style.display = '';
      const wanted = srcURL(s.src);
      if (vid.dataset.p !== wanted) {
        // Cung ly do voi img.onload ben duoi: panPlace() can videoWidth, ma
        // frame nay metadata chua ve.
        vid.pause(); vid.dataset.p = wanted;
        vid.onloadedmetadata = () => paintStage(PVT);
        vid.src = wanted; vid.load();
      }
      bg.style.backgroundImage = (!custom && mv.fill) ? 'none' : (ownBg || 'none');
      // Khong co anh Nen rieng: nhan chinh video thanh mot lop muted, cover +
      // blur. Day la dung nep cua build_custom_scene()/fit() ben engine.
      if (ownBg || (!custom && mv.fill)) {
        bgv.style.display = 'none'; bgv.pause();
      } else {
        bgv.style.display = 'block';
        if (bgv.dataset.p !== wanted) {
          bgv.pause(); bgv.dataset.p = wanted;
          bgv.src = wanted; bgv.load();
        }
      }
    } else {
      bgv.style.display = 'none'; bgv.pause();
      vid.style.display = 'none'; vid.pause();
      img.style.display = '';
      // panPlace() can naturalWidth, ma frame nay anh moi bat dau tai. Ve lai
      // mot lan khi co so do that: khong co dong nay thi canh pan_* dung yen o
      // khung dau tien cho toi luc co thao tac khac goi paintStage().
      img.onload = () => paintStage(PVT);
      img.src = srcURL(s.src);
      bg.style.backgroundImage = (!custom && mv.fill) ? 'none'
        : (ownBg || `url("${srcURL(s.src)}")`);
    }
  }
  const el = isVid ? vid : img;
  if (isVid) {
    const want = (s.in || 0) + u * s.dur;
    if (PVRUN) {
      // Cho the <video> tu phat bang bo giai ma phan cung, playhead chi giam
      // sat do lech. Truoc day moi frame deu gan currentTime — moi lan gan la
      // mot lan giai ma lai tu keyframe gan nhat, do chinh la cho giat va
      // cung la cho ngon CPU/GPU nhat.
      const d = vid.currentTime - want;
      if (Math.abs(d) > 0.30) {
        // Lech qua xa (tab bi an, video load cham, nguoi dung vua keo) — danh
        // chiu mot cu nhay, khong co cach nao bat kip bang toc do phat.
        try { vid.currentTime = want; } catch (e) {}
        vid.playbackRate = 1;
      } else if (Math.abs(d) > 0.04) {
        // Lech it — keo ve bang toc do phat. 4% khong nghe/nhin ra duoc nhung
        // du de bat kip trong vai giay, va khong ton them gi.
        vid.playbackRate = d > 0 ? 0.96 : 1.04;
      } else if (vid.playbackRate !== 1) {
        vid.playbackRate = 1;
      }
      if (vid.paused) vid.play().catch(() => {});
    } else {
      // Dung yen / dang keo playhead: tua chinh xac tung khung mot.
      if (!vid.paused) vid.pause();
      if (Math.abs(vid.currentTime - want) > 0.02) {
        try { vid.currentTime = want; } catch (e) {}
      }
    }
    // Nen blur video la mot decoder rieng, muted. Cho no bam cung playhead
    // nhu foreground; neu khong, dung/phat/tua se hien hai frame khac nhau.
    if (bgv.style.display !== 'none') {
      const bd = bgv.currentTime - want;
      if (PVRUN) {
        if (Math.abs(bd) > 0.30) {
          try { bgv.currentTime = want; } catch (e) {}
          bgv.playbackRate = 1;
        } else if (Math.abs(bd) > 0.04) {
          bgv.playbackRate = bd > 0 ? 0.96 : 1.04;
        } else if (bgv.playbackRate !== 1) {
          bgv.playbackRate = 1;
        }
        if (bgv.paused) bgv.play().catch(() => {});
      } else {
        if (!bgv.paused) bgv.pause();
        if (Math.abs(bd) > 0.02) {
          try { bgv.currentTime = want; } catch (e) {}
        }
      }
    }
  }
  if (custom) {
    const b = sceneBox(s, el), st = ovAt(s, u * s.dur, 0)
      || {alpha: 1, dx: 0, dy: 0};
    wrap.style.inset = 'auto';
    wrap.style.left = b.l.toFixed(2) + 'px';
    wrap.style.top = b.t.toFixed(2) + 'px';
    wrap.style.width = b.w.toFixed(2) + 'px';
    wrap.style.height = b.h.toFixed(2) + 'px';
    const rr = Math.max(0, Math.min(50, s.round || 0));
    wrap.style.borderRadius = (rr / 100 * Math.min(b.w, b.h)).toFixed(2) + 'px';
    wrap.style.opacity = st.alpha.toFixed(3);
    setTF(wrap, null, `translate(${(st.dx * PVW).toFixed(2)}px,${
      (st.dy * PVH).toFixed(2)}px)`);
    if (mv.fill) {
      if (!panApply(el, motion, mv, b.w, b.h, cropAr(s))) {
        el.style.objectFit = 'cover';
        el.style.objectPosition = `${mv.px}% ${mv.py}%`;
        setTF(motion, null, 'none'); panReset(motion);
      }
    } else {
      el.style.objectFit = s.crop ? 'cover' : 'contain';
      el.style.objectPosition = '50% 50%';
      panReset(motion);
      setTF(motion, `${mv.ox}% ${mv.oy}%`, scaleTF(mv.z));
    }
  } else {
    wrap.style.inset = '0'; wrap.style.left = wrap.style.top = '';
    wrap.style.width = wrap.style.height = '';
    wrap.style.borderRadius = '0'; wrap.style.opacity = '1';
    setTF(wrap, null, 'none');
    if (mv.fill) {
      if (!panApply(el, motion, mv, PVW, PVH)) {
        el.style.objectFit = 'cover';
        el.style.objectPosition = `${mv.px}% ${mv.py}%`;
        setTF(motion, null, 'none'); panReset(motion);
      }
    } else {
      el.style.objectFit = 'contain';
      el.style.objectPosition = {top: '50% 0%', bottom: '50% 100%'}[s.align]
                                || '50% 50%';
      const sceneScale = Math.max(5, Math.min(400,
        s.scale == null ? 100 : s.scale)) / 100;
      panReset(motion);
      setTF(motion, `${mv.ox}% ${mv.oy}%`, scaleTF(mv.z * sceneScale));
    }
  }
  wrap.classList.toggle('scene-edit', editable && SELKIND === 'scene' && SEL === i);
  // Vien blur phong theo canh (dung nhu render: FIT roi moi zoompan). Anh nen
  // do nguoi dung chon thi DUNG IM — engine chay zoompan rieng tren anh nguon.
  if (bg.classList.contains('plain')) {
    setTF(bg, null, 'none'); setTF(bgv, null, 'none');
  } else {
    const bgel = bgv.style.display !== 'none' ? bgv : bg;
    // Custom scene dan foreground tren nen dung im; plan cu zoom ca composite.
    const bz = custom ? 1 : (mv.fill ? 1 : mv.z);
    setTF(bgel, `${mv.ox}% ${mv.oy}%`, scaleTF(1.16 * bz));
  }
}

function paintStage(t) {
  paintOverlays(t);
  // Tat layer Canh chinh = khung xem thu khong con canh nao, dung nhu ban
  // render (run_one gui plan rong). Clip van con tren timeline de bat lai.
  const hit = (PLAN && PLAN.length && !layOff('src')) ? sceneAt(t) : {i: -1, u: 0};
  // Tat layer Nen = quay ve vien blur, dung nhu --no-bg ben engine.
  const bgOn = !!(curInfo && curInfo.bgimg) && !layOff('bg');
  if (hit.i < 0) {
    const img = $('pvimg'), vid = $('pvvid'), bg = $('pvbg'), bgv = $('pvbgvid');
    const wrap = $('pvzoom'), motion = $('pvmotion');
    const leftScene = DECK_A.cur >= 0;
    trPaint(null);
    img.style.display = 'none'; vid.style.display = 'none'; vid.pause();
    bgv.style.display = 'none'; bgv.pause();
    if (vid.playbackRate !== 1) vid.playbackRate = 1;
    if (bgv.playbackRate !== 1) bgv.playbackRate = 1;
    wrap.style.inset = '0'; wrap.style.left = wrap.style.top = '';
    wrap.style.width = wrap.style.height = '';
    wrap.style.borderRadius = '0'; wrap.style.opacity = '1';
    wrap.classList.remove('scene-edit');
    setTF(wrap, null, 'none'); setTF(motion, null, 'none'); panReset(motion);
    pvReset();
    document.querySelectorAll('#t-src .blk.now').forEach(x =>
      x.classList.remove('now'));
    if (bgOn) {
      bg.classList.add('plain');
      bg.style.backgroundImage = `url("${fileURL(curInfo.bgimg)}")`;
    } else {
      bg.classList.remove('plain'); bg.style.backgroundImage = 'none';
      setTF(bg, null, 'none');
    }
    if (leftScene) applyLevels();
    paintOvEdit();
    return;
  }
  const st = trAt(t);
  if (st) {
    // Trong cua so chuyen canh: tang A giu canh TRUOC (no con keo dai them
    // dung td giay — canh do duoc dung voi dur + td, nen `u` phai chia cho
    // dur + td, khong phai dur), tang B mang canh sap toi.
    const L = PLAN[st.i - 1];
    paintDeck(DECK_A, st.i - 1,
              (t - (st.at - L.dur)) / (L.dur + st.td), bgOn, false);
    paintDeck(DECK_B, st.i, (t - st.at) / PLAN[st.i].dur, bgOn, false);
  } else {
    paintDeck(DECK_A, hit.i, hit.u, bgOn, true);
    DECK_B.cur = -1;
  }
  trPaint(st);
  // 'now' = canh playhead dang chay qua. Khac han 'on' = canh dang chon —
  // playhead khong duoc doi lua chon cua nguoi dung. Tach khoi paintDeck() vi
  // no noi ve THOI DIEM, khong phai ve mot tang.
  if (hit.i !== pvNow) {
    pvNow = hit.i;
    document.querySelectorAll('#t-src .blk').forEach(x =>
      x.classList.toggle('now', +x.dataset.i === hit.i));
    applyLevels(PLAN[hit.i]);        // moi canh video co volume audio rieng
  }
  paintOvEdit();
}

// Dong ho cua timeline la PVT, KHONG phai currentTime cua thang <audio> —
// the audio khong tua qua duoc do dai file, nen playhead se bi ket trong pham
// vi giong doc. Audio duoc keo theo PVT, tat khi ra ngoai vung co tieng.
let PVT = 0, PVRUN = false, PVLAST = 0;
const isRun = () => PVRUN;

function setTime(t) {
  PVT = Math.max(0, Math.min(planTotal(), t));
  syncAudio();
}

const inClip = (c, t) => c && c.dur > 0
  && t >= (c.at || 0) - 0.01 && t < (c.at || 0) + c.dur;

// Moi clip dang phat can mot the <audio> rieng: Voice/Nhac nay co nhieu lane,
// nen hai clip chong thoi gian phai nghe dong thoi giong het luc render.
const AUDIO_IDS = new WeakMap();
let AUDIO_SEQ = 0;
function audioId(c) {
  if (!AUDIO_IDS.has(c)) AUDIO_IDS.set(c, ++AUDIO_SEQ);
  return AUDIO_IDS.get(c);
}

// Keo cac the <audio> bam theo playhead: phat dung doan da cat, dung vi tri da
// dat. Clip het vung thi bo the cua rieng no, khong lam tat clip o lane khac.
function syncAudio() {
  const box = $('media');
  const mute = layOff('audio');
  [[VO, 'voice'], [MU, 'music']].forEach(([arr, kind]) => {
    const active = (PVRUN && !mute) ? arr.filter(x => inClip(x, PVT)) : [];
    const keep = new Set();
    for (const c of active) {
      const key = kind + '-' + audioId(c);
      keep.add(key);
      let el = box.querySelector(`audio[data-key="${key}"]`);
      if (!el) {
        el = document.createElement('audio');
        el.dataset.kind = kind; el.dataset.key = key;
        box.appendChild(el);
      }
      const path = audioPath(kind, c);
      if (!path) { if (!el.paused) el.pause(); continue; }
      if (el.dataset.p !== path) {
        el.pause(); el.dataset.p = path;
        el.src = fileURL(path) + (kind === 'voice' ? '&t=' + WKEY : '');
        el.load();
        applyLevels();
      }
      const want = (c.in || 0) + (PVT - (c.at || 0));
      if (Math.abs(el.currentTime - want) > 0.3) {
        try { el.currentTime = want; } catch (e) {}
      }
      if (el.paused) el.play().catch(() => {});
    }
    box.querySelectorAll(`audio[data-kind="${kind}"]`).forEach(el => {
      if (!keep.has(el.dataset.key)) { el.pause(); el.remove(); }
    });
  });

  // Audio con cua Remotion cung phat truc tiep tu manifest tren preview.
  // Moi clip mot the rieng de hai Sequence chong nhau duoc tron giong render.
  const rkeep = new Set();
  const ractive = (PVRUN && REM && !layOff('remotion'))
    ? remotionArr().filter(c => c.type === 'audio' && remClipFrame(c, PVT) != null)
    : [];
  for (const c of ractive) {
    const key = 'remotion-' + audioId(c); rkeep.add(key);
    let el = box.querySelector(`audio[data-key="${key}"]`);
    if (!el) {
      el = document.createElement('audio');
      el.dataset.kind = 'remotion'; el.dataset.key = key; box.appendChild(el);
    }
    const path = remPreviewURL(c.src);
    if (!path) { if (!el.paused) el.pause(); continue; }
    if (el.dataset.p !== path) {
      el.pause(); el.dataset.p = path; el.src = path; el.load();
    }
    const local = remClipFrame(c, PVT) || 0;
    const want = (Math.max(0, +c.trimBefore || 0) + local) / remotionFps();
    if (Math.abs(el.currentTime - want) > .3) {
      try { el.currentTime = want; } catch (e) {}
    }
    el.volume = Math.max(0, Math.min(1, Number.isFinite(+c.volume) ? +c.volume : 1));
    if (el.paused) el.play().catch(() => {});
  }
  box.querySelectorAll('audio[data-kind="remotion"]').forEach(el => {
    if (!rkeep.has(el.dataset.key)) { el.pause(); el.remove(); }
  });
}

// Vach chi thoi gian. Nam trong MAT PHANG NOI DUNG cua .tracks de cuon ngang
// cung clip, nen phai bu lai hai thu:
//
//   - cuon DOC: bu bang translateY(scrollTop) de vach luon noi tu thuoc sticky
//     xuong het phan layer dang nhin thay, thay vi troi len theo noi dung;
//   - cuon NGANG qua khoi cot nhan: .ph co z-index cao hon cot nhan sticky nen
//     no ve DE LEN ten layer — mot vach trang chay doc giua chu "CANH CHINH".
//     Ha z-index xuong duoi cot nhan thi lai chui xuong duoi ca thuoc thoi
//     gian (ca hang do la mot stacking context rieng), nen cach dung la an han
//     vach di dung luc no roi vao vung cot nhan.
function syncPh() {
  const box = $('tracks'), ph = $('ph');
  if (!box || !ph) return;
  const x = LABW + PVT * PXS;
  ph.style.left = x + 'px';
  ph.style.transform = `translateY(${box.scrollTop}px)`;
  ph.style.visibility = (x - box.scrollLeft) < LABW - 0.5 ? 'hidden' : '';
  if (VSEL) drawVsel();
}

function tickPlayhead() {
  const total = planTotal();
  if (!total) return;
  const now = performance.now();
  if (PVRUN) {
    PVT = Math.min(total, PVT + (now - PVLAST) / 1000);
    // Dang chon vung thi dung o thanh chi phai, khong chay tiep het video.
    const end = VSEL ? Math.min(total, VSEL.b) : total;
    if (PVT >= end - 0.01) { PVT = end; pvStop(); }
  }
  PVLAST = now;
  syncAudio();
  syncPh();
  $('pvclock').textContent = PVT.toFixed(1) + ' / ' + total.toFixed(1);
  paintStage(PVT);
  $('pvhook').style.opacity = hookAlpha(PVT);   // lop phu doc lap, mo dan o cuoi
  if (PVRUN) requestAnimationFrame(tickPlayhead);
}

// Do mo cua the hook tai thoi diem t. Nua giay cuoi mo dan ve 0 — khop dung
// voi fade=t=out:alpha=1 ma engine dung khi render.
const HOOK_FADE = 0.5;
function hookAlpha(t) {
  if (layOff('hook')) return 0;         // layer Hook dang tat mat
  if (!hookReady() || !inClip(HK, t)) return 0;
  const fd = Math.max(0, Math.min(HOOK_FADE, HK.dur / 2));
  const left = clipEnd(HK) - t;
  return fd > 0.01 && left < fd ? Math.max(0, left / fd) : 1;
}

function pvStop() {
  PVRUN = false;
  const v = $('pvvid');
  document.querySelectorAll('#media audio').forEach(a => { a.pause(); a.remove(); });
  if (v) { v.pause(); v.playbackRate = 1; }
  for (const el of ovEls) if (el._vid) {
    el.pause(); el.playbackRate = 1; el._active = false;
  }
  $('tlplay').textContent = '';
  $('tlplay').classList.remove('playing');
  $('tlplay').setAttribute('aria-label', 'Phát video');
}

function pvPlay() {
  if (!hasAnyLayer() || !planTotal()) return;
  if (PVRUN) { pvStop(); return; }
  if (VSEL) {
    // Bam Phat khi thanh trang dang ngoai vung -> nhay ve dau vung.
    if (PVT < VSEL.a || PVT >= VSEL.b - 0.01) PVT = VSEL.a;
  } else if (PVT >= planTotal() - 0.01) PVT = 0;
  PVRUN = true; PVLAST = performance.now();
  $('tlplay').textContent = '';
  $('tlplay').classList.add('playing');
  $('tlplay').setAttribute('aria-label', 'Dừng video');
  requestAnimationFrame(tickPlayhead);
}

// Nhip dap nen — chi de bat nhung thay doi ma noi sua khong tu ve lai: doi
// zoom (PXS day playhead sang cho khac) va sua do dai hook (doi do mo). Moi
// thu khac da co redraw() goi thang paintStage roi.
//
// Truoc day dong nay la setInterval(tickPlayhead, 200) tran: chay mai mai, ke
// ca luc dung yen va luc tab bi an. Moi lan tick no ghi lai transform,
// left, textContent, opacity — dung y het gia tri cu — nen trinh duyet van
// phai hop thanh lai khung hinh 5 lan/giay, WindowServer gong theo khong cong
// gi. Gio so sanh chu ky truoc khi ve, khong doi thi bo qua.
let pvSig = '';
setInterval(() => {
  if (PVRUN) return;            // dang phat: rAF trong tickPlayhead lo roi
  if (document.hidden) return;  // tab an: ve cung khong ai nhin
  const sig = [PVT, planTotal(), PXS, HK.at, HK.dur].join('|');
  if (sig === pvSig) return;
  pvSig = sig;
  tickPlayhead();
}, 200);

// ==================================================================== dock
function setDockStatus(text, cls, detail) {
  const el = $('status');
  el.textContent = text;
  el.className = 'st' + (cls ? ' ' + cls : '');
  el.title = detail || '';
}

function setRenderOutput(out, jid) {
  if (typeof out === 'string') out = {name: base(out), path: out};
  LAST_RENDER = out && out.path
    ? {name: out.name || base(out.path), path: out.path, job: jid || null} : null;
  const btn = $('reveal');
  if (!btn) return;
  btn.classList.toggle('on', !!LAST_RENDER);
  btn.title = LAST_RENDER
    ? `Mở Finder và chọn ${LAST_RENDER.name}`
    : 'Mở Finder và chọn clip vừa tạo';
}

function paintJobUi() {
  const pct = Math.max(0, Math.min(100, Math.round(JOB_PROGRESS || 0)));
  const rendering = JOB_KIND === 'render';
  const go = $('go');
  go.classList.toggle('working', rendering);
  go.textContent = rendering ? `● Đang tạo ${pct}%` : '● Tạo clip';

  if (isTtsJob(JOB_KIND) && (!JOB_FOLDER || JOB_FOLDER === cur) && curInfo) {
    const gen = $('voicegen');
    if (!gen) drawVoiceTrack();
    else {
      gen.style.setProperty('--progress', pct + '%');
      const label = $('voicegenpct');
      if (label) label.textContent = pct + '%';
    }
  }
}

function beginJobUi(kind, folder) {
  JOB_KIND = kind; JOB_FOLDER = folder || cur; JOB_PROGRESS = 0;
  if (kind === 'render') {
    setRenderOutput(null);
    RENDER_REV = PLAN_REV;
  }
  setDockStatus(isTtsJob(kind) ? 'đang tạo voice' : 'đang tạo clip', 'running');
  $('stop').disabled = false;
  updateBar();
}

// Job Nhap bai da xong phan media va folder da mo thanh ban dung, nhung buoc
// doc giong con chay tiep o nen. Nhan lay no vao bo trang thai chung de timeline
// trong y het mot lan tao voice binh thuong: clip cho tren track Giong, dong
// trang thai o dock, nut Dung bam duoc.
//
// Phai la ham o day chu khong viet thang trong openArticle(): trong do co mot
// bien `jobId` cung ten che mat bien chung, gan o do thi nut Dung tren dock
// khong co id nao de goi /api/cancel.
//
// `jobId` phai duoc gan TRUOC khi doi folder du co doc giong hay khong:
// select() goi reattachJob(), ma no thay folder nay con job dang chay thi cuop
// lay — dat lai JOB_KIND ve 'article' (dong trang thai thanh "đang tạo clip",
// clip cho tren track Giong dung im) va mo them mot vong poll() THU HAI tren
// cung mot id. Da co jobId thi reattachJob() thoat ngay o dong dau.
function adoptArticleJob(id, folder, pct, voice) {
  jobId = id;
  if (voice) {
    JOB_KIND = 'article-voice'; JOB_FOLDER = folder || cur;
    JOB_PROGRESS = pct || 0;
    setDockStatus('đang tạo voice', 'running');
    $('stop').disabled = false;
  }
  updateBar();
}

function releaseArticleJob(state, detail) {
  jobId = null;                 // finishJobUi() khong dong toi, poll() moi dong
  if (JOB_KIND) finishJobUi(state, detail); else updateBar();
}

function finishJobUi(state, detail) {
  const kind = JOB_KIND;
  JOB_KIND = null; JOB_FOLDER = null; JOB_PROGRESS = 0;
  $('stop').disabled = true;
  if (state === 'done')
    setDockStatus(isTtsJob(kind) ? 'đã tạo voice' : 'đã tạo clip', 'done', detail);
  else if (state === 'cancelled') setDockStatus('đã dừng', '', detail);
  else setDockStatus('lỗi', 'error', detail);
  updateBar();
  if (isTtsJob(kind) && curInfo) drawVoiceTrack();
}

async function revealRender() {
  if (!LAST_RENDER) return;
  const btn = $('reveal');
  btn.disabled = true;
  try {
    await api('/api/reveal', {method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({path: LAST_RENDER.path, job: LAST_RENDER.job})});
  } catch (e) {
    toast('Không mở được folder: ' + e.message);
  } finally { btn.disabled = false; }
}

function updateBar() {
  // Dieu kien duy nhat: project phai co it nhat mot layer co noi dung.
  const empty = !cur || !hasAnyLayer();
  $('go').disabled = empty || !!jobId || !!JOB_KIND;
  $('go').title = empty ? 'Thêm ít nhất một clip vào bất kỳ layer nào' : '';
  $('capcut').disabled = empty || !!jobId || !!JOB_KIND;
  paintJobUi();
}

// Server cu dang chay co the chua biet doc progress Remotion va tra ve 0 suot
// buoc encode. Doc dong log ngay tren client de job DANG CHAY cung hien duoc
// tien do sau khi reload trang; server moi van la nguon chinh qua j.progress.
function jobProgress(j) {
  let progress = Number(j && j.progress) || 0;
  if (!j || jobKind(j) !== 'render' || progress >= 82) return progress;
  for (let i = (j.log || []).length - 1; i >= 0; i--) {
    const m = String(j.log[i]).match(/\b(Rendered|Encoded)\s+(\d+)\/(\d+)\b/);
    if (!m || +m[3] <= 0) continue;
    const ratio = Math.max(0, Math.min(1, +m[2] / +m[3]));
    // Render frame chiem 0..5%; encode VP8 alpha moi la buoc dai, chiem 5..82%.
    // Thang cu nen ca encode vao 4..8% nen nut co the dung o 7% hon 10 phut.
    const remotion = m[1] === 'Encoded' ? 5 + ratio * 77 : ratio * 5;
    return Math.max(progress, remotion);
  }
  return progress;
}

function opts(withHook) {
  return {
    // false = nguoi dung chu dong khong dung hook; null = batch tu doc folder.
    hook_img: withHook ? (hookReady()
      ? {text: HTEXT.trim(), template: HTPL, dur: HK.dur, at: HK.at}
      : false) : null,
    // false = da tat Nguon o folder dang mo; null = batch tu doc _plan.json.
    nguon: withHook ? (NGTEXT.trim()
      ? {text: NGTEXT.trim(), bo: NGBO} : false) : null,
    music_auto: MUAUTO,
    // Layer dang tat mat phai bien mat khoi ban render, khong chi khoi preview.
    // Render hang loat (withHook = false) thi server tu doc lai tu _plan.json
    // cua chinh folder do.
    layers: withHook ? LAYS : null,
    out_name: ($('outname').value || '').trim(),
    voice_clip: withHook ? VO : null,
    music_clip: withHook ? MU : null,
    // Hai layer phu chi gui khi dang dung folder nay tren UI. Render hang loat
    // (withHook = false) thi moi folder tu lay lai layer cua chinh no trong
    // _plan.json — khong the ap the chu cua folder nay sang folder khac.
    broll: withHook ? BR : null,
    text: withHook ? TX : null,
    ...(withHook && REM ? {remotion: REM} : {}),
    plan: withHook && Array.isArray(PLAN) ? PLAN : null,
    total: withHook ? planTotal() : null,
    has_content: withHook ? hasAnyLayer() : null,
    hook: parseFloat($('hook').value),
    music_db: MUSICDB,
    voice_db: VOICEDB,
    // Cac tham so duoi day tung co o nhap rieng, nay chot cung:
    // cut = khung hinh xuat ra dung y het timeline (fade se keo dai canh them
    // 'td' giay roi chong len nhau, lam lech moi moc thoi gian da canh tren
    // timeline). Chuyen dong lay theo tung canh nen khong con can seed.
    transition: 'cut',
    td: 0,
    seed: '',
    nat_db: -25,
    no_motion: false,
  };
}

async function render(folders, withHook) {
  if (!folders.length || (withHook && !hasAnyLayer())) return;
  // Server cung chan lan nua (xem /api/render), nhung bao ngay tai day thi
  // nguoi dung khong phai doi mot vong job chi de nhan mot cau loi.
  const need = withHook && Array.isArray(PLAN) ? PLAN.filter(x => x.need).length : 0;
  if (need) {
    toast(`Còn ${need} ô cảnh chưa có source — bấm vào ô đỏ để thêm ảnh, hoặc xoá ô đó.`);
    return;
  }
  beginJobUi('render', folders[0] || cur);
  try {
    const j = await api('/api/render', {method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({folders, opts: opts(withHook)})});
    jobId = j.id; clearInterval(timer); timer = setInterval(poll, 700); poll();
  } catch (e) {
    finishJobUi('error', e.message);
    toast('Không tạo được clip: ' + e.message);
  }
}

// Khong dong bo nen va khong tao draft khi autosave. Chi nut nay gui snapshot
// dang nhin sang server; server tu dung lai draft cu neu hash y het, con
// timeline da doi thi tao BAN MOI de khong ghi de effect/keyframe nguoi dung
// da them trong CapCut.
async function editInCapCut() {
  if (!cur || !hasAnyLayer()) return;
  const btn = $('capcut');
  btn.disabled = true;
  btn.classList.add('working');
  const old = btn.textContent;
  btn.textContent = 'đang chuẩn bị…';
  setDockStatus('đang tạo bản CapCut', 'running');
  try {
    const r = await api('/api/capcut-open', {method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(planDoc())});
    // Request nay da ghi cung snapshot xuong _plan.json, khong can ban them
    // mot autosave giong het ngay sau do.
    savePend = false; clearTimeout(saveTimer);
    setDockStatus(r.created ? 'đã tạo bản CapCut' : 'đã mở bản CapCut', 'done',
                  r.name || '');
    toast(r.message || 'Đã mở CapCut.');
    // CapCut chi doc root_meta_info luc khoi dong. `open -a` tren mot app dang
    // chay chi focus cua so cu, nen draft moi khong the xuat hien. Hoi ro truoc
    // khi gui Apple Event quit; CapCut van tu hoi luu neu co sua doi dang do.
    if (r.restart_required && confirm(
        'CapCut đã chạy trước khi project mới được tạo nên chưa nạp danh sách mới.\n\n'
        + 'Khởi động lại CapCut ngay? CapCut sẽ hỏi lưu nếu đang có thay đổi.')) {
      btn.textContent = 'đang khởi động lại…';
      const rr = await api('/api/capcut-restart', {method: 'POST',
        headers: {'Content-Type': 'application/json'}, body: '{}'});
      setDockStatus('đã khởi động lại CapCut', 'done', r.name || '');
      toast(rr.message || 'Đã khởi động lại CapCut.');
    }
  } catch (e) {
    setDockStatus('lỗi CapCut', 'error', e.message);
    alert('Không mở được project trong CapCut:\n' + e.message);
  } finally {
    btn.classList.remove('working');
    btn.textContent = old;
    updateBar();
  }
}

async function poll() {
  if (!jobId) return;
  let j;
  try {
    j = await api('/api/job?id=' + jobId);
  } catch (e) {
    // Server khoi dong lai se mat JOBS trong RAM. Trang cu truoc day van de
    // nguyen nhan "running" va thanh tien do mai mai du ffmpeg da bien mat.
    clearInterval(timer); timer = null; jobId = null;
    const msg = 'Tiến trình không còn tồn tại (server có thể vừa khởi động lại).';
    finishJobUi('error', msg);
    toast(msg);
    return;
  }
  JOB_KIND = jobKind(j) || JOB_KIND;
  JOB_FOLDER = j.folder || JOB_FOLDER;
  JOB_PROGRESS = jobProgress(j);
  const curStep = (j.log || []).slice(-1)[0] || '';
  // Job tu dong tu bao buoc cua no (`stage`). Ba nhan chung chung phia sau chi
  // con la duong lui cho job khong bao gi — truoc day chung la tat ca, nen mo
  // timeline luc job dang render van doc ra "đang tạo voice".
  const statusText = j.status === 'queued' ? 'đang chờ'
    : j.stage ? j.stage
    : JOB_KIND === 'competitor' ? 'đang gỡ video đối thủ'
    : (isTtsJob(JOB_KIND) ? 'đang tạo voice' : 'đang tạo clip');
  setDockStatus(statusText, 'running', curStep);
  updateBar();
  // Job giai ma doi thu: khi server da import xong video (media_done), nap plan
  // de thay video len CANH CHINH ngay — khong doi den khi job xong.
  if (JOB_KIND === 'competitor' && j.media_done && !COMP_ENTERED && cur === JOB_FOLDER
      && curInfo) {
    COMP_ENTERED = true;
    await loadPlan(true);
    drawAll();
  }
  if (j.status !== 'running' && j.status !== 'queued') {
    const kind = JOB_KIND, folder = JOB_FOLDER;
    const tail = (j.log || []).slice(-1)[0] || '';
    const stale = kind === 'render' && j.status === 'done'
      && RENDER_REV != null && RENDER_REV !== PLAN_REV;
    if (kind === 'render' && j.status === 'done' && !stale
        && (j.outputs || []).length)
      setRenderOutput(j.outputs[j.outputs.length - 1], jobId);
    clearInterval(timer); timer = null; jobId = null;
    finishJobUi(j.status, tail);
    if (kind === 'competitor' && cur === folder) {
      // Giai ma doi thu: job da cat doan thua + tao voice xong — tai lai toan
      // bo timeline (canh chinh, voice, hook) de hien dung ket qua.
      await refreshProject();
      peekHints();
    }
    if (stale) {
      setRenderOutput(null);
      setDockStatus('cần tạo lại', 'stale',
        'Timeline đã đổi trong lúc tạo clip; file vừa xong là snapshot cũ');
      toast('Timeline đã đổi trong lúc tạo — bấm Tạo clip lại để lấy bản mới.');
    }
    if (kind === 'render') RENDER_REV = null;
    if (j.status === 'error')
      toast(tail || (isTtsJob(kind) ? 'Tạo voice thất bại.' : 'Tạo clip thất bại.'));
    if (isTtsJob(kind) && j.status === 'done' && cur && cur === folder) {
      // Job Nhap bai xep voice CUOI danh sach, sau anh va video; job tts thi
      // chi co dung mot output. Lay theo `kind` chu dung lay phan tu dau.
      const outs = j.outputs || [];
      const made = outs.find(o => o.kind === 'voice') || outs[0];
      await refreshAudioInfo();
      addAudioClip('voice', made);
      savePlanSoon();
      peekHints();   // giong moi -> moc danh dau moi tinh lai duoc
    }
  }
}

// Noi lai voi job dang chay cua folder vua chon. Truoc day tai lai trang la
// jobId ve null, job tren server thanh mo coi: van chay, van an CPU, nhung nut
// Dung khong con id de goi /api/cancel nen bam vo tac dung. Gio hoi server xem
// folder nay con viec gi dang chay khong, co thi bat lai thanh tien do va nut
// Dung — nguoi dung tu quyet huy hay de chay tiep.
async function reattachJob() {
  if (jobId || !cur) return;              // dang theo doi roi thi thoi
  let j;
  try { j = await api('/api/jobs?folder=' + encodeURIComponent(cur)); }
  catch (e) { return; }                   // hoi khong duoc thi bo qua, dung chan UI
  if (!j || !j.id) return;
  jobId = j.id; JOB_KIND = jobKind(j); JOB_FOLDER = cur;
  if (JOB_KIND === 'render') RENDER_REV = PLAN_REV;
  JOB_PROGRESS = j.progress || 0;
  // `stage` la buoc that do job bao ra; chi khi job khong bao gi moi roi ve
  // hai nhan chung chung.
  setDockStatus(j.stage || (isTtsJob(JOB_KIND) ? 'đang tạo voice' : 'đang tạo clip'),
                'running');
  updateBar();
  clearInterval(timer); timer = setInterval(poll, 700); poll();
}

$('go').onclick = () => render([cur], true);
$('capcut').onclick = editInCapCut;
$('reveal').onclick = revealRender;
$('deckrefresh').onclick = () => cur ? refreshProject() : loadHomeProjects();
$('workhome').onclick = showHome;
$('srcpop').onclick = openSourceBox;
$('workrefresh').onclick = refreshProject;
$('pvfs').onclick = pvFullscreen;
$('stop').onclick = () => jobId && api('/api/cancel?id=' + jobId, {method: 'POST'});
$('tlplay').onclick = pvPlay;
$('tlhint').onclick = () => runHints(false);
$('tlart').onclick = () => openArticle();
$('newproj').onclick = () => newProject('');
$('homeNew').onclick = () => newProject('');
$('homebtn').onclick = showHome;
$('navgo').onclick = navFetch;
autoInit();
$('navurl').onkeydown = e => { if (e.key === 'Enter') navFetch(); };
// "Tinh lai timing" = chia deu lai do dai cua DUNG NHUNG CANH DANG CO tren
// timeline. Truoc day no goi loadPlan(true), tuc dung lai plan tu dau bang
// auto_plan() — ma auto_plan gom MOI file anh/video trong folder: mot canh da
// xoa, mot anh chi de lam b-roll, mot file vua tai ve de danh, tat ca deu bi
// loi nguoc vao track Canh chinh. Nut nay chi nen dung toi mot con so (do dai),
// khong duoc dung toi danh sach canh.
//
// Tong dich: do dai giong doc neu co (do la thu timeline phai bam theo), khong
// thi giu nguyen tong hien tai. Canh VIDEO khong keo qua duoc do dai file
// (maxDur) nen phan thua cua no duoc chia lai cho cac canh con co cho.
// Lap day nhung o "can them source" bang CHINH nhung file dang co — chap nhan
// lap lai anh. Den luc bam nut nay thi nguoi dung da tim khong ra du source
// nua, ma mot o do thi khong render duoc; lap lai mot tam anh con hon.
//
// Khac han auto_plan() cu o mot diem: KHONG dan deu lai do dai. Cho cat da
// duoc chia theo mep the chu roi, dan deu la pha dung cai vua dung xong.
// Dan deu MOI file nguon cua project ra ca timeline: canh 1 lay file 1, canh 2
// lay file 2... het pool thi QUAY LAI TU DAU. Truoc day ham nay chi lap o do
// (`fillNeedFromPool`) va chon "file it dung nhat" cho tung o rieng le — nen
// mot timeline 40 canh dung mot tam anh duy nhat thi bam nut khong doi duoc gi:
// khong o nao la o do ca, va no cung khong bao gio dong toi canh da co anh.
//
// Tra ve mot bang quyet dinh, KHONG sua PLAN — nguoi goi phai biet truoc "co
// doi duoc gi khong" de con chon giua dan lai va tinh lai timing.
function planSpread() {
  const pool = (curInfo.sources || []).map(base);
  if (!pool.length) return null;
  const use = {};
  pool.forEach(n => { use[n] = 0; });
  const out = [];
  let prev = '', changed = 0, need = 0;
  PLAN.forEach(s => {
    const d = +s.dur || 0;
    // Video ngan hon canh thi BO QUA: dur vuot do dai file lam engine
    // -stream_loop, tuc canh tu phat lai tu dau giua chung.
    const fit = pool.filter(n => !VIDS[n] || VIDS[n] >= d - 0.05);
    // Hai canh lien nhau khong duoc cung mot file — do la chinh cai nguoi dung
    // nhin thay va goi ten. Chi buong luat nay khi khong con lua chon nao.
    const ok = fit.filter(n => n !== prev);
    const list = ok.length ? ok : fit;
    if (!list.length) {
      out.push(s.src || '');
      if (!s.src) need++;
      prev = s.src || '';
      return;
    }
    list.sort((a, b) => use[a] - use[b] || pool.indexOf(a) - pool.indexOf(b));
    // GIU nguyen file dang co khi no van dang o muc dung it nhat: khong thi mot
    // timeline nguoi dung tu xep (moi canh mot anh khac nhau, chi khac thu tu
    // vong quay) se bi xao lai het chi de ra dung mot ket qua "deu" khac.
    const pick = (list.includes(s.src) && use[s.src] === use[list[0]])
      ? s.src : list[0];
    use[pick]++;
    out.push(pick);
    if (pick !== s.src) changed++;
    prev = pick;
  });
  return {src: out, changed, need, files: pool.filter(n => use[n] > 0).length};
}

function spreadSources(plan) {
  const moved = [];
  PLAN.forEach((s, i) => {
    const pick = plan.src[i];
    if (!pick) {                 // khong file nao vua o nay -> de o do
      if (!s.src) { s.need = true; s.motion = 'still'; }
      return;
    }
    if (pick === s.src) { delete s.need; return; }
    s.src = pick;
    s.in = 0;                    // file khac -> diem cat cu khong con nghia gi
    delete s.need;
    moved.push(i);
  });
  spreadVideoIn();
  // Chi dat lai chuyen dong cho nhung canh VUA doi file: canh khong dong toi
  // thi giu nguyen kieu nguoi dung da chon.
  artMotions(0, new Set(moved));
  return moved.length;
}

// Mot video dung cho nhieu canh -> moi canh lay MOT DOAN khac nhau, thay vi
// lap lai cung may giay dau. Cung viec voi spread_cuts() ben engine, nhung o
// day phai lam lai vi timeline nay do UI dung chu khong qua auto_plan().
function spreadVideoIn() {
  const nhom = {};
  PLAN.forEach((s, i) => {
    if (!s.need && VIDS[s.src]) (nhom[s.src] = nhom[s.src] || []).push(i);
  });
  Object.keys(nhom).forEach(src => {
    const ids = nhom[src];
    if (ids.length < 2) return;
    const vd = VIDS[src];
    let cur = 0;
    ids.forEach(i => {
      const d = PLAN[i].dur;
      if (cur + d > vd) cur = 0;             // het clip thi quay lai dau
      PLAN[i].in = Math.round(Math.max(0, Math.min(cur, vd - d)) * 1000) / 1000;
      cur += d;
    });
  });
}

// Nut nay lam HAI viec, theo dung thu dang can nhat:
//   con o do  -> lap source vao cac o do, GIU NGUYEN cho cat
//   het o do  -> chia deu lai do dai theo giong doc (nep cu)
function autoLayout() {
  if (!PLAN || !PLAN.length) { toast('Chưa có cảnh chính để dàn lại.'); return; }
  const sp = planSpread();
  if (!sp) { toast('Project chưa có file nguồn nào để dàn.'); return; }
  // Con dan lai duoc thi dan; da deu roi (khong canh nao doi file) thi moi
  // sang viec thu hai. Hoi chinh phep tinh chu khong doan bang mot dieu kien
  // rieng — hai cai do se troi khoi nhau ngay lan sua dau tien.
  if (sp.changed) {
    const k = spreadSources(sp);
    redraw();
    savePlanSoon();
    toast(`Đã dàn đều ${k} cảnh trên ${sp.files} file` + (sp.need
      ? ` · còn ${sp.need} ô (video quá ngắn cho ô đó)` : '')
      + ' — độ dài giữ nguyên.');
    return;
  }
  // Im lang sau mot cu bam doc ra thanh "nut hong", nhat la khi viec vua chay
  // (chia lai do dai) khong phai viec nguoi dung nghi minh vua bam.
  retime();
  toast(`Source đã rải đều rồi — chia lại độ dài ${PLAN.length} cảnh`
    + (VTOTAL > 0.05 ? ' theo giọng đọc.' : '.')
    + (sp.need ? ` Còn ${sp.need} ô đỏ: chỉ còn video ngắn hơn ô đó.` : ''));
}

function retime() {
  if (!PLAN || !PLAN.length) { toast('Chưa có cảnh chính để tính lại.'); return; }
  const target = VTOTAL > 0.05 ? VTOTAL : scenesTotal();
  if (!(target > 0)) return;
  let left = target, pool = PLAN.slice();
  // Lap: chia deu phan con lai cho cac canh chua bi cham tran, canh nao cham
  // tran thi chot o tran roi chia lai cho so con lai.
  for (let guard = 0; guard < 8 && pool.length; guard++) {
    const share = left / pool.length;
    const hit = pool.filter(s => maxDur(s) < share);
    if (!hit.length) { pool.forEach(s => { s.dur = capDur(s, share); }); break; }
    hit.forEach(s => { s.dur = capDur(s, maxDur(s)); left -= s.dur; });
    pool = pool.filter(s => !hit.includes(s));
    if (!pool.length) break;
  }
  redraw();
}
$('tlreset').onclick = autoLayout;
$('tlfitvoice').onclick = vselToggle;
$('vsela').onmousedown = vselDrag;
$('vselb').onmousedown = vselDrag;
$('vselgo').onclick = vselSubmit;
$('zin').onclick = () => setZoom(1.6);
$('zout').onclick = () => setZoom(1 / 1.6);
$('zfit').onclick = () => { ZFIT = true; fitZoom(); drawAll();
                            $('tracks').scrollLeft = 0; };
// ---------------------------------------------- quet chuot de chon nhieu
// Bam vao cho TRONG cua mot track roi keo = ve mot khung chon; moi clip cham
// vao khung deu duoc chon, ke ca khac track. Chua di qua 4px thi van la cu bam
// binh thuong -> tha ra la nhay thanh trang toi do (seekAt).
//
// BA cu chi khac nhau o cho trong cua track, va chung khong dam nhau:
//
//   BAM suong (chua di qua 4px)  -> thanh trang nhay toi do + bo vung chon
//   KEO                          -> quet chon nhieu clip
//   keo DAU KIM (.ph::before)    -> tua lien tuc, xem phDrag()
//
// Cho KEO o cho trong tua luon thi hong: moi lan dinh quet chon la thanh trang
// giat mot cai truoc khi kip nhac chuot len — doan nhac tay do khong the tranh.
// Nhung mot cu BAM thi khong co doan do (khong di qua 4px moi tinh la bam), nen
// no dat duoc dung viec "dat thanh trang o cho khong co clip" ma khong cuop mat
// cu keo cua quet chon. Muon tua lien tuc thi keo dau kim.
function bandDrag(e) {
  const bd = e.target;                 // .body da bam vao, de tinh giay

  const wrap = $('tracks');
  const x0 = e.clientX, y0 = e.clientY;
  let box = null;

  const move = ev => {
    if (!box) {
      if (Math.abs(ev.clientX - x0) < 4 && Math.abs(ev.clientY - y0) < 4) return;
      box = document.createElement('div');
      box.className = 'selband';
      wrap.appendChild(box);
    }
    const r = wrap.getBoundingClientRect();
    const L = Math.min(x0, ev.clientX), R = Math.max(x0, ev.clientX);
    const T = Math.min(y0, ev.clientY), B = Math.max(y0, ev.clientY);
    // Khung ve trong #tracks (co cuon ngang) nen phai cong scrollLeft vao
    box.style.left = (L - r.left + wrap.scrollLeft) + 'px';
    box.style.top = (T - r.top + wrap.scrollTop) + 'px';
    box.style.width = (R - L) + 'px';
    box.style.height = (B - T) + 'px';
    MULTI = clipsIn({L, R, T, B});
    if (MULTI.length) setPrimary(MULTI[0].k, MULTI[0].c);
    redrawTracks();
  };
  const up = () => {
    document.removeEventListener('mousemove', move);
    document.removeEventListener('mouseup', up);
    // bam suong = dat thanh trang o day + bo vung chon
    if (!box) { MULTI = []; seekAt(e, bd); redraw(); return; }
    box.remove();
    redraw();
  };
  document.addEventListener('mousemove', move);
  document.addEventListener('mouseup', up);
}

// Keo DAU KIM = tua lien tuc, tu bat ky cho nao thanh trang dang dung — khong
// phai leo len thuoc Thoi gian moi keo duoc.
//
// Uy quyen tu #tracks chu khong gan thang vao $('ph'): redrawTracks() dung lai
// ruot cua #tracks nen mot handler gan truc tiep se roi mat sau lan ve dau tien.
// Ca .ph la `pointer-events:none`, chi rieng ::before (dau kim) la `auto`, nen
// e.target chi bang 'ph' khi cham DUNG dau kim.
function phDrag(e) {
  const b = document.querySelector('.trk.rul .body');
  if (!b) return;
  e.preventDefault(); e.stopPropagation();
  const ph = $('ph');
  ph.classList.add('grab');
  const move = ev => seekAt(ev, b);
  const up = () => {
    document.removeEventListener('mousemove', move);
    document.removeEventListener('mouseup', up);
    ph.classList.remove('grab');
  };
  document.addEventListener('mousemove', move);
  document.addEventListener('mouseup', up);
}

$('tracks').addEventListener('mousedown', e => {
  if (e.button || !PLAN) return;
  if (e.target.id === 'ph') { phDrag(e); return; }    // cham dung dau kim
  if (!e.target.classList.contains('body')) return;   // trung clip/grip/nut
  // Lan THOI GIAN lo viec tua thanh trang, khong quet chon o do.
  if (e.target.closest('.trk.rul')) return;
  bandDrag(e);
});

// Giu chuot giua va keo = pan ngang toan bo timeline, giong hand tool.
// Dung Pointer Events + setPointerCapture: tren macOS/Chromium, mousedown cua
// nut giua co the bi nếp auto-scroll nuot mat cac mousemove tiep theo. Capture
// giu luong pointer cho toi luc tha tay, ke ca khi con tro vuot khoi timeline.
// Bat o pha capture de an truoc handler keo clip / grip / thuoc thoi gian.
$('tracks').addEventListener('pointerdown', e => {
  if (e.button !== 1 && !(e.buttons & 4)) return;
  e.preventDefault();
  e.stopPropagation();
  const wrap = $('tracks');
  const x0 = e.clientX, left0 = wrap.scrollLeft;
  wrap.classList.add('panhand');
  try { wrap.setPointerCapture(e.pointerId); } catch (_) {}

  const move = ev => {
    wrap.scrollLeft = left0 - (ev.clientX - x0);
  };
  const up = ev => {
    wrap.classList.remove('panhand');
    wrap.removeEventListener('pointermove', move, true);
    wrap.removeEventListener('pointerup', up, true);
    wrap.removeEventListener('pointercancel', up, true);
    try { wrap.releasePointerCapture((ev && ev.pointerId) || e.pointerId); } catch (_) {}
  };
  wrap.addEventListener('pointermove', move, true);
  wrap.addEventListener('pointerup', up, true);
  wrap.addEventListener('pointercancel', up, true);
}, true);

// Chan nếp auto-scroll / mo link cua nut chuot giua sau khi tha tay.
$('tracks').addEventListener('auxclick', e => {
  if (e.button === 1) e.preventDefault();
});

// Moi clip cham vao khung. Doc tu DOM chu khong tinh tay: chieu cao lan cua
// b-roll / the chu, cho dat cua canh... deu da nam san trong the roi.
function clipsIn(b) {
  const out = [];
  document.querySelectorAll('.trk[data-t]:not(.aud),.audlane[data-t]').forEach(trk => {
    const k = KIND_TRK[trk.dataset.t];
    const a = k && arrOf(k);
    if (!a) return;
    if (kindLock(k)) return;           // layer khoa: khong quet chon vao duoc
    trk.querySelectorAll('[data-k],[data-i]').forEach(el => {
      const d = el.dataset.k != null ? el.dataset.k : el.dataset.i;
      const c = a[+d];
      if (!c) return;
      const r = el.getBoundingClientRect();
      if (r.right >= b.L && r.left <= b.R && r.bottom >= b.T && r.top <= b.B)
        out.push({k, c});
    });
  });
  return out;
}

$('tracks').onwheel = e => {         // Alt/Cmd + cuon = zoom quanh con tro
  if (!e.altKey && !e.metaKey) return;
  e.preventDefault(); setZoom(e.deltaY < 0 ? 1.15 : 1 / 1.15);
};

$('tracks').addEventListener('scroll', syncPh, {passive: true});

// Do lai toan bo ban dung sau khi be ngang cua no doi. Hai duong dan toi day:
// cua so doi kich thuoc, va thu gon / mo lai kho source ben trai.
function relayout() {
  if (!PLAN) return;
  // syncLabW() phai chay ca khi KHONG o che do vua khung: --labw thu hep theo
  // media query, ma playhead va vach thoi gian deu do tu no.
  syncLabW(); if (ZFIT) fitZoom(); redrawTracks();
  // Cot Preview vua doi kich thuoc -> muc phong cu co the dang de lo nen den
  pvZoomClamp(); pvZoomApply();
  buildOverlayEls(); paintStage(PVT);
}

let rsTimer = null;
addEventListener('resize', () => {          // luon vua khung khi doi kich thuoc
  if (!PLAN) return;
  clearTimeout(rsTimer);
  rsTimer = setTimeout(relayout, 150);
});

api('/api/init').then(d => {
  TTS = d.tts; HOOK = d.hook; MUSIC = d.music; MUSICDIR = d.musicdir;
  AI = d.ai || {ready: false, why: 'không rõ'};
  // bo mac dinh lay tu server (`default`), khong doan bang bo dau danh sach
  NGUON = d.nguon; NGBO = d.nguon.default || (d.nguon.bo || [])[0] || NGBO;
  TEXTC = d.text;
  CROPS = d.crops || [''];
  if (d.remotion && Array.isArray(d.remotion.motions) && d.remotion.motions.length) {
    REM_MOTIONS = d.remotion.motions;
    REM_MOTION_LBL = d.remotion.motion_lbl || {};
  }
  REM_ELEMENTS = (d.remotion && d.remotion.elements) || [];
  drawElementPane();
  TRC = d.trans || null;
  drawTransPane();
  YTDLP = !!d.ytdlp;
  FBC = d.facebook || {ready: false, why: 'server không trả trạng thái'};
  CUTOUT = d.cutout || {ready: false, why: 'server không trả trạng thái'};
  SEARCHC = d.search || {engine: 'ddg', label: 'DuckDuckGo', images: true};
  EXTC = d.ext || {ready: false, why: 'chưa thấy extension'};
  EXTS = d.exts || {img: [], vid: [], aud: []};
  START_PATH = d.start;
  PUBLIC_WEB = !!d.public;
  DESKTOP_PATH = d.desktop || '';
  document.body.classList.toggle('public-web', PUBLIC_WEB);
  $('capcut').style.display = PUBLIC_WEB ? 'none' : '';
  updateProjectCreateUI();
  if (PUBLIC_WEB) loadPublicRoute();
  else {
    BROWSE_PATH = DESKTOP_PATH;
    showHome();
  }
});

async function loadPublicRoute() {
  const name = decodeURIComponent(location.pathname.replace(/^\/+|\/+$/g, ''));
  BROWSE_PATH = DESKTOP_PATH;
  if (!name) {
    clearWorkspace('Bấm + Tạo project hoặc dán link bài viết để bắt đầu.');
    return;
  }
  try {
    const d = await api('/api/project-open?name=' + encodeURIComponent(name));
    await select(d.path);
  } catch (e) {
    clearWorkspace('Không tìm thấy project “' + name + '” trên Desktop.');
  }
}

addEventListener('popstate', () => { if (PUBLIC_WEB) loadPublicRoute(); });

// ================================================ keo tha file tu Finder
// Trinh duyet khong cho biet duong dan that cua file duoc keo, nen khong dung
// lai duoc /api/add (nhan duong dan): phai day thang byte len /api/upload.
let EXTS = {img: [], vid: [], aud: []};

function extKind(name) {
  const e = '.' + String(name).split('.').pop().toLowerCase();
  for (const k of ['img', 'vid', 'aud'])
    if ((EXTS[k] || []).includes(e)) return k;
  return null;
}

// File nay roi vao layer nao. Anh la thu duy nhat co hai cua: tha dung tren
// track B-roll thi vao B-roll, con lai deu la mot canh cua track Nguon.
function dropTarget(kind, trk, name, hit) {
  if (kind === 'aud') {
    const voiceLane = hit && hit.closest && hit.closest('.audlane.voice');
    return voiceLane || /^voice(?:[_\-.]|$)/i.test(name || '') ? 'voice' : 'music';
  }
  // Video cung tha len B-roll duoc — engine mo input bang -stream_loop thay vi
  // -loop, con lai la cung mot duong overlay voi anh.
  if (kind === 'vid' || kind === 'img')
    return (trk && trk.classList.contains('br')) ? 'broll' : 'src';
  return null;
}

const trkAt = (x, y) => {
  const el = document.elementFromPoint(x, y);
  return el ? el.closest('.trk') : null;
};

// Sang len chinh track sap nhan file, de biet truoc no roi vao dau
function dropHint(trk) {
  document.querySelectorAll('.trk.dropok').forEach(t => t.classList.remove('dropok'));
  if (trk) trk.classList.add('dropok');
}

function dropTrkFor(to) {
  return document.querySelector((to === 'voice' || to === 'music') ? '.trk.aud'
                              : to === 'broll' ? '.trk.br' : '.trk.src');
}

// Tha truot ra ngoai vung ban dung thi trinh duyet mo file do thay ca trang —
// chan o muc document, roi #p-deck moi lo phan viec that.
addEventListener('dragover', e => e.preventDefault());
addEventListener('drop', e => e.preventDefault());

// ----------------------------------------------------- khoa zoom o dien thoai
// Ban dung khoa dung mot man hinh 100dvh: phong to ca trang la thanh trang,
// cot nhan va khung chon tren preview deu lech khoi cho bam that, ma khong co
// nut nao ve lai 100%.
//
// Ba lop, vi khong lop nao mot minh du:
//   1. meta viewport `user-scalable=no`  — Safari iOS bo qua tu ban 10
//   2. CSS `touch-action:pan-x pan-y`    — Chrome va Safari doi moi nghe theo
//   3. su kien `gesture*` cua Safari     — chot chan cho ban iOS cu
//
// `touchmove` hai ngon phai `{passive:false}`, khong thi preventDefault() bi bo
// qua. Chi chan tu HAI ngon tro len — mot ngon la cuon timeline va bang Thuoc
// tinh, chan luon la khong vuot duoc gi nua.
// Ca ba lop deu hoi isPhone() truoc: khoa zoom la viec cua ban mobile, laptop
// man hinh cam ung khong duoc mat cu chum hai ngon cua trinh duyet.
['gesturestart', 'gesturechange', 'gestureend'].forEach(
  ev => addEventListener(ev, e => { if (isPhone()) e.preventDefault(); },
                         {passive: false}));
addEventListener('touchmove', e => {
  if (isPhone() && e.touches && e.touches.length > 1) e.preventDefault();
}, {passive: false});

// ------------------------------------------- cham -> chuot cho cac cho KEO
// Ca ban dung keo bang `onmousedown` + `mousemove`/`mouseup` tren document.
// Cham mot ngon KHONG sinh ra mousemove — trinh duyet chi sinh mot cu `click`
// luc nhac tay. Vi vay tren dien thoai: thanh trang khong tua duoc, clip khong
// keo duoc, va bon tay nam scale tren khung xem thu khong lam gi ca.
//
// Cau noi nay dich touchstart/touchmove/touchend thanh mousedown/mousemove/
// mouseup voi dung toa do. Khong dung Pointer Events de khoi phai viet lai
// hang chuc handler dang co — va vi the ban may khong doi mot dong nao.
//
// Bon dieu rang buoc:
//   - CHI o dien thoai (isPhone) va CHI mot ngon: hai ngon danh cho zoom
//     timeline (xem pinch o duoi).
//   - CHI tren nhung phan tu that su keo duoc. Cham vao cho trong cua track
//     van de trinh duyet cuon timeline nhu binh thuong.
//   - `mousedown` ban vao DUNG phan tu do (khong phai document): clipDrag()
//     doc `e.currentTarget` de biet minh dang o lane nao.
//   - Chua nhung thu chi co `onclick` (dau ✕, nut, o nhap): preventDefault()
//     o touchstart nuot mat cu click trinh duyet sinh ra sau do.
//
// HAI NHOM, hai nep khac han nhau — day la cho quyet dinh ca cam giac dung:
//
//   DRAG_NOW  keo NGAY khi cham: thuoc Thoi gian, tay nam cat, lop phu tren
//             khung xem thu. Deu la nhung diem nho, cham vao la co y keo, va
//             khong cai nao nam trong vung can cuon.
//   DRAG_HOLD phai GIU 220ms moi keo: than clip. Neu keo ngay thi moi lan
//             vuot de cuon timeline (thao tac hay dung nhat tren dien thoai)
//             deu xe mat mot clip di cho khac. Giu roi keo la nep chung cua
//             mo hinh nay tren dien thoai. Nhac tay truoc 220ms = mot cu CHAM
//             = chi CHON clip.
const DRAG_NOW = ['.trk.rul .body', '.grip', '#pvov img', '.ovbox b',
                  '#ph', '#pvzoom.scene-edit'].join(',');
const DRAG_HOLD = ['.blk', '.hkblk', '.ngblk', '.bgblk', '.brblk', '.txblk',
                   '.voblk', '.musblk'].join(',');
const CLICK_SEL = 'button,a,input,select,textarea,label,.blkdel,.addbtn';
const HOLD_MS = 220;     // giu bao lau thi thanh "keo"
const HOLD_SLOP = 9;     // nhuc ngon qua bay nhieu px truoc do = dinh cuon

const touchMid = ts => ({
  x: (ts[0].clientX + ts[1].clientX) / 2,
  y: (ts[0].clientY + ts[1].clientY) / 2});
const touchGap = ts => Math.hypot(ts[0].clientX - ts[1].clientX,
                                  ts[0].clientY - ts[1].clientY);

function initTouchDrag() {
  let on = null;          // phan tu dang keo
  let pend = null;        // dang cho du 220ms de thanh keo
  let holdT = null;
  let pinch = null;       // {gap, x} cua cu chum hai ngon
  let pinchRAF = false;
  let hushed = false;     // vua chum xong -> bo qua ngon con lai cho toi khi nha het

  const mk = (type, t) => new MouseEvent(type, {
    bubbles: true, cancelable: true, view: window,
    clientX: t.clientX, clientY: t.clientY,
    button: 0, buttons: type === 'mouseup' ? 0 : 1});

  const dropPend = () => { clearTimeout(holdT); holdT = null; pend = null; };
  const stopDrag = t => {
    if (!on) return;
    on.classList.remove('holding');
    on = null;
    document.dispatchEvent(mk('mouseup', t || {clientX: 0, clientY: 0}));
  };
  const startDrag = (el, t) => { on = el; el.dispatchEvent(mk('mousedown', t)); };

  addEventListener('touchstart', e => {
    if (!isPhone()) return;
    const tg = e.target;
    // --- hai ngon trong timeline = zoom. Phai huy moi thu dang keo do ngon
    // thu nhat mo ra, khong thi vua zoom vua keo mot clip di.
    if (e.touches.length === 2 && tg && tg.closest && tg.closest('#tracks')) {
      dropPend(); stopDrag();
      pinch = {gap: touchGap(e.touches), x: touchMid(e.touches).x};
      hushed = true;
      e.preventDefault();
      return;
    }
    if (e.touches.length !== 1 || hushed) return;
    if (!tg || !tg.closest || tg.closest(CLICK_SEL)) return;
    const t = e.touches[0];
    const now = tg.closest(DRAG_NOW);
    if (now) { startDrag(now, t); e.preventDefault(); return; }
    const hold = tg.closest(DRAG_HOLD);
    if (!hold) return;
    // KHONG preventDefault o day: neu nguoi dung dinh cuon thi phai de trinh
    // duyet cuon ngay tu frame dau, cho toi 220ms roi moi tra lai la giat.
    pend = {el: hold, x: t.clientX, y: t.clientY};
    holdT = setTimeout(() => {
      holdT = null;
      const p = pend; pend = null;
      if (!p) return;
      p.el.classList.add('holding');
      if (navigator.vibrate) navigator.vibrate(12);
      startDrag(p.el, {clientX: p.x, clientY: p.y});
    }, HOLD_MS);
  }, {passive: false});

  addEventListener('touchmove', e => {
    if (!isPhone()) return;
    if (pinch && e.touches.length === 2) {
      const gap = touchGap(e.touches), mid = touchMid(e.touches).x;
      e.preventDefault();
      // Mot cu chum ban ra hang chuc frame; gop lai theo nhip ve cua man hinh.
      if (pinchRAF) { pinch.x = mid; return; }
      pinchRAF = true;
      requestAnimationFrame(() => {
        pinchRAF = false;
        if (!pinch) return;
        const f = gap / pinch.gap;
        if (gap > 12 && Math.abs(f - 1) > 0.01 && zoomAt(f, pinch.x)) pinch.gap = gap;
      });
      pinch.x = mid;
      return;
    }
    if (on) {
      document.dispatchEvent(mk('mousemove', e.touches[0] || {clientX: 0, clientY: 0}));
      e.preventDefault();
      return;
    }
    // Nhuc ngon truoc khi du 220ms = nguoi dung dang CUON, khong phai keo.
    if (pend) {
      const t = e.touches[0];
      if (Math.abs(t.clientX - pend.x) > HOLD_SLOP
          || Math.abs(t.clientY - pend.y) > HOLD_SLOP) dropPend();
    }
  }, {passive: false});

  const end = e => {
    if (pinch) {
      if (e.touches.length < 2) { pinch = null; if (isPhone()) drawAll(); }
      if (e.touches.length === 0) hushed = false;
      return;
    }
    if (e.touches.length === 0) hushed = false;
    const t = (e.changedTouches && e.changedTouches[0]) || {clientX: 0, clientY: 0};
    // Nhac tay truoc khi du 220ms: mot cu CHAM. Ban mousedown + mouseup lien
    // nhau — chinh la duong CHON clip cua ban may (clipDrag chi doi vi tri sau
    // 3px mousemove, ma o day khong co cai nao).
    if (pend) {
      const el = pend.el;
      dropPend();
      el.dispatchEvent(mk('mousedown', t));
      document.dispatchEvent(mk('mouseup', t));
      return;
    }
    dropPend();
    stopDrag(t);
  };
  addEventListener('touchend', end);
  addEventListener('touchcancel', end);
}
initTouchDrag();

// Nhan track cua layer da khoa khong duoc mo popup them / doi nguon nua.
// Bat o pha CAPTURE tren ca .tracks: cac nhan dung onclick= viet thang trong
// HTML, chan tu day thi khong phai deo guard vao tung ham mot (addText,
// addBroll, pickSrc, pickBg, openHook, openVoice, pickMusic...).
function initLockGuard() {
  const box = $('tracks');
  if (!box) return;
  box.addEventListener('click', e => {
    const trk = e.target.closest('.trk.laylock');
    if (!trk || !e.target.closest('.lab')) return;
    // Chinh nut mắt / khoá / thu gọn thi van phai bam duoc — khong thi khoa
    // xong khong con duong nao mo lai.
    if (e.target.closest('.labtools')) return;
    e.preventDefault(); e.stopPropagation();
    toast('Layer đang khoá — mở khoá ở biểu tượng ổ khoá');
  }, true);
}
initLockGuard();

function initDrop() {
  const deck = $('p-deck');
  if (!deck) return;
  // Nhan cua tung track khi keo file tu Finder toi. Trinh duyet giau ten file
  // trong luc keo (chi lo `type`), nen day la loi hua theo VI TRI: tha o day
  // thi file vao layer nay.
  const DROP_LBL = {
    br:  ['B-roll — ảnh/video dán đè lên cảnh', 'layers'],
    src: ['Cảnh chính — nối vào cuối timeline', 'img'],
    aud: ['Audio — tiếng vào Giọng, còn lại vào Nhạc', 'vol'],
  };
  deck.addEventListener('dragover', e => {
    e.preventDefault();
    // Keo mot chuyen canh tu thu vien: khong phai file, khong dinh gi toi
    // duong tai file ben duoi — thoat ngay o day, khong thi track nao dang o
    // duoi con tro cung sang len va nhan lai bao "tha vao layer".
    if (TRDRAG) { trDragOver(e); return; }
    // Keo mot element tu thu vien: dich la track Remotion, khong phai mot file.
    if (ELDRAG) { elDragOver(e); return; }
    // Keo mot o tu kho source: khong phai file tu Finder, va dich la MOT CLIP
    // chu khong phai ca mot layer — nen no co bo nhan / bo lam sang rieng.
    if (SRCDRAG) { srcDragOver(e); return; }
    if (!cur) return;
    e.dataTransfer.dropEffect = 'copy';
    const t = trkAt(e.clientX, e.clientY);
    const locked = !!(t && t.classList.contains('laylock'));
    const key = !locked && t
      && ['br', 'src', 'aud'].find(k => t.classList.contains(k));
    dropHint(key ? t : null);
    if (locked) { dragTag('Layer đang khoá', 'lock'); return; }
    if (key) dragTag(DROP_LBL[key][0], DROP_LBL[key][1]);
    else dragTag('Thả vào một layer trên timeline', 'plus');
    // dragover khong bao gio ban mousemove, nen the nhan phai tu di theo
    const dt = $('dragtag');
    dt.style.left = (e.clientX + 14) + 'px';
    dt.style.top = (e.clientY + 16) + 'px';
  });
  deck.addEventListener('dragleave', e => {
    if (deck.contains(e.relatedTarget)) return;
    if (TRDRAG) {
      document.querySelectorAll('#t-src .grip.txhot').forEach(x =>
        x.classList.remove('txhot'));
    }
    if (ELDRAG) document.querySelectorAll('.trk.rem.eldrop').forEach(x =>
      x.classList.remove('eldrop'));
    if (SRCDRAG) swapHot(null);
    dropHint(null); dragTag(null);
  });
  deck.addEventListener('drop', async e => {
    e.preventDefault();
    if (TRDRAG) { trDoDrop(e); return; }
    if (ELDRAG) { elDoDrop(e); return; }
    if (SRCDRAG) { await srcDoDrop(e); return; }
    dropHint(null); dragTag(null);
    if (!cur) { toast('Chọn một thư mục trước đã'); return; }
    const trk = trkAt(e.clientX, e.clientY);
    const files = [...(e.dataTransfer.files || [])];
    if (!files.length) return;
    const hit = document.elementFromPoint(e.clientX, e.clientY);
    await takeDropped(files, trk, hit);
  });
}

async function takeDropped(files, trk, hit=null) {
  const jobs = [], bo = [];
  for (const f of files) {
    const k = extKind(f.name);
    const to = dropTarget(k, trk, f.name, hit);
    if (!to) { bo.push(f.name); continue; }
    jobs.push({f, to});
  }
  if (bo.length) toast('Bỏ qua (không nhận dạng được): ' + bo.join(', '));
  if (!jobs.length) return;

  const got = {src: [], broll: [], voice: [], music: []};
  for (let i = 0; i < jobs.length; i++) {
    const {f, to} = jobs[i];
    toast(`Đang nạp ${i + 1}/${jobs.length}: ${f.name}`);
    dropHint(dropTrkFor(to));
    try {
      const r = await api('/api/upload?folder=' + encodeURIComponent(cur)
                          + '&name=' + encodeURIComponent(f.name)
                          + '&to=' + to, {method: 'POST', body: f});
      if (r.to === 'voice' || r.to === 'music') got[r.to].push(r);
      else {
        if (r.to === 'broll' && r.dur) BVIDS[r.name] = r.dur;
        got[r.to].push(r.name);
      }
    } catch (err) { toast(f.name + ': ' + err.message); }
  }
  dropHint(null);

  // Nhac doi file trong folder -> phai nap lai ca folder. Hai layer kia chi
  // noi them clip, giu nguyen cho dat cua moi thu khac.
  if (got.voice.length || got.music.length) {
    await refreshAudioInfo();
    got.voice.forEach(x => addAudioClip('voice', x));
    got.music.forEach(x => addAudioClip('music', x));
    savePlanSoon();
  }
  if (got.broll.length) {
    got.broll.forEach(src => BR.push(mkBroll(src, brollDur(src))));
    ovSort('broll');
    SELKIND = 'broll'; SELI = BR.length - 1;
    redraw();
  }
  if (got.src.length) await appendSrc(got.src);
  const n = got.src.length + got.broll.length + got.voice.length + got.music.length;
  if (n) toast(`Đã thêm ${n} file`);
}

initDrop();
initSourceBox();
$('tabProp').onclick = () => deckTab('prop');
$('tabTrans').onclick = () => { deckTab('trans'); drawTransPane(); };
$('tabEl').onclick = () => deckTab('el');
// Tab Chuyen canh dang an: giau ca nut lan pane. Hang tab chi tro thanh mot
// dong tieu de khi CON DUNG MOT nut — gio van con Element nen giu nguyen tab.
if (!TRTAB) {
  $('tabTrans').style.display = 'none';
  $('paneTrans').style.display = 'none';
  deckTab('prop');
}

// ======================================== dan anh tu clipboard vao timeline
// Chep mot tam anh tren web roi Ctrl/⌘+V thang vao ban dung. Hai kieu chep cua
// trinh duyet ra hai thu KHAC HAN nhau, phai lo ca hai:
//
//   "Copy Image"          -> mot file anh that trong clipboard  -> day byte len
//                            /api/upload, dung duong cua keo tha tu Finder
//   "Copy Image Address"  -> chi mot dong URL                   -> /api/paste-url,
//                            server tai ho (bao chan hotlink theo Referer, ma
//                            fetch tu trang nay sang mien khac con bi CORS chan)
//
// Roi vao layer nao: dang chon clip B-roll, hoac con tro dang o tren track
// B-roll thi vao B-roll; con lai deu la mot canh moi noi vao cuoi Canh chinh —
// dung luat cua dropTarget() cho file keo tu Finder.
let MOUSETRK = null;                  // track duoi con tro, cap nhat khi ro chuot
let MOUSESRC = false;                 // con tro dang nam trong kho source?
addEventListener('mousemove', e => {
  const el = document.elementFromPoint(e.clientX, e.clientY);
  MOUSETRK = el ? el.closest('.trk') : null;
  MOUSESRC = !!(el && el.closest('#sourcecol'));
}, {passive: true});

function pasteTrk() {
  // Dan khi con tro dang o trong kho source thi luon la mot canh moi — kho do
  // chi chua source, du dang chon mot clip b-roll o timeline.
  if (MOUSESRC) return null;
  if (MOUSETRK && MOUSETRK.classList.contains('br')) return MOUSETRK;
  if (SELKIND === 'broll') return document.querySelector('.trk.br');
  return null;                        // null -> dropTarget() cho ra 'src'
}

const IMG_URL_RE = /^https?:\/\/\S+$/i;

// Chep anh tren MOT SO trang / mot so trinh duyet KHONG cho ra file nao ca:
// clipboard chi co `text/html` kieu `<img src="...">`, con `text/plain` thi
// rong. Bo doc cu chi nhin `dt.files` roi den `text/plain` nen ca hai nhanh
// deu truot va handler thoat ra im lang — nguoi dung bam Ctrl+V ma khong co
// gi xay ra, cung khong co loi nao. Do la duong hay gap nhat cua "chep anh
// truc tiep tu website khac".
function imgFromHtml(html) {
  if (!html) return '';
  // DOMParser dung tai lieu tro (inert): dat src o day KHONG lam trinh duyet
  // tai anh, chi de doc lai thuoc tinh.
  let doc;
  try { doc = new DOMParser().parseFromString(html, 'text/html'); }
  catch (e) { return ''; }
  for (const el of doc.querySelectorAll('img,source')) {
    const src = (el.getAttribute('src') || '').trim();
    if (src) return src;
    // srcset: ban cuoi cung thuong la ban to nhat
    const ss = (el.getAttribute('srcset') || '').split(',')
      .map(s => s.trim().split(/\s+/)[0]).filter(Boolean);
    if (ss.length) return ss[ss.length - 1];
  }
  return '';
}

// Loai file ma engine nhan thang (ENGINE.IMG_EXT / VID_EXT). Safari dua anh
// clipboard ra dang `image/tiff`, ma `.tiff` khong nam trong IMG_EXT nen day
// thang len server la nhan "khong phai anh hay video" — ve lai bang canvas
// thanh PNG truoc.
const PASTE_OK = /^(image\/(png|jpe?g|webp|bmp)|video\/)/i;
const PASTE_EXT = {'image/png': 'png', 'image/jpeg': 'jpg', 'image/jpg': 'jpg',
                   'image/webp': 'webp', 'image/bmp': 'bmp', 'video/mp4': 'mp4',
                   'video/quicktime': 'mov', 'video/webm': 'webm'};

function pasteExt(f) {
  const m = PASTE_EXT[(f.type || '').toLowerCase()];
  if (m) return m;
  const e = (f.name.split('.').pop() || '').toLowerCase();
  return /^[a-z0-9]{2,4}$/.test(e) ? e : 'png';
}

async function toPngFile(f) {
  const url = URL.createObjectURL(f);
  try {
    const img = await new Promise((ok, no) => {
      const im = new Image();
      im.onload = () => ok(im);
      im.onerror = () => no(new Error('trình duyệt không đọc được ảnh này'));
      im.src = url;
    });
    const cv = document.createElement('canvas');
    cv.width = img.naturalWidth; cv.height = img.naturalHeight;
    if (!cv.width || !cv.height) throw new Error('ảnh rỗng');
    cv.getContext('2d').drawImage(img, 0, 0);
    const blob = await new Promise(ok => cv.toBlob(ok, 'image/png'));
    if (!blob) throw new Error('không đổi được sang PNG');
    return new File([blob], 'x.png', {type: 'image/png'});
  } finally { URL.revokeObjectURL(url); }
}

// `dt.files` rong ma `dt.items` van co file la chuyen that o Safari/Firefox.
function clipFiles(dt) {
  let fs = [...(dt.files || [])];
  if (!fs.length && dt.items)
    fs = [...dt.items].filter(it => it.kind === 'file')
                      .map(it => it.getAsFile()).filter(Boolean);
  return fs.filter(f => f && /^(image|video)\//i.test(f.type));
}

addEventListener('paste', async e => {
  // Dang go trong mot o nhap thi Ctrl+V la cua o do, khong phai cua ban dung.
  // e.target co the la chinh `document` (khong co closest) — hoi truoc khi goi.
  const t = e.target;
  if (t && t.closest
      && t.closest('input,textarea,[contenteditable=""],[contenteditable=true]'))
    return;
  if ($('modalroot').innerHTML.trim()) return;   // dang mo popup

  const dt = e.clipboardData;
  if (!dt) return;
  let files = clipFiles(dt);
  const txt = (dt.getData('text/plain') || '').trim();
  // Chi nhan text/plain khi CA doan chu la mot link — dan mot doan van co
  // kem link thi khong phai y muon tai anh. Khong co link thi moi doc
  // text/html.
  const url = files.length ? ''
    : (IMG_URL_RE.test(txt) ? txt : imgFromHtml(dt.getData('text/html')));
  if (!files.length && !url) return;      // clipboard khong co gi de dan

  // Tu day tro di clipboard CHAC CHAN co anh — moi loi deu phai noi ra, im
  // lang la nguoi dung khong biet minh lam sai cho nao.
  e.preventDefault();
  if (!cur || !PLAN) { toast('Mở một project trước rồi dán'); return; }
  const trk = pasteTrk();
  if (trk && trk.classList.contains('laylock')) {
    toast('Layer đang khoá — mở khoá rồi dán lại');
    return;
  }
  if (files.length) {
    // Anh dan tu clipboard gan nhu luon ten "image.png" — dat lai theo mốc gio
    // de folder khong co ba file cung ten roi thanh image_1, image_1_1...
    const stamp = new Date().toISOString().slice(5, 19).replace(/[-:T]/g, '');
    const named = [];
    for (let i = 0; i < files.length; i++) {
      let f = files[i];
      if (!PASTE_OK.test(f.type)) {
        try { f = await toPngFile(f); }
        catch (err) { toast('Không dán được ảnh này: ' + err.message); continue; }
      }
      named.push(new File([f],
        `paste-${stamp}${files.length > 1 ? '-' + (i + 1) : ''}.` + pasteExt(f),
        {type: f.type}));
    }
    if (named.length) await takeDropped(named, trk);
    return;
  }

  const to = trk ? 'broll' : 'src';
  // data: URI (vai trang nhung anh thang vao HTML) thi khong co gi de server
  // tai — doi ra file roi di duong upload nhu tren.
  if (/^data:image\//i.test(url)) {
    try {
      const blob = await (await fetch(url)).blob();
      let f = new File([blob], 'x', {type: blob.type || 'image/png'});
      if (!PASTE_OK.test(f.type)) f = await toPngFile(f);
      const stamp = new Date().toISOString().slice(5, 19).replace(/[-:T]/g, '');
      await takeDropped([new File([f], `paste-${stamp}.` + pasteExt(f),
                                  {type: f.type})], trk);
    } catch (err) { toast('Không dán được: ' + err.message); }
    return;
  }
  if (!IMG_URL_RE.test(url)) { toast('Không đọc được link ảnh từ clipboard'); return; }
  toast('Đang tải ảnh từ link…');
  // Referer cua chinh mien anh: nhieu bao chan hotlink theo Referer, gui rong
  // thi 403. Cung mien thi bo loc nao cung cho qua.
  let ref = '';
  try { ref = new URL(url).origin + '/'; } catch (err) { ref = ''; }
  try {
    const r = await api('/api/paste-url', {method: 'POST',
      body: JSON.stringify({folder: cur, url, to, referer: ref})});
    if (r.to === 'broll') {
      if (r.dur) BVIDS[r.name] = r.dur;
      BR.push(mkBroll(r.name, brollDur(r.name)));
      ovSort('broll');
      SELKIND = 'broll'; SELI = Math.max(0, BR.findIndex(x => x.src === r.name));
      redraw();
    } else {
      await appendSrc([r.name]);
    }
    toast('Đã dán: ' + base(r.name));
  } catch (err) { toast('Không dán được: ' + err.message); }
});

// ============================================================ icon tinh trong
// Cac nut co san trong HTML duoc do ruot o day thay vi viet SVG thang vao
// markup: mot cho khai bao duy nhat (ICO), va markup giu duoc do doc.
//
// Nut CHI CO ICON deu da co title= + aria-label= trong HTML; nut giu chu thi
// icon chi di kem, khong thay chu — "Tinh lai timing" hay "Khop giong doc"
// khong co hinh nao doan ra duoc.
function initIcons() {
  document.querySelectorAll('[data-ico]').forEach(el => {
    if (el._ico) return;
    el._ico = true;
    const svg = ic(el.dataset.ico, el.tagName === 'I' ? 'sm' : '');
    if (el.children.length || el.textContent.trim())
      el.insertAdjacentHTML('afterbegin', svg);
    else el.innerHTML = svg;
  });
  const put = (id, html) => { const b = $(id); if (b) b.innerHTML = html; };
  // Ba nut dau thanh cong cu chi con icon — xem chu thich o markup. Moi cai
  // mot hinh KHAC HAN nhau: to bao, ba khoi bang nhau, va song tieng co hai
  // dau chan. Dung 'refresh' cho "tinh lai timing" thi no trung y het hai nut
  // lam moi source o goc tren.
  put('tlhint',      ic('bulb'));
  put('tlart',       ic('news'));
  put('tlreset',     ic('retime'));
  put('tlfitvoice',  ic('fitvoice'));
  put('zout',        ic('zout'));
  put('zin',         ic('zin'));
  put('zfit',        ic('zfit') + ' Vừa khung');
  put('stop',        ic('stop'));
  put('reveal',      ic('folder') + ' Folder');
  put('go',          ic('rec') + ' Tạo clip');
  put('deckrefresh', ic('refresh'));
  put('workrefresh', ic('refresh'));
  put('srcpop',      ic('folder'));
  put('pvfs',        ic('full'));
}
initIcons();

// ---------------------------------------------------- xem thu toan man hinh
// Dua CA .stagecol vao toan man hinh, khong phai rieng #stage: cot do dang giu
// nut Phat, dong ho, nhan muc phong va chinh nut thoat — dua mot minh #stage
// vao la mat sach, chi con moi khung hinh va khong con duong nao bam.
//
// Phong bang KICH THUOC THAT (chieu cao 100%, be ngang tu tinh theo
// aspect-ratio), khong bang `transform: scale`. PVW/PVH doc bang offsetWidth
// va bien do hieu ung tinh BEN TRONG chinh khung do, nen scale la bien do bi
// nhan hai lan — dung cai bay da ghi o muc "Nhung cho da sai".
const fsOn = () => !!(document.fullscreenElement || document.webkitFullscreenElement);

function pvFullscreen() {
  const el = document.querySelector('.stagecol');
  if (!el) return;
  if (fsOn()) {
    (document.exitFullscreen || document.webkitExitFullscreen).call(document);
  } else {
    const req = el.requestFullscreen || el.webkitRequestFullscreen;
    if (!req) return toast('Trình duyệt này không cho xem toàn màn hình');
    // Safari tra ve undefined chu khong phai Promise -> phai boc lai.
    Promise.resolve(req.call(el)).catch(e => toast('Không mở được toàn màn hình: ' + e.message));
  }
}

function pvFsSync() {
  const on = fsOn(), b = $('pvfs');
  if (b) {
    b.innerHTML = ic(on ? 'unfull' : 'full');
    b.title = on ? 'Thoát toàn màn hình (Esc)' : 'Xem toàn màn hình (Esc để thoát)';
    b.setAttribute('aria-label', b.title);
  }
  // Khung vua doi kich thuoc THAT -> moi so do phai lay lai, y het duong ma su
  // kien `resize` cua cua so di qua. Thieu buoc nay thi bien do hieu ung, khung
  // chon va playhead deu tinh tren be ngang cu.
  relayout();
}

['fullscreenchange', 'webkitfullscreenchange'].forEach(
  ev => document.addEventListener(ev, pvFsSync));

// ------------------------------------------------- nhan bam theo con tro
// Trong luc keo, thu duy nhat noi ro chuyen gi sap xay ra la mot nhan nho di
// theo chuot: "→ B-roll", "Đổi chỗ cảnh 3", "Lớp 2". Truoc day chi co mot
// mang mau nhat tren track dich — thay co gi do sang len, nhung khong biet
// tha ra thi duoc gi.
let TAGON = false;
function dragTag(text, icon) {
  const el = $('dragtag');
  if (!el) return;
  if (!text) { el.classList.remove('on'); TAGON = false; return; }
  el.innerHTML = (icon ? ic(icon) : '') + '<span>' + esc(text) + '</span>';
  el.classList.add('on');
  TAGON = true;
}
addEventListener('mousemove', e => {
  if (!TAGON) return;
  const el = $('dragtag');
  // Tren dien thoai nhan phai nam PHIA TREN ngon tay: dat duoi nhu chuot thi
  // chinh ban tay che mat no, ma day la cho duy nhat con hien so giay.
  // Va ghim vao trong man hinh — keo toi sat mep phai thi nhan tran ra ngoai.
  if (isPhone()) {
    const w = el.offsetWidth || 150;
    el.style.left = Math.max(6, Math.min(innerWidth - w - 6, e.clientX - w / 2)) + 'px';
    el.style.top = Math.max(6, e.clientY - 52) + 'px';
    return;
  }
  el.style.left = (e.clientX + 14) + 'px';
  el.style.top = (e.clientY + 16) + 'px';
}, {passive: true});
