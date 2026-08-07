# 分镜模式（取自已验证的演示工程）

> 这些模式可以直接应用到由 `scripts/init_project.sh` 创建的项目。

## 1. 音频驱动时长（核心思路）
场景时长由配音决定，不手算「这句几秒」：
1. 写台词文件（一行一场景）。
2. 跑 `scripts/tts_scenes.py` → 每场景 `public/audio/sceneN.mp3` + `scenes.json`。
3. `scenes.json` 里每场景 `durationInFrames = ceil(seconds * fps) + tail`（tail≈10 帧留白），`from` 自动累加。
4. `Root.tsx` / `RemotionLottieShort.tsx` 直接读 `scenes.json` 拼 `<Sequence from durationInFrames>` + `<Audio>`。

口播与画面天然对齐，改一句台词重跑 TTS 即可重新对齐整条时间线。

## 2. 场景内「相对时间」自适应（避免动画挤在前 2 秒）
长场景里用比例定位，让揭示/淡出跟着场景长度走：
```tsx
const {fps, durationInFrames} = useVideoConfig();
const at = (p: number) => Math.round(p * durationInFrames);
const head = spring({fps, frame: frame - at(0.04)});
const fadeOut = interpolate(frame, [at(0.96), durationInFrames], [1, 0],
  {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
// 逐条揭示：在 [0.14, 0.50] 区间逐行出
const revealed = Math.max(0, Math.min(lines.length,
  Math.floor(((frame - at(0.14)) / (at(0.50) - at(0.14))) * lines.length) + 1));
```

## 3. Ken Burns（图片缓慢放大 + 平移 = 电影感）
`overflow:hidden` 容器里对 `<Img>` 做整段插值变换：
```tsx
const kb   = interpolate(frame, [0, DUR], [1.0, 1.18]);
const panX = interpolate(frame, [0, DUR], [-24, 24]);
const panY = interpolate(frame, [0, DUR], [-12, 12]);
<div style={{width: 880, height: 495, overflow: 'hidden', borderRadius: 24}}>
  <Img src={staticFile('images/x.png')}
       style={{width: 880, height: 495, objectFit: 'cover',
               transform: `scale(${kb}) translate(${panX}px, ${panY}px)`}} />
</div>
```
- 视差：前/后景两层用不同速度移动。
- 弹簧入场：外层 scale 用 `spring`。

## 4. 视频画中画
```tsx
<Video src={staticFile('clips/x.mp4')}
       style={{width: 460, height: 818, objectFit: 'cover'}} muted loop />
```
9:16 卡片 + 红点 `● PiP` 角标。素材可来自 `shengsuanyun-generation`（AI 生）或自渲染成品（meta 玩法）。

## 5. 图层栈（「组合起来」示意）
`flexDirection: column-reverse` 堆 4 条带色条：Text / Lottie / Sequence / AbsoluteFill，逐层 `spring` 入场，配文「图层从下往上叠加」。

## 6. 时间线条（视频结构可视化）
`flexGrow: 帧数` → 每段宽度严格正比于场景时长；再叠一根 `interpolate` 驱动的播放头竖线。

## 7. 实时帧计数器（「帧即状态」的视觉证明）
```tsx
<div style={{fontSize: 220, fontWeight: 800, color: theme.accent2, fontVariantNumeric: 'tabular-nums'}}>
  {frame}
</div>
```
播放时数字一路跳，用画面本身证明「画面 = frame 的函数」。

## 8. 根组件：Sequence 拼时间线 + Audio 混音
```tsx
import {Audio} from '@remotion/media';
import {AbsoluteFill, Sequence, staticFile} from 'remotion';

<AbsoluteFill style={{backgroundColor: theme.bg, fontFamily: theme.font, color: theme.text}}>
  <Sequence from={0} durationInFrames={200}>
    <Audio src={staticFile('audio/scene1.mp3')} />
    <SceneHook />
  </Sequence>
  {/* …其余场景… */}
</AbsoluteFill>
```

