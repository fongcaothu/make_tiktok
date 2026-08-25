// SINH TU DONG boi scripts/sync-elements.mjs — dung sua tay.
// Nguon: https://github.com/remotion-dev/remotion/tree/main/packages/docs/elements
import {LiquidContours} from './backgrounds/liquid-contours/liquid-contours';
import {MapFlyover} from './maps/map-flyover/a-to-b-map-flyover';
import {WatercolorMap} from './maps/watercolor-map/watercolor-map';
import {NotebookPaper} from './backgrounds/notebook-paper/notebook-paper';
import {PaperTexture} from './backgrounds/paper-texture/paper-texture';
import {RotatingStarburst} from './backgrounds/rotating-starburst/rotating-starburst';
import {LocationLowerThird} from './overlays/location-lower-third/location-lower-third';
import {NameLowerThird} from './overlays/name-lower-third/name-lower-third';
import {YouTubeCommentHighlight} from './youtube/youtube-comment-highlight/youtube-comment-highlight';
import {YouTubeEndCard} from './youtube/youtube-end-card/youtube-end-card';
import {YouTubeSubscribeNudge} from './youtube/youtube-subscribe-nudge/youtube-subscribe-nudge';
import {HorizontalBarChart} from './data/horizontal-bar-chart/horizontal-bar-chart';
import {LineChart} from './data/line-chart/line-chart';
import {PieChart} from './data/pie-chart/pie-chart';
import {NumberCounter} from './data/number-counter/number-counter';
import {VerticalBarChart} from './data/vertical-bar-chart/vertical-bar-chart';
import {ProductCollection} from './commerce/product-collection/product-collection';
import {ProductDiscountCallout} from './commerce/product-discount-callout/product-discount-callout';
import {ProductOffer} from './commerce/product-offer/product-offer';
import {CircleMarker} from './text/circle-marker/circle-marker';
import {CrossedOffText} from './text/crossed-off/crossed-off';
import {SpinningTextWheel} from './text/spinning-text-wheel/spinning-text-wheel';
import {OnScreenMessages} from './storytelling/on-screen-messages/on-screen-messages';
import {PolaroidPictures} from './storytelling/polaroid-pictures/polaroid-pictures';
import {NewsArticleHighlight} from './text/news-article-highlight/news-article-highlight';
import {StrikeThroughText} from './text/strike-through/strike-through';
import {TextMarker} from './text/text-marker/text-marker';
import {MovingPillCaptions} from './captions/moving-pill-captions/moving-pill-captions';
import {PoppingWordCaptions} from './captions/popping-word-captions/popping-word-captions';
import {WordHighlightCaptions} from './captions/word-highlight-captions/word-highlight-captions';

export type ElementEntry = {
  readonly slug: string;
  readonly title: string;
  readonly component: React.FC;
  readonly width: number;
  readonly height: number;
  readonly fps: number;
  readonly durationInFrames: number;
};

