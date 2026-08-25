import assert from 'node:assert/strict';
import test from 'node:test';
import {motionStyle} from './motion';
import type {MotionName} from './types';

// Giu dung thu tu cua union MotionName trong types.ts.
const ALL: MotionName[] = [
  'none', 'fade', 'slide-up', 'slide-down', 'slide-left', 'slide-right',
  'zoom-in', 'zoom-out', 'pop', 'bounce-up', 'rotate-in', 'flip-x', 'flip-y',
  'blur-in',
];

test('fade starts transparent and finishes visible', () => {
  assert.equal(motionStyle('fade', 0, 60, 15).opacity, 0);
  assert.equal(motionStyle('fade', 15, 60, 15).opacity, 1);
});

test('none does not change the layer', () => {
  assert.deepEqual(motionStyle('none', 0, 60), {
    opacity: 1,
    transform: 'none',
  });
});

// Mot preset viet thieu se roi xuong nhanh `default` va im lang thanh 'none'.
// Vong nay la thu duy nhat bat duoc chuyen do.
test('every preset except none actually animates at frame 0', () => {
  for (const name of ALL) {
    if (name === 'none') continue;
    const at0 = motionStyle(name, 0, 60, 15, 30);
    const moves = at0.transform !== 'none' || Boolean(at0.filter);
    assert.ok(moves || at0.opacity < 1, `${name} khong lam gi o frame 0`);
  }
});

// Sau `motionFrames` moi preset phai ve dung cho: khong lech, khong mo.
test('every preset settles once the motion span is over', () => {
  for (const name of ALL) {
    const done = motionStyle(name, 60, 90, 15, 30);
    assert.ok(done.opacity > 0.99, `${name} chua hien het: ${done.opacity}`);
    for (const n of done.transform.match(/-?\d+(\.\d+)?/g) ?? []) {
      // Con lai chi duoc la 0 (translate/rotate) hoac 1 (scale) hoac 1200
      // (perspective — no la hang so cua canh nhin, khong phai bien do).
      const v = Math.abs(Number(n));
      assert.ok(v < 0.01 || Math.abs(v - 1) < 0.01 || v === 1200,
        `${name} con du chuyen dong: ${done.transform}`);
    }
    assert.ok(!done.filter || done.filter === 'blur(0.00px)',
      `${name} con du filter: ${done.filter}`);
  }
});

test('slide directions are mirror images of each other', () => {
  const up = motionStyle('slide-up', 0, 60, 15).transform;
  const down = motionStyle('slide-down', 0, 60, 15).transform;
  assert.equal(up, 'translateY(80px)');
  assert.equal(down, 'translateY(-80px)');
  assert.equal(motionStyle('slide-left', 0, 60, 15).transform, 'translateX(80px)');
  assert.equal(motionStyle('slide-right', 0, 60, 15).transform, 'translateX(-80px)');
});

test('flip carries a perspective, otherwise it is only a squash', () => {
  for (const name of ['flip-x', 'flip-y'] as MotionName[]) {
    assert.match(motionStyle(name, 0, 60, 15, 30).transform, /^perspective\(1200px\)/);
  }
});

test('blur-in gives back a real blur that clears', () => {
  assert.equal(motionStyle('blur-in', 0, 60, 15).filter, 'blur(18.00px)');
  assert.equal(motionStyle('blur-in', 15, 60, 15).filter, 'blur(0.00px)');
});

// Spring vot qua cho roi lui ve — do la ca ly do dung spring thay interpolate.
test('pop overshoots past its target before settling', () => {
  const span = 20;
  const peak = Math.max(...Array.from({length: span * 2}, (_, f) =>
    Number(motionStyle('pop', f, 90, span, 30).transform.match(/[\d.]+/)?.[0] ?? 0)));
  assert.ok(peak > 1, `pop khong vot qua 1: ${peak}`);
});

// motionFrames = do dai hieu ung, ke ca voi nhanh spring.
test('motionFrames controls the spring length too', () => {
  const short = motionStyle('pop', 10, 90, 10, 30).transform;
  const long = motionStyle('pop', 10, 90, 40, 30).transform;
  assert.notEqual(short, long);
});
