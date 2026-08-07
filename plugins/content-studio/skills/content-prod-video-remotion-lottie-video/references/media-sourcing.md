# 素材从哪来（委派给姊妹 skill，勿重复造轮子）

> 总则：所有素材落到工程 `public/`，用 `staticFile()` 取地址。AI 生视频**通常无音轨**，配音、字幕、学习卡、图表和片尾一律本地合成。各 skill 的 env 文件 mode 600，勿打印/提交/写进日志。

## 0. 素材策略（继承 English Word Theater）

先写素材 brief，再生成或查找素材：

```text
Video goal:
Audience:
Format / duration:
Scene list:
Visual style:
Characters / objects:
Need Lottie:
Need PixiJS effect:
Need image:
Need video B-roll:
Need TTS:
Forbidden in generated media:
```

规则：

- 优先 picture-only 视觉素材：不要让 AI 视频生成可读文字、字幕、logo、水印或音频。
- 文字、字幕、学习卡、代码卡、时间线条、片尾 CTA 都在 Remotion 本地画。
- 社交/学习短视频可继承 English Word Theater 的视觉选择：轻松教学优先可爱动物或风格化角色；真实商业/访谈/演示才用虚构真人角色。
- 角色要在 prompt 开头写清楚，并在约束里重复：`keep the same character, no face drift, no readable text, no subtitles, no logo`。
- 先用 5s、720p draft 验证画面是否可用，再决定是否花钱生成高规格素材。
- 付费生成素材不要为了字幕、音频、结尾长度、卡片文字而重做；这些都在 Remotion/ffmpeg 里修。
- 下载 provider 结果到本地后再用，分享前扫描 `authorization|bearer|api_key|signed`。

## 1. Lottie 动画 JSON
- **手写（最可控、离线）**：见 `assets/lottie/{minimal,loading,pop}.json`。最小合法结构 = layer(`ty:4` 形状层) + `shapes`(group: 椭圆 `el` / 圆角矩形 `rc` + 填充 `fl` + 变换 `tr`) + `ks`(transform，带关键帧 `a:1`)。RGB 是 `[r,g,b,a]` 归一化到 0–1。
- **LottieFiles**：lottiefiles.com → Download → Lottie JSON → `public/`（注意 license）。
- **After Effects + Bodymovin** 插件导出（最专业，复杂角色动画）。
- 渲染：`<LoadedLottie src="x.json" loop />`（template 已封装 `delayRender`）。

## 1.5 PixiJS 程序化动效
- 用途：粒子、光束、能量流、数据雨、流体噪声、sprite burst、游戏式 HUD、鼠标轨迹、2D WebGL 背景。
- 轻量效果：在 Remotion 组件里初始化 PixiJS，用 `useCurrentFrame()` 驱动状态，手动 `renderer.render(stage)`。
- 重型效果：先独立预渲染成 `public/clips/effect-*.webm` 或 `public/clips/effect-*.mp4`，再 `<Video muted loop />` 合成。
- 文字边界：PixiJS 只做视觉效果；标题、字幕、代码、来源和 CTA 仍用 Remotion/React 绘制，保证中文和排版准确。
- 具体模式见 `references/pixijs-effects.md`。

## 2. 配音（豆包 TTS）→ 委派 `$content-prod-voice-doubao-tts-generation`
- 公共默认：官方音色 `zh_female_xiaohe_uranus_bigtts`，资源 `seed-tts-2.0`，模型 `seed-tts-2.0-standard`。
- 自定义或复刻音色只能放在用户自己的配置中，并确保拥有使用授权。
- **单条**：
  ```bash
  <plugin-root>/bin/content-studio run \
    content-prod-voice-doubao-tts-generation synthesize-volcengine-tts.py -- \
    --text "先说 Lottie。它就是动画版的 JSON。" \
    --output public/audio/scene2.mp3 \
    --api-version v3-sse \
    --resource-id seed-tts-2.0 \
    --voice zh_female_xiaohe_uranus_bigtts \
    --model seed-tts-2.0-standard \
    --context-text "用自然、清晰、克制的中文视频讲解语气来说" \
    --speed 1.0 \
    --sample-rate 44100 \
    --format mp3
  ```
