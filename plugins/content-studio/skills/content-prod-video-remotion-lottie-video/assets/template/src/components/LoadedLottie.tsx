import React, {useEffect, useState} from 'react';
import {Lottie, LottieAnimationData} from '@remotion/lottie';
import {cancelRender, continueRender, delayRender, staticFile} from 'remotion';

/**
 * 从 public/ 异步加载一份 Lottie JSON 并渲染。
 * 关键：Remotion 服务端逐帧截图，异步资源必须 delayRender() 暂停、拿到后 continueRender() 放行，
 * 否则该帧会在 JSON 没 fetch 回来时被截成空白。
 */
export const LoadedLottie: React.FC<{
  src: string; // 相对 public/ 的路径，如 'minimal.json'
  style?: React.CSSProperties;
  playbackRate?: number;
  loop?: boolean;
}> = ({src, style, playbackRate, loop}) => {
  const [handle] = useState(() => delayRender(`Loading Lottie: ${src}`));
  const [data, setData] = useState<LottieAnimationData | null>(null);

  useEffect(() => {
    fetch(staticFile(src))
      .then((r) => r.json())
      .then((json: LottieAnimationData) => {
        setData(json);
        continueRender(handle);
      })
      .catch((err) => cancelRender(err));
  }, [handle, src]);

  if (!data) return null;
  return <Lottie animationData={data} style={style} playbackRate={playbackRate} loop={loop} />;
};