export const ELEMENTS: ElementEntry[] = [
  {slug: 'backgrounds/liquid-contours', title: "Liquid Contours", component: LiquidContours as React.FC,
   width: 1920, height: 1080, fps: 30, durationInFrames: 240},
  {slug: 'maps/map-flyover', title: "Map Flyover", component: MapFlyover as React.FC,
   width: 1920, height: 1080, fps: 30, durationInFrames: 285},
  {slug: 'maps/watercolor-map', title: "Watercolor Map", component: WatercolorMap as React.FC,
   width: 1920, height: 1080, fps: 30, durationInFrames: 200},
  {slug: 'backgrounds/notebook-paper', title: "Notebook Paper", component: NotebookPaper as React.FC,
   width: 1920, height: 1080, fps: 30, durationInFrames: 120},
  {slug: 'backgrounds/paper-texture', title: "Paper Texture", component: PaperTexture as React.FC,
   width: 1920, height: 1080, fps: 30, durationInFrames: 120},
  {slug: 'backgrounds/rotating-starburst', title: "Rotating Starburst", component: RotatingStarburst as React.FC,
   width: 1920, height: 1080, fps: 30, durationInFrames: 240},
  {slug: 'overlays/location-lower-third', title: "Location Lower Third", component: LocationLowerThird as React.FC,
   width: 1920, height: 1080, fps: 30, durationInFrames: 120},
  {slug: 'overlays/name-lower-third', title: "Name Lower Third", component: NameLowerThird as React.FC,
   width: 1920, height: 1080, fps: 30, durationInFrames: 120},
  {slug: 'youtube/youtube-comment-highlight', title: "Youtube Comment Highlight", component: YouTubeCommentHighlight as React.FC,
   width: 1920, height: 1080, fps: 30, durationInFrames: 180},
  {slug: 'youtube/youtube-end-card', title: "Youtube End Card", component: YouTubeEndCard as React.FC,
   width: 1920, height: 1080, fps: 30, durationInFrames: 150},
  {slug: 'youtube/youtube-subscribe-nudge', title: "Youtube Subscribe Nudge", component: YouTubeSubscribeNudge as React.FC,
   width: 1920, height: 1080, fps: 30, durationInFrames: 120},
  {slug: 'data/horizontal-bar-chart', title: "Horizontal Bar Chart", component: HorizontalBarChart as React.FC,
   width: 1920, height: 1080, fps: 30, durationInFrames: 120},
  {slug: 'data/line-chart', title: "Line Chart", component: LineChart as React.FC,
   width: 1920, height: 1080, fps: 30, durationInFrames: 120},
  {slug: 'data/pie-chart', title: "Pie Chart", component: PieChart as React.FC,
   width: 1920, height: 1080, fps: 30, durationInFrames: 120},
  {slug: 'data/number-counter', title: "Number Counter", component: NumberCounter as React.FC,
   width: 1920, height: 1080, fps: 30, durationInFrames: 120},
  {slug: 'data/vertical-bar-chart', title: "Vertical Bar Chart", component: VerticalBarChart as React.FC,
   width: 1920, height: 1080, fps: 30, durationInFrames: 120},
  {slug: 'commerce/product-collection', title: "Product Collection", component: ProductCollection as React.FC,
   width: 1080, height: 1080, fps: 30, durationInFrames: 150},
  {slug: 'commerce/product-discount-callout', title: "Product Discount Callout", component: ProductDiscountCallout as React.FC,
   width: 1080, height: 1080, fps: 30, durationInFrames: 120},
  {slug: 'commerce/product-offer', title: "Product Offer", component: ProductOffer as React.FC,
   width: 1080, height: 1080, fps: 30, durationInFrames: 150},
  {slug: 'text/circle-marker', title: "Circle Marker", component: CircleMarker as React.FC,
   width: 1920, height: 1080, fps: 30, durationInFrames: 120},
  {slug: 'text/crossed-off', title: "Crossed Off", component: CrossedOffText as React.FC,
   width: 1920, height: 1080, fps: 30, durationInFrames: 120},
  {slug: 'text/spinning-text-wheel', title: "Spinning Text Wheel", component: SpinningTextWheel as React.FC,
   width: 1920, height: 1080, fps: 30, durationInFrames: 120},
  {slug: 'storytelling/on-screen-messages', title: "On Screen Messages", component: OnScreenMessages as React.FC,
   width: 1920, height: 1080, fps: 30, durationInFrames: 162},
  {slug: 'storytelling/polaroid-pictures', title: "Polaroid Pictures", component: PolaroidPictures as React.FC,
   width: 1920, height: 1080, fps: 30, durationInFrames: 150},
  {slug: 'text/news-article-highlight', title: "News Article Highlight", component: NewsArticleHighlight as React.FC,
   width: 1920, height: 1080, fps: 30, durationInFrames: 150},
  {slug: 'text/strike-through', title: "Strike Through", component: StrikeThroughText as React.FC,
   width: 1920, height: 1080, fps: 30, durationInFrames: 120},
  {slug: 'text/text-marker', title: "Text Marker", component: TextMarker as React.FC,
   width: 1920, height: 1080, fps: 30, durationInFrames: 120},
  {slug: 'captions/moving-pill-captions', title: "Moving Pill Captions", component: MovingPillCaptions as React.FC,
   width: 1920, height: 1080, fps: 30, durationInFrames: 210},
  {slug: 'captions/popping-word-captions', title: "Popping Word Captions", component: PoppingWordCaptions as React.FC,
   width: 1920, height: 1080, fps: 30, durationInFrames: 210},
  {slug: 'captions/word-highlight-captions', title: "Word Highlight Captions", component: WordHighlightCaptions as React.FC,
   width: 1920, height: 1080, fps: 30, durationInFrames: 210},
];
