import React, {forwardRef, useImperativeHandle, useRef} from 'react';
import {Video} from '@remotion/media';
import {
  Img,
  Interactive,
  Sequence,
  type InteractiveBaseProps,
  type InteractiveTransformProps,
  type SequenceControls,
} from 'remotion';

export type MediaItemProps = InteractiveBaseProps &
  InteractiveTransformProps & {
    readonly src: string;
    readonly mediaType: 'image' | 'video';
    readonly objectFit?: 'cover' | 'contain';
    readonly trimBefore?: number;
  };

const mediaSchema = {
  ...Interactive.baseSchema,
  ...Interactive.transformSchema,
  src: {
    type: 'asset',
    default: undefined,
    description: 'Media',
    keyframable: false,
  },
  mediaType: {
    type: 'enum',
    default: 'image',
    description: 'Media type',
    variants: {image: {}, video: {}},
  },
  objectFit: {
    type: 'enum',
    default: 'cover',
    description: 'Fit',
    variants: {cover: {}, contain: {}},
  },
} as const;

const MediaItemInner = forwardRef<
  HTMLDivElement,
  MediaItemProps & {readonly controls: SequenceControls | undefined}
>(
  (
    {
      src,
      mediaType,
      objectFit = 'cover',
      trimBefore = 0,
      style,
      name,
      controls,
      ...sequenceProps
    },
    ref,
  ) => {
    const outlineRef = useRef<HTMLDivElement>(null);
    useImperativeHandle(ref, () => outlineRef.current as HTMLDivElement, []);
    const mediaStyle: React.CSSProperties = {
      width: '100%',
      height: '100%',
      objectFit,
      display: 'block',
    };

    return (
      <Sequence
        {...sequenceProps}
        layout="none"
        name={name ?? '<MediaItem>'}
        controls={controls}
      >
        <div
          ref={outlineRef}
          style={{
            position: 'absolute',
            inset: 0,
            overflow: 'hidden',
            ...style,
          }}
        >
          {mediaType === 'video' ? (
            <Video src={src} trimBefore={trimBefore} style={mediaStyle} />
          ) : (
            <Img src={src} style={mediaStyle} />
          )}
        </div>
      </Sequence>
    );
  },
);

export const MediaItem = Interactive.withSchema({
  Component: MediaItemInner,
  componentName: '<MediaItem>',
  componentIdentity: null,
  schema: mediaSchema,
  supportsEffects: true,
});
