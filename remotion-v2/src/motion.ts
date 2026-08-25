import {Easing, interpolate} from 'remotion';
import type {MotionName} from './types';

export type MotionStyle = {
  opacity: number;
  transform: string;
};

export const motionStyle = (
  motion: MotionName = 'none',
  frame: number,
  durationInFrames: number,
  motionFrames = 15,
): MotionStyle => {
  const span = Math.max(1, Math.min(motionFrames, durationInFrames));
  const progress = interpolate(frame, [0, span], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });

  if (motion === 'fade') {
    return {opacity: progress, transform: 'none'};
  }
  if (motion === 'slide-up') {
    return {opacity: progress, transform: `translateY(${(1 - progress) * 80}px)`};
  }
  if (motion === 'slide-left') {
    return {opacity: progress, transform: `translateX(${(1 - progress) * 80}px)`};
  }
  if (motion === 'zoom-in') {
    return {opacity: progress, transform: `scale(${0.85 + progress * 0.15})`};
  }
  if (motion === 'zoom-out') {
    return {opacity: progress, transform: `scale(${1.15 - progress * 0.15})`};
  }
  return {opacity: 1, transform: 'none'};
};
