import React from 'react';
import {Easing, Img, interpolate, staticFile} from 'remotion';

export type RevealDirection = 'leftRight' | 'topDown';

export type RevealRegion = {
  id: string;
  x: number;
  y: number;
  width: number;
  height: number;
  start: number;
  duration: number;
  direction: RevealDirection;
};

export const clamp01 = (value: number) => Math.max(0, Math.min(1, value));

export const revealProgress = (frame: number, start: number, duration: number) =>
  interpolate(frame, [start, start + duration], [0, 1], {
    easing: Easing.inOut(Easing.cubic),
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

export const RevealedRegion: React.FC<{
  frame: number;
  region: RevealRegion;
  source: string;
  sourceWidth: number;
  sourceHeight: number;
  sourceX?: number;
  sourceY?: number;
}> = ({frame, region, source, sourceWidth, sourceHeight, sourceX = 0, sourceY = 0}) => {
  const progress = revealProgress(frame, region.start, region.duration);
  const visibleWidth = region.direction === 'leftRight' ? region.width * progress : region.width;
  const visibleHeight = region.direction === 'topDown' ? region.height * progress : region.height;

  return (
    <div style={{position: 'absolute', left: region.x, top: region.y, width: visibleWidth, height: visibleHeight, overflow: 'hidden'}}>
      <Img
        src={staticFile(source)}
        style={{position: 'absolute', left: sourceX - region.x, top: sourceY - region.y, width: sourceWidth, height: sourceHeight}}
      />
    </div>
  );
};

export const markerTipForRegion = (frame: number, region: RevealRegion) => {
  const progress = revealProgress(frame, region.start, region.duration);
  if (region.direction === 'topDown') {
    return {x: region.x + region.width * 0.55, y: region.y + region.height * progress};
  }
  return {x: region.x + region.width * progress, y: region.y + region.height * 0.55};
};

export const DEFAULT_HAND_MARKER = {
  source: 'whiteboard-assets/hand-marker.png',
  sourceWidth: 941,
  sourceHeight: 1672,
  tipX: 114,
  tipY: 1098,
} as const;

export const HandMarker: React.FC<{
  tipX: number;
  tipY: number;
  source?: string;
  sourceWidth?: number;
  sourceHeight?: number;
  sourceTipX?: number;
  sourceTipY?: number;
  scale?: number;
  opacity?: number;
  facing?: 'right' | 'left';
}> = ({
  tipX,
  tipY,
  source = DEFAULT_HAND_MARKER.source,
  sourceWidth = DEFAULT_HAND_MARKER.sourceWidth,
  sourceHeight = DEFAULT_HAND_MARKER.sourceHeight,
  sourceTipX = DEFAULT_HAND_MARKER.tipX,
  sourceTipY = DEFAULT_HAND_MARKER.tipY,
  scale = 1,
  opacity = 1,
  facing = 'right',
}) => {
  const mirrored = facing === 'left';
  const effectiveTipX = mirrored ? sourceWidth - sourceTipX : sourceTipX;
  return (
    <div
      style={{
        position: 'absolute',
        left: tipX - effectiveTipX * scale,
        top: tipY - sourceTipY * scale,
        width: sourceWidth * scale,
        height: sourceHeight * scale,
        opacity,
        filter: 'drop-shadow(0 12px 12px rgba(23,32,51,.14))',
      }}
    >
      <Img
        src={staticFile(source)}
        style={{
          width: '100%',
          height: '100%',
          transform: mirrored ? 'scaleX(-1)' : undefined,
        }}
      />
    </div>
  );
};
