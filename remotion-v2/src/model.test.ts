import assert from 'node:assert/strict';
import test from 'node:test';
import {
  compositionDuration,
  sceneTrackDuration,
  seriesDurationForScene,
  type SceneSpec,
} from './model';

const scenes: SceneSpec[] = [
  {
    id: 'a',
    name: 'A',
    src: 'a.png',
    type: 'image',
    durationInFrames: 90,
    transitionToNext: {name: 'fade', durationInFrames: 15},
  },
  {
    id: 'b',
    name: 'B',
    src: 'b.png',
    type: 'image',
    durationInFrames: 120,
  },
];

test('TransitionSeries padding preserves the V1 scene-track duration', () => {
  const sequenceFrames = scenes.reduce(
    (sum, scene) => sum + seriesDurationForScene(scene),
    0,
  );
  const transitionFrames = 15;
  assert.equal(sequenceFrames - transitionFrames, sceneTrackDuration(scenes));
  assert.equal(sceneTrackDuration(scenes), 210);
});

test('the longest active layer decides composition duration', () => {
  assert.equal(
    compositionDuration({
      scenes,
      overlays: [{from: 200, durationInFrames: 80} as never],
      text: [],
    }),
    280,
  );
});
