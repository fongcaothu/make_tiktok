import React from 'react';
import {Composition} from 'remotion';
import {ManifestComposition} from './ManifestComposition';
import {ELEMENTS} from './elements/registry.gen';
import {DEFAULT_MANIFEST, type RenderManifest} from './types';

export const RemotionRoot: React.FC = () => {
  return (
    <>
    {/* Bo Remotion Elements lay ve bang scripts/sync-elements.mjs. Moi element
        la MOT composition rieng, dung kich thuoc / fps / do dai ma tac gia khai
        — dat sai khung thi mot element 640x200 nam lot thom giua khung den.
        Id thay '/' bang '-' vi id composition khong nhan dau gach cheo. */}
    {ELEMENTS.map((el) => (
      <Composition
        key={el.slug}
        id={el.slug.replace(/\//g, '-')}
        component={el.component}
        width={el.width}
        height={el.height}
        fps={el.fps}
        durationInFrames={el.durationInFrames}
      />
    ))}
    <Composition
      id="ManifestVideo"
      component={ManifestComposition}
      width={DEFAULT_MANIFEST.width}
      height={DEFAULT_MANIFEST.height}
      fps={DEFAULT_MANIFEST.fps}
      durationInFrames={DEFAULT_MANIFEST.durationInFrames}
      defaultProps={DEFAULT_MANIFEST}
      calculateMetadata={({props}) => {
        const manifest = props as RenderManifest;
        return {
          width: manifest.width,
          height: manifest.height,
          fps: manifest.fps,
          durationInFrames: manifest.durationInFrames,
        };
      }}
    />
    </>
  );
};
