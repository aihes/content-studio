# Remotion + @remotion/lottie API 速查

> 验证版本（2026-06）：`remotion` 与所有 `@remotion/*` = **4.0.484**（锁步发版，必须同版本），`lottie-web` 5.13.0，React 18.3.1。版本不一致会运行报错。

## 时间与配置
- `useCurrentFrame()` — 当前帧号；在 `<Sequence>` 内是**相对帧**（从 0 重算）。
- `useVideoConfig()` — `{fps, durationInFrames, width, height}`。

## 动画
- `interpolate(frame, [a,b], [c,d], {extrapolateLeft:'clamp', extrapolateRight:'clamp'})` — 线性映射，配 clamp 防溢出。做淡入淡出、进度条。
- `spring({fps, frame, config:{damping, stiffness, mass}})` — 物理弹簧，返回 0→1，自带自然缓动。`frame: frame - 10` 表示延迟 10 帧起跳。做弹入、上移。

## 布局与时序
- `<AbsoluteFill style={...}>` — 绝对定位填满整屏，常作场景根；可叠多层。
- `<Sequence from={N} durationInFrames={M}>` — 把子组件限定在时间线 `[N, N+M)`；**内部 `useCurrentFrame()` 从 0 重算**，所以场景只关心自己的相对时间。
- `<Series>` + `<Series.Sequence durationInFrames={M}>` — 一段接一段，免手算 `from`。

## 媒体组件（都自动 `delayRender`，等资源加载完再截图）
- `<Img src={staticFile('images/x.png')} style={{width,height,objectFit:'cover'}} />`
- `<Video src={staticFile('clips/x.mp4')} startFrom={F} endAt={F} playbackRate={2} loop muted />`
- `<Audio src={staticFile('audio/x.mp3')} />` — 从 `@remotion/media` 导入；挂在 `<Sequence>` 里，渲染时自动把所有音轨混音写进 MP4，无需 ffmpeg 后期。

## staticFile / 异步资源
- `staticFile('path')` — 取 `public/` 下资源，返回运行时 URL。
- 异步资源（fetch JSON、动态图）必须：`const [handle] = useState(()=>delayRender('msg'))` → 资源就绪后 `continueRender(handle)` → 失败 `cancelRender(err)`。否则该帧截成空白。`<Img>/<Video>/<Audio>` 内部已自动处理，只有手写 `fetch` 才需要。

## Lottie（`@remotion/lottie`）
- `<Lottie animationData={data} playbackRate={1} direction={1} loop style={...} />` — `animationData` 必须是 `LottieAnimationData` **对象**（不是 URL 字符串）。
- 取 data 两种方式：
  1. 静态 import：`import data from './a.json'`（tsconfig 需 `resolveJsonModule:true`）。
  2. `public/` + `fetch(staticFile('a.json')).then(r=>r.json())`，配 `delayRender/continueRender`。
- 已封装可复用组件：`LoadedLottie`（见 `assets/template/src/components/LoadedLottie.tsx`）。

## PixiJS（可选）
- 安装：`npm i pixi.js`，只在需要程序化粒子/光效/2D WebGL 场景时加入。
- PixiJS v8 初始化是异步两步：`const app = new Application(); await app.init({...})`。
- Remotion 成片要确定性：用 `useCurrentFrame()` 计算每一帧的 Pixi 状态，然后手动 `app.renderer.render(app.stage)`；不要让 `app.ticker` 自己跑最终动画时间。
- 轻量效果可直接嵌入 Remotion；重型 WebGL 效果建议先预渲染为 clip 再合成。
- 详细模式见 `references/pixijs-effects.md`。

## 渲染
- `npx remotion compositions src/index.ts` — 列出 Composition + 类型检查 + 打包。
- `npx remotion render src/index.ts <compId> out.mp4 --codec=h264`
- 单帧出图：`npx remotion still src/index.ts <compId> out.png --frame=N`
- `--codec`：`h264`（最通用）/ `h265` / `vp8` / `vp9`(WebM) / `gif` / `prores`。透明视频用 `--codec=vp8 --pixel-format=yuva420p`。
- 首次渲染会自动下载无头 Chromium（约 90MB，联网）。
- 服务端批量：`@remotion/renderer` 的 `bundle / selectComposition / renderMedia`；云端并发 `@remotion/lambda`。

## 常见坑
- `remotion` 与 `@remotion/*` 版本不一致 → 运行报错；一起 `npm i ...@latest` 让它们同版。
- 忘 `delayRender` → 异步资源那帧空白/闪烁。
- `<Lottie>` 只吃 `animationData` 对象，不接受 URL。
- AE expression 支持有限，复杂动画可能闪烁，先在 LottieFiles 播放器验证。
- PixiJS 初始化/素材加载没接 `delayRender` → 首帧可能空白；重型 PixiJS 场景在 headless Chromium 里卡顿时先预渲染成 clip。
- 中文渲染：用 `@remotion/google-fonts` / `loadFont()` 显式加载字体，否则方块。
