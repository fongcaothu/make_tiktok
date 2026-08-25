import React, {useEffect} from 'react';
import {getRemotionEnvironment, useCurrentFrame} from 'remotion';

export const StudioBridge: React.FC = () => {
  const frame = useCurrentFrame();
  useEffect(() => {
    if (!getRemotionEnvironment().isStudio || window.parent === window) return;
    window.parent.postMessage({type: 'automakevideo-playhead', frame}, '*');
  }, [frame]);
  return null;
};
