export const VIDEO_WIDTH = 1080;
export const VIDEO_HEIGHT = 1920;
export const VIDEO_FPS = 30;

export type TransitionName =
  | 'cut'
  | 'fade'
  | 'slide-left'
  | 'slide-right'
  | 'wipe-left'
  | 'wipe-right'
  | 'film-burn'
  | 'ripple'
  | 'cross-zoom';

export type TransitionSpec = {
  readonly name: TransitionName;
  readonly durationInFrames: number;
};

export type SceneSpec = {
  readonly id: string;
  readonly name: string;
  readonly src: string;
  readonly type: 'image' | 'video';
  readonly durationInFrames: number;
  readonly trimBefore?: number;
  readonly transitionToNext?: TransitionSpec;
};

export type OverlaySpec = {
  readonly id: string;
  readonly name: string;
  readonly src: string;
  readonly type: 'image' | 'video';
  readonly from: number;
  readonly durationInFrames: number;
  readonly trimBefore?: number;
  readonly style?: React.CSSProperties;
};

export type TextSpec = {
  readonly id: string;
  readonly name: string;
  readonly text: string;
  readonly from: number;
  readonly durationInFrames: number;
  readonly style?: React.CSSProperties;
};

export const secToFrames = (seconds: number, fps = VIDEO_FPS): number =>
  Math.max(0, Math.round(seconds * fps));

export const transitionDurationAfter = (scene: SceneSpec): number => {
  const transition = scene.transitionToNext;
  if (!transition || transition.name === 'cut') return 0;
  return Math.max(1, Math.min(transition.durationInFrames, scene.durationInFrames - 1));
};

/**
 * TransitionSeries overlaps adjacent sequences and normally shortens the video.
 * V1 timing treats a transition as extra material after the outgoing scene, so
 * every sequence except the last is lengthened by its outgoing transition.
 */
export const seriesDurationForScene = (scene: SceneSpec): number =>
  scene.durationInFrames + transitionDurationAfter(scene);

export const sceneTrackDuration = (scenes: readonly SceneSpec[]): number =>
  scenes.reduce((total, scene) => total + scene.durationInFrames, 0);

export const farthestFrame = (
  items: readonly {readonly from: number; readonly durationInFrames: number}[],
): number =>
  items.reduce(
    (maximum, item) => Math.max(maximum, item.from + item.durationInFrames),
    0,
  );

export const compositionDuration = ({
  scenes,
  overlays,
  text,
  minimum = VIDEO_FPS * 5,
}: {
  readonly scenes: readonly SceneSpec[];
  readonly overlays: readonly OverlaySpec[];
  readonly text: readonly TextSpec[];
  readonly minimum?: number;
}): number =>
  Math.max(
    minimum,
    sceneTrackDuration(scenes),
    farthestFrame(overlays),
    farthestFrame(text),
  );
