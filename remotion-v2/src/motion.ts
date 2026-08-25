import {Easing, interpolate, spring} from 'remotion';
import {
  makeTransform,
  perspective,
  rotate,
  rotateX,
  rotateY,
  scale,
  translateX,
  translateY,
} from '@remotion/animation-utils';
import type {MotionName} from './types';

export type MotionStyle = {
  opacity: number;
  transform: string;
  filter?: string;
};

// Bien do mac dinh cua mot cu truot, tinh bang pixel cua khung 1080x1920.
const SLIDE = 80;
const BOUNCE = 140;

// Spring cua Remotion doi `fps` that de tinh nhip. `motionStyle` van cho phep
// bo trong (mac dinh 30) vi ManifestComposition la cho duy nhat biet fps that,
// con test thi goi thang.
const DEFAULT_FPS = 30;

// `durationInFrames` keo ca duong cong spring vao dung `span`, nen o "Motion
// frames" tren ban dung van la thu quyet dinh do dai hieu ung — giong het
// nhanh interpolate. Khong dung cai nay thi spring chay theo config va o kia
// thanh vo nghia voi mot nua so preset.
const springAt = (
  frame: number,
  fps: number,
  span: number,
  damping: number,
) =>
  spring({
    frame,
    fps,
    durationInFrames: span,
    config: {damping, mass: 1, stiffness: 100},
  });

export const motionStyle = (
  motion: MotionName = 'none',
  frame: number,
  durationInFrames: number,
  motionFrames = 15,
  fps = DEFAULT_FPS,
): MotionStyle => {
  const span = Math.max(1, Math.min(motionFrames, durationInFrames));
  const progress = interpolate(frame, [0, span], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });
  // Phan mo dan cua cac preset spring: chay nhanh hon chuyen dong mot chut de
  // clip khong con trong suot trong luc no da dung gan dung cho.
  const fade = interpolate(frame, [0, span * 0.6], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const rest = 1 - progress;

  switch (motion) {
    case 'fade':
      return {opacity: progress, transform: 'none'};

    // Bon huong truot: ten la huong DI CHUYEN, nen 'slide-up' bat dau o duoi
    // roi di len — cung quy uoc voi 18 hieu ung cua layer B-roll ben V1.
    case 'slide-up':
      return {opacity: progress, transform: makeTransform([translateY(rest * SLIDE)])};
    case 'slide-down':
      return {opacity: progress, transform: makeTransform([translateY(-rest * SLIDE)])};
    case 'slide-left':
      return {opacity: progress, transform: makeTransform([translateX(rest * SLIDE)])};
    case 'slide-right':
      return {opacity: progress, transform: makeTransform([translateX(-rest * SLIDE)])};

    case 'zoom-in':
      return {opacity: progress, transform: makeTransform([scale(0.85 + progress * 0.15)])};
    case 'zoom-out':
      return {opacity: progress, transform: makeTransform([scale(1.15 - progress * 0.15)])};

    // damping 9 cho spring vot qua cho mot chut roi lui ve — dung cu "nhun"
    // ma duong cong `back` cua layer Chu ben V1 dang lam.
    case 'pop': {
      const s = springAt(frame, fps, span, 9);
      return {opacity: fade, transform: makeTransform([scale(0.6 + s * 0.4)])};
    }
    case 'bounce-up': {
      const s = springAt(frame, fps, span, 11);
      return {opacity: fade, transform: makeTransform([translateY((1 - s) * BOUNCE)])};
    }
    case 'rotate-in': {
      const s = springAt(frame, fps, span, 12);
      return {
        opacity: fade,
        transform: makeTransform([rotate((1 - s) * -14), scale(0.9 + s * 0.1)]),
      };
    }

    // Lat thi bat buoc phai co `perspective`, khong thi rotateX/rotateY chi la
    // mot phep nen theo truc chu khong ra chieu sau nao.
    case 'flip-x': {
      const s = springAt(frame, fps, span, 14);
      return {
        opacity: fade,
        transform: makeTransform([perspective(1200), rotateX((1 - s) * 90)]),
      };
    }
    case 'flip-y': {
      const s = springAt(frame, fps, span, 14);
      return {
        opacity: fade,
        transform: makeTransform([perspective(1200), rotateY((1 - s) * 90)]),
      };
    }

    case 'blur-in':
      return {
        opacity: progress,
        transform: makeTransform([scale(1.04 - progress * 0.04)]),
        filter: `blur(${(rest * 18).toFixed(2)}px)`,
      };

    default:
      return {opacity: 1, transform: 'none'};
  }
};
