import React, {forwardRef, useImperativeHandle, useRef} from 'react';
import {
  Interactive,
  Sequence,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
  type InteractiveBaseProps,
  type InteractiveTransformProps,
  type SequenceControls,
} from 'remotion';

export type TextItemProps = InteractiveBaseProps &
  InteractiveTransformProps & {
    readonly text: string;
    readonly animation?: 'none' | 'fade' | 'slide-up' | 'spring-pop';
  };

const textSchema = {
  ...Interactive.baseSchema,
  ...Interactive.transformSchema,
  ...Interactive.textSchema,
  text: {
    type: 'text-content',
    default: 'Nội dung',
    description: 'Text',
    keyframable: false,
  },
  animation: {
    type: 'enum',
    default: 'fade',
    description: 'Animation',
    variants: {none: {}, fade: {}, 'slide-up': {}, 'spring-pop': {}},
  },
} as const;

const TextItemInner = forwardRef<
  HTMLDivElement,
  TextItemProps & {readonly controls: SequenceControls | undefined}
>(({text, animation = 'fade', style, name, controls, ...sequenceProps}, ref) => {
  const outlineRef = useRef<HTMLDivElement>(null);
  useImperativeHandle(ref, () => outlineRef.current as HTMLDivElement, []);
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const entrance = animation === 'spring-pop'
    ? spring({frame, fps, config: {damping: 15, stiffness: 150, mass: 0.7}})
    : interpolate(frame, [0, 12], [0, 1], {
        extrapolateLeft: 'clamp', extrapolateRight: 'clamp',
      });
  const animatedStyle: React.CSSProperties = animation === 'none'
    ? {}
    : animation === 'slide-up'
      ? {opacity: entrance, transform: `translateY(${(1 - entrance) * 45}px)`}
      : animation === 'spring-pop'
        ? {opacity: Math.min(1, entrance * 1.5), transform: `scale(${0.72 + entrance * 0.28})`}
        : {opacity: entrance};
  return (
    <Sequence
      {...sequenceProps}
      layout="none"
      name={name ?? '<TextItem>'}
      controls={controls}
    >
      <div
        ref={outlineRef}
        style={{
          position: 'absolute',
          left: 90,
          right: 90,
          top: 760,
          color: '#fff',
          fontFamily: 'Montserrat, Inter, sans-serif',
          fontSize: 70,
          fontWeight: 800,
          lineHeight: 1.12,
          textAlign: 'center',
          textShadow: '0 5px 18px rgba(0,0,0,.72)',
          whiteSpace: 'pre-wrap',
          ...style,
        }}
      >
        <span style={{display: 'block', ...animatedStyle}}>{text}</span>
      </div>
    </Sequence>
  );
});

export const TextItem = Interactive.withSchema({
  Component: TextItemInner,
  componentName: '<TextItem>',
  componentIdentity: null,
  schema: textSchema,
  supportsEffects: true,
});
