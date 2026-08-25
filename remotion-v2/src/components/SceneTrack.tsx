import React from 'react';
import {TransitionSeries, linearTiming} from '@remotion/transitions';
import {AbsoluteFill, Img, useCurrentFrame, interpolate} from 'remotion';
import type {SceneSpec} from '../model';
import {seriesDurationForScene, transitionDurationAfter} from '../model';
import {transitionPresentation} from '../transitions';
import {Video} from '@remotion/media';

const SceneVisual: React.FC<{readonly scene: SceneSpec}> = ({scene}) => {
  const frame = useCurrentFrame();
  const duration = scene.durationInFrames;
  const scale = interpolate(frame, [0, Math.max(1, duration)], [1, 1.08], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const style: React.CSSProperties = {
    width: '100%',
    height: '100%',
    objectFit: 'cover',
    transform: `scale(${scale})`,
  };
  return (
    <AbsoluteFill style={{overflow: 'hidden', backgroundColor: '#090b10'}}>
      {scene.type === 'video' ? (
        <Video src={scene.src} trimBefore={scene.trimBefore ?? 0} style={style} />
      ) : (
        <Img src={scene.src} style={style} />
      )}
    </AbsoluteFill>
  );
};

export const SceneTrack: React.FC<{readonly scenes: readonly SceneSpec[]}> = ({
  scenes,
}) => {
  return (
    <TransitionSeries name="Cảnh chính">
      {scenes.flatMap((scene, index) => {
        const transitionFrames = transitionDurationAfter(scene);
        const transition = scene.transitionToNext;
        const nodes: React.ReactNode[] = [
          <TransitionSeries.Sequence
            key={scene.id}
            name={`Cảnh · ${scene.name}`}
            durationInFrames={seriesDurationForScene(scene)}
          >
            <SceneVisual scene={scene} />
          </TransitionSeries.Sequence>,
        ];
        if (
          index < scenes.length - 1 &&
          transition &&
          transition.name !== 'cut' &&
          transitionFrames > 0
        ) {
          nodes.push(
            <TransitionSeries.Transition
              key={`${scene.id}-transition`}
              presentation={transitionPresentation(transition.name)}
              timing={linearTiming({durationInFrames: transitionFrames})}
            />,
          );
        }
        return nodes;
      })}
    </TransitionSeries>
  );
};
