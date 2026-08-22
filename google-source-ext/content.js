// Boc ket qua Google (anh + video) roi day ve web UI make_tiktok.
//
// BA CHO DA CHET va phai giu dung cach lam moi — do that tren Google thang
// 8/2026, xem CLAUDE.md muc "Extension tim Google":
//
//   1. Google DOI `tbm=isch` -> `udm=2` bang mot cu chuyen huong, va cu do
//      VUT SACH moi tham so no khong biet. `grab=1` va `gq` bien mat, nen dong
//      `if (!isGrab) return` o day tu choi CHINH minh — extension khong lam gi
//      ca, khong mot dong loi nao. Doan #hash thi song nguyen ven qua cu
//      chuyen huong do, nen cau tim di bang hash.
//   2. Markup ket qua anh khong con `a[href^="/imgres?"]` nao (do duoc: 0/99
//      the), va ket qua video khong con `g-inner-card` nao.
//   3. URL anh GOC khong nam trong DOM nua — chi co thumbnail dang data: URI.
//      No nam trong JSON inline cua trang, tra duoc theo `data-docid` cua the.
(() => {
  const q = (() => {
    const m = /(?:^|[#&])mtk=([^&]*)/.exec(location.hash || '');
    try { return m ? decodeURIComponent(m[1]) : ''; } catch (e) { return ''; }
  })();
  if (!q) return;
  const kind = new URLSearchParams(location.search).get('udm') === '7'
    ? 'videos' : 'images';

  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const hostOf = u => { try { return new URL(u).hostname.replace(/^www\./, ''); }
                        catch (e) { return ''; } };

  // ---- anh ----------------------------------------------------------------
  // Moi the ket qua mang `data-docid`; JSON inline giu, ngay sau chuoi docid
  // do, hai cap ["<url>",cao,rong]: cai truoc la thumbnail gstatic, cai sau la
  // ANH GOC. Trang chua anh va tieu de thi doc thang tu DOM (`data-lpage`,
  // alt cua the img) — chac chan hon la do tiep trong JSON.
  const unesc = s => s
    .replace(/\\u([0-9a-fA-F]{4})/g, (m, h) => String.fromCharCode(parseInt(h, 16)))
    .replace(/\\\//g, '/');

  function scriptBlob() {
    let t = '';
    for (const s of document.querySelectorAll('script')) {
      const x = s.textContent || '';
      // Chi noi nhung script CO chua bang anh — noi het thi moi lan cuon lai
      // ghep vai MB chi de do mot chuoi.
      if (x.indexOf('encrypted-tbn') >= 0) t += x;
    }
    return t;
  }

  const PAIR = /\["((?:[^"\\]|\\.)*?)",(\d+),(\d+)\]/g;

  function origOf(blob, docid) {
    const k = blob.indexOf('"' + docid + '"');
    if (k < 0) return null;
    PAIR.lastIndex = k;
    const a = PAIR.exec(blob), b = PAIR.exec(blob);
    // Hai cap phai nam ngay sau docid. Khong chan khoang cach thi mot docid
    // khong co bang anh se "muon" cap cua ket qua ke tiep.
    if (!a || !b || PAIR.lastIndex - k > 1200) return null;
    return { thumb: unesc(a[1]), url: unesc(b[1]), h: +b[2], w: +b[3] };
  }

  function collectImages() {
    const blob = scriptBlob();
    const out = [];
    for (const c of document.querySelectorAll(
        'div[data-attrid="images universal"][data-docid]')) {
      const o = origOf(blob, c.getAttribute('data-docid'));
      if (!o || !/^https?:\/\//.test(o.url)) continue;
      const a = c.querySelector('a[href^="http"]');
      const im = c.querySelector('img');
      out.push({
        kind: 'image', url: o.url, thumb: o.thumb, w: o.w, h: o.h,
        page: c.getAttribute('data-lpage') || (a ? a.href : ''),
        site: hostOf(c.getAttribute('data-lpage') || o.url),
        title: (im && im.alt) || (a ? a.innerText.trim() : '')
      });
    }
    return out;
  }

  // ---- video --------------------------------------------------------------
  // Khong con the nao co ten dat duoc. Diem neo chac chan la <h3> tieu de; tu
  // do treo len den to tien dau tien CO thumbnail that (bo qua logo YouTube o
  // fonts.gstatic.com va cac icon nho).
  function bigImg(box) {
    return [...box.querySelectorAll('img')].find(
      i => (i.naturalWidth > 60 || /^data:/.test(i.src || ''))
           && !/productlogos|gstatic\.com\/faviconV2/.test(i.src || ''));
  }

  function collectVideos() {
    const out = [], seen = new Set();
    const root = document.querySelector('#rso') || document;
    for (const h3 of root.querySelectorAll('h3')) {
      let box = h3, im = null;
      for (let i = 0; i < 8 && box.parentElement; i++) {
        box = box.parentElement;
        im = bigImg(box);
        if (im) break;
      }
      if (!im) continue;
      const a = [...box.querySelectorAll('a[href^="http"]')]
        .find(x => !/\.google\./.test(x.host));
      if (!a || seen.has(a.href)) continue;
      seen.add(a.href);
      const dur = (box.innerText.match(/\b\d{1,2}:\d{2}(?::\d{2})?\b/) || [''])[0];
      out.push({
        kind: 'video', url: a.href, page: a.href,
        thumb: im.src || '', title: (h3.textContent || '').trim(),
        site: hostOf(a.href), dur
      });
    }
    return out;
  }

  (async () => {
    const t0 = Date.now();
    const co = () => document.querySelector(
      'div[data-attrid="images universal"][data-docid], #rso h3');
    while (Date.now() - t0 < 8000 && !co()) await sleep(300);

    const seen = new Set(), all = [];
    const collect = () => {
      for (const it of (kind === 'images' ? collectImages() : collectVideos())) {
        const key = it.kind + '|' + it.url;
        if (!seen.has(key)) { seen.add(key); all.push(it); }
      }
    };
    collect();
    for (let i = 0; i < 5; i++) {
      window.scrollBy(0, window.innerHeight * 2);
      await sleep(800);
      collect();
    }
    window.scrollTo(0, 0);
    await sleep(300);
    collect();

    // CHI gui khoa cua chinh minh. Gui ca hai (mot cai rong) thi tab ve sau
    // xoa mat ket qua cua tab ve truoc — server gop theo "khoa nao co mat".
    const out = {};
    out[kind] = all;
    chrome.runtime.sendMessage({ type: 'grab', gq: q, ...out });
  })();
})();
