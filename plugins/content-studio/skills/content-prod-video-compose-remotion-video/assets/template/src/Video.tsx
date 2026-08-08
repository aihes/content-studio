import React from 'react';
import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {LoadedLottie} from './components/LoadedLottie';
import {theme} from './theme';

/**
 * 最小可跑示例：一段居中 Lottie + spring 弹入标题 + 实时帧计数器。
 * 演示核心循环：useCurrentFrame() 驱动一切，spring/interpolate 做动画，LoadedLottie 载入 JSON。
 * 跑通后，参照 references/scene-patterns.md 把它拆成多个 <Sequence> 分镜。
 */
export const MyVideo: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();

  const lottieIn = spring({fps, frame, config: {damping: 11}});
  const titleIn = spring({fps, frame: frame - 10, config: {damping: 13}});
  const fadeOut = interpolate(frame, [durationInFrames - 12, durationInFrames], [1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  return (
    <AbsoluteFill
      style={{
        background: `radial-gradient(120% 80% at 50% 30%, ${theme.bg2} 0%, ${theme.bg} 60%)`,
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'center',
        alignItems: 'center',
        color: theme.text,
        fontFamily: theme.font,
        opacity: fadeOut,
      }}
    >
      <div style={{transform: `scale(${lottieIn})`, marginBottom: 60}}>
        <LoadedLottie src="minimal.json" style={{width: 320, height: 320}} loop />
      </div>
      <div
        style={{
          fontSize: 96,
          fontWeight: 800,
          opacity: titleIn,
          transform: `translateY(${(1 - titleIn) * 40}px)`,
        }}
      >
        Hello, <span style={{color: theme.accent}}>Remotion</span>
      </div>
      <div style={{marginTop: 24, fontSize: 36, color: theme.muted, fontFamily: theme.mono}}>
        frame = {frame}
      </div>
    </AbsoluteFill>
  );
};
