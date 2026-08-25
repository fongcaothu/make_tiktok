import React, {forwardRef, useImperativeHandle, useRef} from 'react';
import {Audio} from '@remotion/media';
import {
  Interactive,
  Sequence,
  type InteractiveBaseProps,
  type SequenceControls,
} from 'remotion';

type AudioItemProps = InteractiveBaseProps & {
  readonly src: string;
  readonly volume?: number;
  readonly playbackRate?: number;
};

const schema = {
  ...Interactive.baseSchema,
  src: {type: 'asset', default: undefined, description: 'Audio'},
  volume: {
    type: 'number', default: 1, min: 0, max: 2, step: 0.05,
    description: 'Volume', hiddenFromList: false,
  },
  playbackRate: {
    type: 'number', default: 1, min: 0.5, max: 2, step: 0.05,
    description: 'Speed', hiddenFromList: false,
  },
} as const;

const AudioItemInner = forwardRef<
  HTMLDivElement,
  AudioItemProps & {readonly controls: SequenceControls | undefined}
>(({src, volume = 1, playbackRate = 1, name, controls, ...sequenceProps}, ref) => {
  const outlineRef = useRef<HTMLDivElement>(null);
  useImperativeHandle(ref, () => outlineRef.current as HTMLDivElement, []);
  return (
    <Sequence {...sequenceProps} layout="none" name={name ?? '<AudioItem>'} controls={controls}>
      <div ref={outlineRef} style={{display: 'none'}} />
      <Audio src={src} volume={volume} playbackRate={playbackRate} showInTimeline={false} />
    </Sequence>
  );
});

export const AudioItem = Interactive.withSchema({
  Component: AudioItemInner,
  componentName: '<AudioItem>',
  componentIdentity: null,
  schema,
  supportsEffects: false,
});
