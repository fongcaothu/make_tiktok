// Danh sach nay la ban khai GOC cua cac preset chuyen dong. Server giu mot ban
// sao trong REMOTION_MOTIONS (files/webui.py) de kiem tra manifest gui len, va
// test_remotion_workspace.py doc thang file nay de bat hai ben troi khoi nhau.
export type MotionName =
  | 'none'
  | 'fade'
  | 'slide-up'
  | 'slide-down'
  | 'slide-left'
  | 'slide-right'
  | 'zoom-in'
  | 'zoom-out'
  | 'pop'
  | 'bounce-up'
  | 'rotate-in'
  | 'flip-x'
  | 'flip-y'
  | 'blur-in';

export type LayerStyle = {
  x?: number;
  y?: number;
  width?: number;
  height?: number;
  opacity?: number;
  scale?: number;
  rotate?: number;
  zIndex?: number;
  borderRadius?: number;
};

type TimedLayer = {
  id?: string;
  from: number;
  durationInFrames: number;
  motion?: MotionName;
  motionFrames?: number;
  style?: LayerStyle;
};

export type ImageLayer = TimedLayer & {
  type: 'image';
  src: string;
  fit?: 'cover' | 'contain' | 'fill';
};

export type VideoLayer = TimedLayer & {
  type: 'video';
  src: string;
  fit?: 'cover' | 'contain' | 'fill';
  trimBefore?: number;
  volume?: number;
};

export type AudioLayer = TimedLayer & {
  type: 'audio';
  src: string;
  trimBefore?: number;
  volume?: number;
};

export type TextLayer = TimedLayer & {
  type: 'text';
  text: string;
  color?: string;
  fontFamily?: string;
  fontSize?: number;
  fontWeight?: number | string;
  lineHeight?: number;
  textAlign?: 'left' | 'center' | 'right';
  backgroundColor?: string;
  padding?: number;
};

export type ManifestLayer = ImageLayer | VideoLayer | AudioLayer | TextLayer;

export type RenderManifest = {
  width: number;
  height: number;
  fps: number;
  durationInFrames: number;
  background?: string;
  layers: ManifestLayer[];
};

export const DEFAULT_MANIFEST: RenderManifest = {
  width: 1080,
  height: 1920,
  fps: 30,
  durationInFrames: 150,
  background: '#000000',
  layers: [],
};
