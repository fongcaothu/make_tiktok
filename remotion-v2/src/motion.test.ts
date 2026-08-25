import assert from 'node:assert/strict';
import test from 'node:test';
import {motionStyle} from './motion';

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
