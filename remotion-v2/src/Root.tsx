import React from 'react';
import {Composition} from 'remotion';
import {ManifestComposition} from './ManifestComposition';
import {DEFAULT_MANIFEST, type RenderManifest} from './types';

export const RemotionRoot: React.FC = () => {
  return (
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
  );
};