## 9. 场景转场（`@remotion/transitions`）
用 `TransitionSeries` 替代裸 `<Sequence>`，相邻场景间插转场（fade/slide/wipe/clock-wipe…）。总帧数 = Σ场景时长 − Σ转场时长。
```tsx
import {TransitionSeries, linearTiming} from '@remotion/transitions'; // 注意是 linearTiming 不是 linear
import {fade} from '@remotion/transitions/fade';

<TransitionSeries>
  <TransitionSeries.Sequence durationInFrames={200}>
    <Audio src={staticFile('audio/scene1.mp3')} /><Subtitle text="…"/><SceneHook/>
  </TransitionSeries.Sequence>
  <TransitionSeries.Transition presentation={fade()} timing={linearTiming({durationInFrames: 14})} />
  <TransitionSeries.Sequence durationInFrames={320}>…</TransitionSeries.Sequence>
</TransitionSeries>
```
> ⚠️ 这个版本的 timing 导出名是 `linearTiming`/`springTiming`（不是 `linear`）。用错会运行报 `linear is not a function`。转场会重叠相邻场景各 ~14 帧；配音的尾帧留白能盖住，几乎听不出重叠。

## 10. 烧录字幕（跟配音逐字揭示）
`<Subtitle text>` 放在每个 `<TransitionSeries.Sequence>` 里，用场景进度按 token 揭示、当前 token 高亮（中文按字、英文按词）：
```tsx
const tokens = text.match(/[一-龥]|[A-Za-z0-9']+|[^\s]/g) || [text];
const shown = Math.min(tokens.length, Math.floor((frame/durationInFrames) * 1.2 * tokens.length) + 1);
// i<shown-1 已读(白)、i==shown-1 当前(强调色)、其余未读(灰)
```
成品组件在演示工程 `src/components/Subtitle.tsx`。

## 11. 动态背景 + 玻璃卡（整体包装）
- `AnimatedBackground`：径向渐变缓慢漂移 + 细网格 + 上浮粒子（确定性，按 frame 推导，**别用 Math.random**）。放场景最底层。
- `GlassCard`：`background: rgba(…,.55); backdropFilter: blur(18px)` + 细边 + 柔影。Remotion 无头 Chromium 支持 backdrop-filter。
- 想全局统一背景：把 `<AnimatedBackground/>` 放在根 AbsoluteFill 第一个子元素（全片常驻），各场景背景改透明。

## 12. 用代码画 AI 结构图（招牌，纯 SVG）
神经网络：节点 = `<circle>`，边 = `<line>`，按 layer 索引算坐标；「激活波」= `front = (frame % loop)/(loop-1) * (层数-1+.6)`，`front >= layerIdx` 时该层节点点亮、边高亮。循环播放，永远在动。
训练 loss 曲线：`loss = exp(-3.2*t)*(1-0.05*sin(12t))`，按 `progress = interpolate(frame,[0,D*0.8],[0,1])` 从左到右画出 `<path>` + 末端移动点。
成品组件：`NeuralNet.tsx`（`<NeuralNet frame={frame}/>`）、`LossChart.tsx`（`<LossChart frame durationInFrames/>`）。同套路可画 Transformer 注意力、训练循环、嵌入聚类、前后对比滑块。

## 13. BGM 床（豆包音乐生成 → `<Audio>` 低音量）
- 生成：委派 `$content-prod-music-doubao-music-generation`（`volcengine-ai-music.py create-bgm --text "…" --duration 75 --poll --download`），落 `public/bgm/`。
- 挂载：根 AbsoluteFill 里放一个**不在 Sequence 内**的 `<Audio src={staticFile('bgm/…wav')} volume={0.12} loop />`，全片低音量垫底；Remotion 自动把它和各场景配音混成一条音轨。volume 0.1-0.15 不压旁白。

## 14. PixiJS 粒子 / 光效 / 数据流
- 适合：背景粒子、节点连线、能量波、数据雨、sprite burst、游戏式 UI 动效。
- 轻量：作为 Remotion 内的 `<PixiEffect frame={frame} />` 组件，状态完全由 frame 推导。
- 重量级：先用 PixiJS 单独渲染为透明 WebM/MP4，再作为 `<Video src={staticFile('clips/pixi-effect.webm')} muted />` 合成。
- 原则：PixiJS 做“动效质感”，Remotion/React 做准确文字、字幕、图表和排版。
- 关键坑：PixiJS ticker 是实时循环，Remotion 是逐帧渲染；最终成片要以 `useCurrentFrame()` 驱动，不要靠实时 ticker 推进。

## 分镜设计建议
- 竖屏（9:16）字号要大（标题 88-104，正文 36-44），padding≈80。
- 每场景一个核心知识点；用编号 `01/02/03` + 大标题统一定调。
- 深色主题 + 1-2 个强调色，高对比；代码卡用等宽字体 + 语法着色。
- 每场景头尾留 fadeOut（最后 ~12 帧）做自然转场。
