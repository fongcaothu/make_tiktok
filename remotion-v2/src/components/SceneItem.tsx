import React, {forwardRef, useImperativeHandle, useRef} from 'react';
import {Video} from '@remotion/media';
import {
  Img,
  Interactive,
  Sequence,
  interpolate,
  useCurrentFrame,
  type InteractiveBaseProps,
  type InteractiveTransformProps,
  type SequenceControls,
} from 'remotion';
import type {TransitionName} from '../model';

type SceneItemProps = InteractiveBaseProps &
  InteractiveTransformProps & {
    readonly src: string;
    readonly mediaType: 'image' | 'video';
    readonly nominalDurationInFrames: number;
    readonly trimBefore?: number;
    readonly transitionIn?: TransitionName;
    readonly transitionOut?: TransitionName;
    readonly transitionInFrames?: number;
    readonly transitionOutFrames?: number;
    readonly motion?: 'none' | 'zoom-in' | 'zoom-out';
  };

const transitionVariants = {
  cut: {},
  fade: {},
  'slide-left': {},
  'slide-right': {},
  'wipe-left': {},
  'wipe-right': {},
  'film-burn': {},
  ripple: {},
  'cross-zoom': {},
} as const;

const schema = {
  ...Interactive.baseSchema,
  ...Interactive.transformSchema,
  src: {type: 'asset', default: undefined, description: 'Media'},
  mediaType: {
    type: 'enum',
    default: 'image',
    description: 'Media type',
    variants: {image: {}, video: {}},
  },
  motion: {
    type: 'enum',
    default: 'zoom-in',
    description: 'Motion',
    variants: {'zoom-in': {}, 'zoom-out': {}, none: {}},
  },
  transitionIn: {
    type: 'enum',
    default: 'cut',
    description: 'Transition in',
    variants: transitionVariants,
  },
  transitionOut: {
    type: 'enum',
    default: 'cut',
    description: 'Transition out',
    variants: transitionVariants,
  },
} as const;

const transitionStyle = ({
  name,
  progress,
  entering,
}: {
  readonly name: TransitionName;
  readonly progress: number;
  readonly entering: boolean;
}): React.CSSProperties => {
  if (name === 'cut') return {};
  const visible = entering ? progress : 1 - progress;
  if (name === 'slide-left') {
    return {opacity: visible, translate: `${(entering ? 1 - progress : -progress) * 100}% 0`};
  }
  if (name === 'slide-right') {
    return {opacity: visible, translate: `${(entering ? progress - 1 : progress) * 100}% 0`};
  }
  if (name === 'wipe-left') {
    return {clipPath: `inset(0 ${(entering ? 1 - progress : progress) * 100}% 0 0)`};
  }
  if (name === 'wipe-right') {
    return {clipPath: `inset(0 0 0 ${(entering ? 1 - progress : progress) * 100}%)`};
  }
  if (name === 'cross-zoom') {
    return {opacity: visible, scale: entering ? 1.15 - progress * 0.15 : 1 + progress * 0.12};
  }
  return {opacity: visible};
};

const SceneItemInner = forwardRef<
  HTMLDivElement,
  SceneItemProps & {readonly controls: SequenceControls | undefined}
>((props, ref) => {
  const {
    src,
    mediaType,
    nominalDurationInFrames,
    trimBefore = 0,
    transitionIn = 'cut',
    transitionOut = 'cut',
    transitionInFrames = 0,
    transitionOutFrames = 0,
    motion = 'zoom-in',
    style,
    name,
    controls,
    ...sequenceProps
  } = props;
  const outlineRef = useRef<HTMLDivElement>(null);
  useImperativeHandle(ref, () => outlineRef.current as HTMLDivElement, []);
  const frame = useCurrentFrame();
  const inProgress = transitionInFrames > 0
    ? interpolate(frame, [0, transitionInFrames], [0, 1], {
        extrapolateLeft: 'clamp', extrapolateRight: 'clamp',
      })
    : 1;
  const outProgress = transitionOutFrames > 0
    ? interpolate(
        frame,
        [nominalDurationInFrames, nominalDurationInFrames + transitionOutFrames],
        [0, 1],
        {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'},
      )
    : 0;
  const motionProgress = interpolate(
    frame,
    [0, Math.max(1, nominalDurationInFrames)],
    [0, 1],
    {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'},
  );
  const motionScale = motion === 'none'
    ? 1
    : motion === 'zoom-out'
      ? 1.08 - motionProgress * 0.08
      : 1 + motionProgress * 0.08;
  const inStyle = transitionStyle({name: transitionIn, progress: inProgress, entering: true});
  const outStyle = transitionStyle({name: transitionOut, progress: outProgress, entering: false});
  const mediaStyle: React.CSSProperties = {
    width: '100%', height: '100%', objectFit: 'cover', display: 'block', scale: motionScale,
  };

  return (
    <Sequence {...sequenceProps} layout="none" name={name ?? '<SceneItem>'} controls={controls}>
      <div
        ref={outlineRef}
        style={{position: 'absolute', inset: 0, overflow: 'hidden', ...style, ...inStyle, ...outStyle}}
      >
        {mediaType === 'video' ? (
          <Video src={src} trimBefore={trimBefore} style={mediaStyle} showInTimeline={false} />
        ) : (
          <Img src={src} style={mediaStyle} />
        )}
      </div>
    </Sequence>
  );
});

export const SceneItem = Interactive.withSchema({
  Component: SceneItemInner,
  componentName: '<SceneItem>',
  componentIdentity: null,
  schema,
  supportsEffects: true,
});
