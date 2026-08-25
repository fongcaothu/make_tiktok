import React from 'react';
import {
  AbsoluteFill,
  Img,
  OffthreadVideo,
  Sequence,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import {ELEMENTS} from './elements/registry.gen';
import {motionStyle} from './motion';
import type {ManifestLayer, RenderManifest} from './types';

const visualBox = (layer: ManifestLayer): React.CSSProperties => {
  const style = layer.style ?? {};
  return {
    position: 'absolute',
    left: style.x ?? 0,
    top: style.y ?? 0,
    width: style.width ?? '100%',
    // Bo trong chieu cao = tu cao theo noi dung. Chi co nghia voi hop neo theo
    // tam; hop kieu cu van phai phu kin khung nhu truoc.
    height: style.height ?? (layer.centered ? 'auto' : '100%'),
    borderRadius: style.borderRadius ?? 0,
    overflow: style.borderRadius ? 'hidden' : undefined,
    zIndex: style.zIndex ?? 0,
  };
};

const VisualLayer: React.FC<{layer: ManifestLayer}> = ({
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
    // Hop neo theo tam: dua goc tren-trai ve dung tam TRUOC moi phep khac.
    // transformOrigin van la center nen scale/rotate cua motion khong doi.
    layer.centered ? 'translate(-50%, -50%)' : '',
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

  if (layer.type === 'element') {
    const found = ELEMENTS.find((e) => e.slug === layer.el);
    if (!found) return null;
    const Element = found.component;
    // Element ve o kich thuoc GOC cua no roi thu phong cho vua be ngang hop.
    // Lam nguoc lai (ep element vao mot hop la) thi bo cuc ben trong no vo:
    // co chu, khoang cach, ban kinh bo goc deu tinh theo pixel that.
    const box = layer.style?.width;
    const k = typeof box === 'number' ? box / found.width : 1;
    return (
      <div style={{...common, height: found.height * k}}>
        <div style={{
          position: 'absolute',
          left: 0,
          top: 0,
          width: found.width,
          height: found.height,
          transform: `scale(${k})`,
          transformOrigin: 'top left',
        }}>
          <Element />
        </div>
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
          <VisualLayer layer={layer} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
