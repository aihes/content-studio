import React from 'react';
import {Img, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';

export type RhubarbMouthValue =
  | 'A'
  | 'B'
  | 'C'
  | 'D'
  | 'E'
  | 'F'
  | 'G'
  | 'H'
  | 'X';

export type RhubarbMouthCue = {
  start: number;
  end: number;
  value: RhubarbMouthValue | string;
};

export type RobotMouthAnchor = {
  leftPercent: number;
  topPercent: number;
  width: number;
  height: number;
};

export type RobotCirclePresenterProps = {
  cues: RhubarbMouthCue[];
  startFrame?: number;
  size?: number;
  right?: number;
  bottom?: number;
  avatarSrc?: string;
  mouthAnchor?: Partial<RobotMouthAnchor>;
};

export const ROBOT_MOUTH_PATHS: Record<RhubarbMouthValue, string> = {
  X: 'M30 30 H90',
  A: 'M32 27 H88 M32 33 H88',
  B: 'M28 23 H92 V37 H28 Z',
  C: 'M25 29 Q60 48 95 29 Q60 18 25 29 Z',
  D: 'M29 30 C29 11 91 11 91 30 C91 49 29 49 29 30 Z',
  E: 'M44 14 H76 V46 H44 Z',
  F: 'M48 30 C48 18 72 18 72 30 C72 42 48 42 48 30 Z',
  G: 'M27 22 H93 V38 H27 Z M43 22 V38 M60 22 V38 M77 22 V38',
  H: 'M32 24 H88 V36 H32 Z',
};

const DEFAULT_MOUTH_ANCHOR: RobotMouthAnchor = {
  leftPercent: 53.35,
  topPercent: 60.5,
  width: 84,
  height: 45,
};

export const getRhubarbMouthValue = (
  cues: RhubarbMouthCue[],
  timeInSeconds: number,
): RhubarbMouthValue => {
  if (timeInSeconds < 0) {
    return 'X';
  }

  const value = cues.find(
    (cue) => timeInSeconds >= cue.start && timeInSeconds < cue.end,
  )?.value;

  return value && value in ROBOT_MOUTH_PATHS
    ? (value as RhubarbMouthValue)
    : 'X';
};

export const RobotCirclePresenter: React.FC<RobotCirclePresenterProps> = ({
  cues,
  startFrame = 0,
  size = 304,
  right = 42,
  bottom = 42,
  avatarSrc,
  mouthAnchor,
}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const scale = size / 304;
  const localTime = (frame - startFrame) / fps;
  const mouthValue = getRhubarbMouthValue(cues, localTime);
  const anchor = {...DEFAULT_MOUTH_ANCHOR, ...mouthAnchor};
  const resolvedAvatarSrc =
    avatarSrc ?? staticFile('robot-presenter/robot-base-clean.png');

  return (
    <div
      data-presenter="generic-robot-circle-presenter-v1"
      data-mouth-cue={mouthValue}
      style={{
        position: 'absolute',
        boxSizing: 'border-box',
        right,
        bottom,
        width: size,
        height: size,
        borderRadius: '50%',
        overflow: 'hidden',
        background:
          'radial-gradient(circle at 38% 29%, rgba(180,199,198,0.28) 0%, rgba(82,104,114,0.44) 27%, transparent 54%), linear-gradient(150deg, #40545D 0%, #27373E 42%, #151F24 75%, #0B1115 100%)',
        border: `${5 * scale}px solid #D9E0DC`,
        boxShadow:
          'inset 0 0 0 2px rgba(94,196,190,0.24), inset 0 -36px 48px rgba(0,0,0,0.30), 0 24px 48px rgba(0,0,0,0.48), 0 0 0 2px rgba(77,166,163,0.34)',
      }}
    >
      <div
        aria-hidden="true"
        style={{
          position: 'absolute',
          zIndex: 0,
          inset: -24 * scale,
          background:
            'linear-gradient(116deg, transparent 18%, rgba(236,244,240,0.09) 36%, transparent 55%)',
          rotate: '-5deg',
        }}
      />
      <div
        aria-hidden="true"
        style={{
          position: 'absolute',
          zIndex: 0,
          left: 48 * scale,
          right: 48 * scale,
          bottom: 21 * scale,
          height: 42 * scale,
          borderRadius: '50%',
          background:
            'radial-gradient(ellipse, rgba(0,0,0,0.38), rgba(0,0,0,0.10) 48%, transparent 72%)',
          filter: `blur(${4 * scale}px)`,
        }}
      />
      <div
        style={{
          position: 'absolute',
          zIndex: 1,
          width: 318 * scale,
          height: 318 * scale,
          left: -17 * scale,
          top: -31 * scale,
        }}
      >
        <Img
          src={resolvedAvatarSrc}
          style={{
            position: 'absolute',
            inset: 0,
            width: '100%',
            height: '100%',
            objectFit: 'contain',
            filter: 'drop-shadow(0 10px 12px rgba(0,0,0,0.30))',
          }}
        />
        <svg
          viewBox="0 0 120 60"
          aria-hidden="true"
          style={{
            position: 'absolute',
            left: `${anchor.leftPercent}%`,
            top: `${anchor.topPercent}%`,
            width: anchor.width * scale,
            height: anchor.height * scale,
            translate: '-50% -50%',
            overflow: 'visible',
          }}
        >
          <path
            d={ROBOT_MOUTH_PATHS[mouthValue]}
            fill="none"
            stroke="#63ECF5"
            strokeWidth={6}
            strokeLinecap="square"
            strokeLinejoin="round"
            style={{filter: 'drop-shadow(0 0 5px rgba(80,230,242,0.8))'}}
          />
        </svg>
      </div>
    </div>
  );
};
