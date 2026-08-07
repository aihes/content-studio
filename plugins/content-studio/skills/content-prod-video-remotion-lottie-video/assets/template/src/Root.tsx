import React from 'react';
import {Composition} from 'remotion';
import {MyVideo} from './Video';

// 一个 Composition = 一段视频的定义（尺寸、帧率、总帧数、根组件）
// 改这里就能改画幅/时长：9:16 竖屏用 1080x1920，16:9 横屏用 1920x1080
export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="MyVideo"
      component={MyVideo}
      durationInFrames={300} // 10s @ 30fps
      fps={30}
      width={1080}
      height={1920}
    />
  );
};
