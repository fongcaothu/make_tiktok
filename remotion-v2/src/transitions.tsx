import type {TransitionPresentation} from '@remotion/transitions';
import {crossZoom} from '@remotion/transitions/cross-zoom';
import {fade} from '@remotion/transitions/fade';
import {filmBurn} from '@remotion/transitions/film-burn';
import {ripple} from '@remotion/transitions/ripple';
import {slide} from '@remotion/transitions/slide';
import {wipe} from '@remotion/transitions/wipe';
import {HtmlInCanvas} from 'remotion';
import type {TransitionName} from './model';

export const transitionPresentation = (
  name: Exclude<TransitionName, 'cut'>,
): TransitionPresentation<Record<string, unknown>> => {
  switch (name) {
    case 'slide-left':
      return slide({direction: 'from-right'});
    case 'slide-right':
      return slide({direction: 'from-left'});
    case 'wipe-left':
      return wipe({direction: 'from-right'});
    case 'wipe-right':
      return wipe({direction: 'from-left'});
    case 'film-burn':
      return HtmlInCanvas.isSupported() ? filmBurn({seed: 1945}) : fade();
    case 'ripple':
      return HtmlInCanvas.isSupported()
        ? ripple({amplitude: 0.08, speed: 18})
        : fade();
    case 'cross-zoom':
      return HtmlInCanvas.isSupported()
        ? crossZoom({strength: 0.35})
        : slide({direction: 'from-right'});
    case 'fade':
      return fade();
  }
};
