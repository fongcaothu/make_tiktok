import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {dirname, join} from 'node:path';
import {fileURLToPath} from 'node:url';
import test from 'node:test';
import {motionStyle} from './motion';
import type {MotionName} from './types';

// Preset chuyen dong duoc viet HAI LAN: motionStyle() o day quyet dinh video
// xuat ra, remMotionAt() trong files/static/app.js quyet dinh khung xem thu.
// Day la bai kiem duy nhat bat duoc chuyen hai ban troi khoi nhau — dung bai
// hoc cua OV_FX ben V1: "xem thu mot dang, render mot neo" khong bao gio phat
// ra loi, chi la mot ngay nao do nguoi dung noi rang no khong giong.
//
// Bao nhieu sai so la chap nhan duoc. remMotionAt doc spring tu mot BANG 193
// mau roi noi suy tuyen tinh, con motionStyle goi thang spring() cua Remotion —
// ma spring() do lai co cac doan PHANG rong ~0,08 frame (no nho ket qua theo
// mot khoa lam tron), nen tang mau len cung khong khop tuyet doi duoc. Do
// duoc: lech nhieu nhat 0,009 tren gia tri spring, tuc <= 1,3px tren cu nay
// 140px cua 'bounce-up' — o khung xem thu rong ~310px thi la 0,4px.
//
// Nguong dat theo DON VI that de doc duoc y nghia, khong phai mot con so chung.
// Do duoc tren toan bo 14 preset x 4 do dai x moi frame: px 1,266 · deg 0,209 ·
// scale 0,00106 · opacity 0. Nguong de rong hon ~1,5 lan de con cho cho lam
// tron, nhung van du chat de mot preset viet lech thi bao ngay.
const TOL_PX = 2;        // pixel trong he toa do composition (1080x1920)
const TOL_DEG = 0.35;
const TOL_UNIT = 0.002;  // he so scale, opacity

const APP_JS = join(
  dirname(fileURLToPath(import.meta.url)), '..', '..', 'files', 'static', 'app.js');

const ALL: MotionName[] = [
  'none', 'fade', 'slide-up', 'slide-down', 'slide-left', 'slide-right',
  'zoom-in', 'zoom-out', 'pop', 'bounce-up', 'rotate-in', 'flip-x', 'flip-y',
  'blur-in',
];

type Mot = {opacity: number; transform: string; filter?: string};

// app.js la script cho trinh duyet (dung document, fetch...), khong nap ca file
// vao node duoc. Boc dung ba khai bao can dung — chung chi phu thuoc Math.
const loadPreviewMotion = (): ((c: unknown, frame: number) => Mot) => {
  const src = readFileSync(APP_JS, 'utf8');
  const cut = (from: string, to: string) => {
    const a = src.indexOf(from);
    assert.ok(a >= 0, `khong thay ${from} trong app.js`);
    const b = src.indexOf(to, a);
    assert.ok(b > a, `khong thay diem ket thuc sau ${from}`);
    return src.slice(a, b);
  };
  const code = cut('const REM_SPRING = {', 'function stopRemotionPreview');
  return new Function(`${code}\nreturn remMotionAt;`)() as never;
};

const nums = (s: string) => (s.match(/-?\d+(\.\d+)?/g) ?? []).map(Number);
const shape = (s: string) => s.replace(/-?\d+(\.\d+)?/g, '#');
// Con so trong transform di kem don vi ngay sau no: '80px', '-14deg', hoac
// khong co gi (scale). Tra ve nguong hop voi tung loai.
const tolOf = (s: string, index: number) => {
  const token = (s.match(/-?\d+(\.\d+)?(px|deg)?/g) ?? [])[index] ?? '';
  if (token.endsWith('px')) return TOL_PX;
  if (token.endsWith('deg')) return TOL_DEG;
  return TOL_UNIT;
};

test('preview motion matches the render for every preset and frame', () => {
  const remMotionAt = loadPreviewMotion();
  let worst = 0;
  let worstAt = '';

  for (const motion of ALL) {
    for (const span of [8, 15, 20, 45]) {
      for (let frame = 0; frame <= span * 2; frame += 1) {
        const clip = {motion, durationInFrames: 90, motionFrames: span};
        const a = motionStyle(motion, frame, 90, span, 30);
        const b = remMotionAt(clip, frame);

        // makeTransform tra 'none' khi khong co phep nao; ben preview la ''.
        const at = a.transform === 'none' ? '' : a.transform;
        assert.equal(shape(b.transform), shape(at),
          `${motion} frame ${frame}: hinh dang transform khac nhau\n` +
          `  render : ${at}\n  preview: ${b.transform}`);

        const an = nums(at), bn = nums(b.transform);
        for (let i = 0; i < an.length; i += 1) {
          const tol = tolOf(at, i);
          const d = Math.abs(an[i] - bn[i]);
          assert.ok(d <= tol,
            `${motion} frame ${frame} span ${span}: so thu ${i} lech ${d}\n` +
            `  render : ${at}\n  preview: ${b.transform}`);
          if (d / tol > worst) {worst = d / tol; worstAt = `${motion} f${frame} span${span}`;}
        }
        const od = Math.abs(a.opacity - b.opacity);
        assert.ok(od <= TOL_UNIT, `${motion} frame ${frame}: opacity lech ${od}`);
        if (od / TOL_UNIT > worst) {worst = od / TOL_UNIT; worstAt = `${motion} f${frame} opacity`;}

        assert.equal(Boolean(a.filter), Boolean(b.filter),
          `${motion} frame ${frame}: mot ben co filter, ben kia khong`);
        if (a.filter && b.filter) {
          assert.equal(a.filter, b.filter, `${motion} frame ${frame}: filter khac`);
        }
      }
    }
  }
  // In ra de lan sau sua preset con biet minh dang cach tran bao xa.
  assert.ok(worst <= 1,
    `lech nhieu nhat ${(worst * 100).toFixed(1)}% cua nguong, tai ${worstAt}`);
});

test('the preview spring table came from the real spring, not a guess', () => {
  const remMotionAt = loadPreviewMotion();
  // Neu ai do thay bang bang mot cong thuc easing thuong, cu vot qua se mat.
  const peak = Math.max(...Array.from({length: 40}, (_, f) =>
    nums(remMotionAt({motion: 'pop', durationInFrames: 90, motionFrames: 20}, f)
      .transform)[0]));
  assert.ok(peak > 1, `preview khong con vot qua: ${peak}`);
});
