import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Img,
  OffthreadVideo,
  Sequence,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import {motionStyle} from './motion';
import type {ManifestLayer, RenderManifest} from './types';

const visualBox = (layer: ManifestLayer): React.CSSProperties => {
  const style = layer.style ?? {};
  return {
    position: 'absolute',
    left: style.x ?? 0,
    top: style.y ?? 0,
    width: style.width ?? '100%',
    height: style.height ?? '100%',
    borderRadius: style.borderRadius ?? 0,
    overflow: style.borderRadius ? 'hidden' : undefined,
    zIndex: style.zIndex ?? 0,
  };
};

const VisualLayer: React.FC<{layer: Exclude<ManifestLayer, {type: 'audio'}>}> = ({
  layer,
}) => {
  const frame = useCurrentFrame();
  // fps that phai di kem: mot nua so preset chay bang `spring`, ma spring tinh
  // nhip theo fps chu khong theo so frame.
  const {fps} = useVideoConfig();
  const animated = motionStyle(
    layer.motion,
    frame,
    layer.durationInFrames,
    layer.motionFrames,
    fps,
  );
  const baseScale = layer.style?.scale ?? 1;
  const rotate = layer.style?.rotate ?? 0;
  const transform = [
    animated.transform === 'none' ? '' : animated.transform,
    baseScale === 1 ? '' : `scale(${baseScale})`,
    rotate === 0 ? '' : `rotate(${rotate}deg)`,
  ]
    .filter(Boolean)
    .join(' ') || 'none';
  const common: React.CSSProperties = {
    ...visualBox(layer),
    opacity: animated.opacity * (layer.style?.opacity ?? 1),
    transform,
    transformOrigin: 'center center',
    ...(animated.filter ? {filter: animated.filter} : {}),
  };

  if (layer.type === 'text') {
    return (
      <div
        style={{
          ...common,
          height: layer.style?.height ?? 'auto',
          color: layer.color ?? '#ffffff',
          fontFamily: layer.fontFamily ?? 'Arial, sans-serif',
          fontSize: layer.fontSize ?? 72,
          fontWeight: layer.fontWeight ?? 700,
          lineHeight: layer.lineHeight ?? 1.15,
          textAlign: layer.textAlign ?? 'left',
          backgroundColor: layer.backgroundColor ?? 'transparent',
          padding: layer.padding ?? 0,
          whiteSpace: 'pre-wrap',
        }}
      >
        {layer.text}
      </div>
    );
  }

  const mediaStyle: React.CSSProperties = {
    width: '100%',
    height: '100%',
    objectFit: layer.fit ?? 'cover',
  };
  return (
    <div style={common}>
      {layer.type === 'image' ? (
        <Img src={staticFile(layer.src)} style={mediaStyle} />
      ) : (
        <OffthreadVideo
          src={staticFile(layer.src)}
          style={mediaStyle}
          trimBefore={layer.trimBefore ?? 0}
          volume={layer.volume ?? 1}
        />
      )}
    </div>
  );
};

export const ManifestComposition: React.FC<RenderManifest> = ({
  background = '#000000',
  layers,
}) => {
  return (
    <AbsoluteFill style={{backgroundColor: background, overflow: 'hidden'}}>
      {layers.map((layer, index) => (
        <Sequence
          key={layer.id ?? `${layer.type}-${index}`}
          from={layer.from}
          durationInFrames={layer.durationInFrames}
          name={layer.id ?? `${layer.type} ${index + 1}`}
        >
          {layer.type === 'audio' ? (
            <Audio
              src={staticFile(layer.src)}
              trimBefore={layer.trimBefore ?? 0}
              volume={layer.volume ?? 1}
            />
          ) : (
            <VisualLayer layer={layer} />
          )}
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