- **批量 + 算分镜**：本 skill 的 `scripts/tts_scenes.py`（逐行调上面脚本 + `ffprobe` 量时长 → `scenes.json`）。
- 速度：`0.92-0.96` 稳重商业旁白；`0.98-1.04` 口播短片；`1.08+` 活力（易赶）。
- 凭据：`~/.config/content-studio/volcengine-tts.env`。命令行参数优先于进程环境和配置文件。

## 3. 配图（文生图 / 改图）→ 委派 Codex 内置 `imagegen`
- 默认用 Codex 内置 `imagegen` 生成或编辑 bitmap 视觉资产：照片、概念图、封面、产品图、透明背景 cutout、纹理、插画。
- 不依赖本插件中已移除的旧 `imagegen`、Gemini 或 Poe Skill 副本。用户明确指定其他已安装 Provider 时，才使用其独立能力。
- prompt 要尽量详细丰富：主体、风格、光照、构图、镜头、氛围、禁止项。AI 不擅长准确文字/图表，配图走「氛围图 / 概念图」，可读文字和图表一律本地画。
- 如果需要学习类或社交短视频画面，先决定角色：动物/风格化角色/虚构真人。角色一致性比细节堆砌更重要。
- 让图片动起来：见 `scene-patterns.md` 的 Ken Burns。

## 4. 视频素材（文生视频）→ 委派 `$content-prod-video-seedance-video-generation`
- 先使用短时长、低分辨率、无音频草稿验证镜头，再升级质量。具体模型和请求结构以 Provider 当前官方文档及该 Skill 为准。
  ```json
  {
    "model": "bytedance/doubao-seedance-2-0-fast",
    "content": [{"type": "text", "text": "Cinematic macro: glowing teal particles converge into a luminous film strip in dark space, gentle push-in, warm amber rim light, volumetric haze. No text, no logos, no people."}],
    "generate_audio": false,
    "resolution": "720p",
    "ratio": "9:16",
    "duration": 5,
    "watermark": false
  }
  ```
- **失败排查**：任务失败时查看本地脱敏状态摘要；不要把完整 Provider 响应复制到公开日志或问题单。
- 产物下载到 `public/clips/`，保留来源、模型和生成参数摘要。
- **成本护栏**：先 5s 480p/720p draft 验证，锁定分镜后再上 1080p / Veo / Sora。Wan2.2-s2v（说话人像）很贵，按需。
- 嵌入：`<Video src={staticFile('clips/x.mp4')} muted loop />`。

## 5. 已有素材 / B-roll 查找

优先顺序：

1. 已有本地素材：项目 `assets/`、Vault 输出目录、历史批次、下载过的 provider 结果。
2. 公开可用素材：必须确认 license；只取无水印、可商用或允许当前用途的素材。
3. LottieFiles：下载 Lottie JSON，保留来源和 license 备注。
4. 新生成 AI 素材：仅在现有素材不能表达分镜时使用。

命名建议：

```text
public/images/scene01-hero.png
public/clips/scene03-particles.mp4
public/lottie/loading.json
public/audio/scene01.mp3
public/bgm/soft-tech-bed.wav
```

素材落地后先做一次快速检查：

```bash
ffprobe -hide_banner -v error -show_entries stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels -of json public/clips/scene03-particles.mp4
```

## 隐私 / 凭据
- 各 env 文件保持 mode 600；脚本调用时用 `--env-file` 或 `SSY_API_KEY` 环境变量传入。
- 日志只留请求/响应 payload，**不留 `Authorization` 头**；分享前 `grep -ri "authorization\|bearer\|api_key"` 扫一遍。
- signed result URL 有时效（通常 24h），下载到本地后即可，不必长期依赖。
