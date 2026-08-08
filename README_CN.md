# Content Studio

[English](README.md) | [简体中文](README_CN.md)

Content Studio 是一个面向 Codex 的公共内容生产插件，包含 21 个可组合的 Skill，覆盖选题研究、素材搜集、博客写作、社交卡片、中文配音、音乐、3D 与视频制作。

它强调三件事：

- 重要结论有来源，研究信号和事实证据分开；
- 生产过程可重复，脚本、配置和输出位置有统一约定；
- 发布与私人配置保持隔离，公共插件不登录账号、不自动发布，也不内置个人音色、私有数据源或凭据。

当前版本为 `0.2.0`，优先支持 macOS。

## 快速开始

### 1. 获取仓库并安装插件

```bash
git clone https://github.com/aihes/content-studio.git
cd content-studio

codex plugin marketplace add "$PWD"
codex plugin add content-studio@content-studio-local
```

安装完成后，新建一个 Codex 任务，让 Skill 列表重新加载。

### 2. 检查本机环境

以下命令都在仓库根目录运行：

```bash
./plugins/content-studio/bin/content-studio doctor --json
```

也可以只检查某个 Skill：

```bash
./plugins/content-studio/bin/content-studio doctor \
  --json \
  --skill content-prod-img-social-card-maker
```

`doctor` 是只读检查，不会安装软件，也不会读取或打印凭据内容。它会检查 Python、Node、Playwright、Chromium、ffmpeg、ffprobe、yt-dlp、Rhubarb、字体、配置文件是否存在，以及输出目录是否可写。

### 3. 显式安装隔离运行时

插件不会在使用 Skill 时偷偷安装依赖。根据需要选择 profile：

```bash
# 基础 Python 运行时
./plugins/content-studio/bin/content-studio setup --profile minimal

# 增加 Playwright、Chromium 和媒体处理依赖
./plugins/content-studio/bin/content-studio setup --profile media

# 安装当前版本提供的完整运行时
./plugins/content-studio/bin/content-studio setup --profile all
```

运行时安装到：

```text
~/.local/share/content-studio/0.2.0/
```

`setup` 不会调用 Homebrew 或 `sudo`。ffmpeg、ffprobe、yt-dlp、Rhubarb 等系统程序仍需由用户自行安装，并通过 `PATH` 被发现。

## 在 Codex 中怎么用

通常直接描述目标即可，Codex 会根据 Skill 描述自动选择工作流。例如：

```text
帮我扫描最近一周值得写的 AI Agent 选题，给出来源、评分和推荐角度。
```

```text
把这篇文章做成一组 3:4 的中文社交卡片，先规划内容，再渲染并检查排版。
```

```text
把这个技术概念做成 60 秒的白板解释视频，先给脚本和镜头计划，不要直接调用付费 API。
```

需要强制指定 Skill 时，可以使用完整插件名称：

```text
请使用 $content-studio:content-idea-topic-discovery 分析这个选题。
```

```text
请使用 $content-studio:content-prod-video-remotion-lottie-video 初始化一个可重复渲染的视频项目。
```

## 21 个公共 Skill

### 素材与输入

| Skill | 用途 |
| --- | --- |
| `content-asset-img-image-styles` | 查询图片风格、视觉方向和提示词模板。 |
| `content-asset-search-media-assets` | 搜索并筛选有来源和许可证信息的图片、视频、音频与 GIF。 |
| `content-asset-video-video-highlight-skill` | 分析长视频、生成高光计划、裁剪片段并制作回顾页面。 |
| `content-asset-x-toolkit` | 只读研究公开 X 内容，检查或下载有权使用的媒体。 |
| `content-asset-youtube-toolkit` | 搜索 YouTube、读取元数据、下载获授权素材和提取音频。 |

### 选题与观点

| Skill | 用途 |
| --- | --- |
| `content-idea-living-minds-council` | 基于来源组织多视角分析，帮助判断选题和叙事角度。 |
| `content-idea-topic-discovery` | 从公开来源和用户授权来源中发现、验证并排序内容选题。 |

### 内容生产

| Skill | 用途 |
| --- | --- |
| `content-prod-blog-content-creator` | 从证据研究、提纲到 Markdown 文章交付。 |
| `content-prod-img-ian-xiaohei-illustrations` | 为中文文章制作统一风格的正文插图。 |
| `content-prod-img-social-card-maker` | 将文章或脚本重组为社交卡片，完成 HTML 渲染和视觉 QA。 |
| `content-prod-model3d-seed3d-model-generation` | 从图片生成和整理静态 PBR 3D 资产。 |
| `content-prod-music-doubao-music-generation` | 通过用户配置的豆包音乐服务生成歌曲或视频 BGM。 |
| `content-prod-video-create-robot-circle-presenter` | 创建通用的圆形机器人讲解角色并生成口型时间线。 |
| `content-prod-video-gamified-tutorial-video` | 把知识映射成关卡、角色、敌人和反馈机制，制作游戏化教程。 |
| `content-prod-video-high-quality-ai-short-video` | 编排有证据、有质量门禁的 AI/Agent 短视频生产流程。 |
| `content-prod-video-remotion-lottie-video` | 用 Remotion、Lottie 和确定性时间线制作代码驱动视频。 |
| `content-prod-video-retro-pixel-explainer-video` | 制作复古像素风知识解释视频。 |
| `content-prod-video-seedance-video-generation` | 通过用户配置的 Seedance 服务生成短视频镜头。 |
| `content-prod-video-shape-morph-animation` | 制作封闭图形、文字轮廓之间的形变动画。 |
| `content-prod-video-whiteboard-explainer-video` | 制作白板式知识、产品和流程解释视频。 |
| `content-prod-voice-doubao-tts-generation` | 使用官方或用户有权使用的豆包音色生成中文旁白并做母带处理。 |

## 21-Skill 自说明案例库

仓库内置一套围绕同一主题的 21-Skill 案例库：“一个插件如何完成从选题到成片”。它不是只列示例提示词，而是给每个 Skill 留下真实终态：输入、脱敏命令、输出、哈希、Provider 调用次数、媒体探测和 QA。

- [查看 Git 中的脱敏摘要与 WebP 预览](docs/cases/content-studio-self-demo/README.md)
- 完整本地 HTML 报告：`outputs/content-studio/casebook/content-studio-self-demo-20260808/report/index.html`
- 完整本地结果索引：`outputs/content-studio/casebook/content-studio-self-demo-20260808/manifest.json`

2026-08-08 参考运行的 21 个案例均为终态 `pass`。TTS、音乐、Seed3D、Seedance 各只提交一次；全程不登录账号、不发布内容。完整媒体和 Provider 原始运行文件处于 Git 忽略目录，公开仓库只保留 5 MB 以内的轻量摘要。

## 常见组合工作流

### 选题到博客

1. 用 `content-idea-topic-discovery` 找到有证据的选题。
2. 需要多视角时，用 `content-idea-living-minds-council` 比较不同观点。
3. 用 `content-prod-blog-content-creator` 完成研究、提纲、初稿和校验。
4. 用户明确要求配图时，再使用 Ian 插图 Skill 或 Codex 内置图片生成能力。

### 文章到社交卡片

1. 提供文章、笔记或脚本。
2. 用 `content-prod-img-social-card-maker` 重组信息层级。
3. 渲染 HTML 卡片并检查溢出、字号、底栏冲突和信息密度。
4. 最终 PNG 写入工作区；公共插件不会自动发布到平台。

### 中文解释视频

1. 选择白板、Remotion/Lottie、像素风、游戏化或高质量短视频 Skill。
2. 先确定受众、平台、比例、时长、脚本和镜头职责。
3. 用 `content-prod-voice-doubao-tts-generation` 生成旁白。
4. 按需加入音乐、字幕、素材和动画。
5. 检查代表帧、音视频编码、时长和最终交付清单。

### 长视频切高光

1. 用 Highlight Skill 探测视频和抽样画面。
2. 生成带时间戳和选择理由的剪辑计划。
3. 校验片段不重叠，再执行裁剪。
4. 生成可浏览的回顾页，并保留来源和使用依据。

## Provider 配置

插件不携带任何凭据。Provider 配置统一放在：

```text
~/.config/content-studio/
```

### 一份 `.env` 给所有已使用的 Skill

推荐把完整示例复制成用户级统一配置。它位于 Git 仓库之外，安装、升级或重装插件都不会删除：

```bash
mkdir -p ~/.config/content-studio
cp .env.example ~/.config/content-studio/.env
chmod 600 ~/.config/content-studio/.env
```

然后只填写标记为“已使用”且你确实需要的 Key。统一 runner 会按目标 Skill 的白名单注入变量，例如素材 Skill 只获得素材 Provider Key，不会获得 TTS、音乐、Seedance 或 Seed3D 凭据。

如果旧项目已有 `.env`，可以只迁移名称匹配且目标仍为空的值；脚本不会打印值、不会覆盖目标中的非空值，也不会复制模板未声明的变量：

```bash
python3 scripts/migrate_env_values.py \
  --destination ~/.config/content-studio/.env \
  --source /path/to/old-project/.env \
  --source /path/to/another-project/.env
```

在本仓库开发时，也可以创建已被 Git 忽略的本地配置：

```bash
cp .env.example .env
chmod 600 .env
```

仓库 `.env` 只服务源码开发；全局安装必须使用 `~/.config/content-studio/.env`。不要同时维护两份真实 Key，除非你明确需要本地覆盖。配置优先级为：命令行参数、当前进程环境变量、`CONTENT_STUDIO_ENV_FILE` 指向的文件、仓库 `.env`、Provider 专用文件、用户级统一 `.env`、公共默认值。

| 能力 | 默认配置文件 |
| --- | --- |
| 公共素材搜索 | `media-assets.env` |
| X / 社媒只读研究 | `social-research.env` |
| 豆包 TTS | `volcengine-tts.env` |
| 豆包 AI Music | `volcengine-ai-music.env` |
| Ark Seedance | `seedance.env` |
| ShengSuanYun Seed3D | `shengsuanyun.env` |
| 可选 Lark 选题源 | `lark-groups.json` |

### 素材搜索与社媒研究 Key

公共素材搜索按需配置 Pexels、Pixabay、Coverr、Unsplash、Freesound、GIPHY 等 Provider。社媒研究沿用之前的只读 Provider 配置：

| Provider | 主要变量 | 用途 |
| --- | --- | --- |
| TwitterAPI.io | `TWITTERAPI_IO_API_KEY` | 抓取单条公开 X 内容和执行有上限的 X 搜索。 |
| TikHub | `TIKHUB_API_KEY` | 解析公开的小红书、B站、知乎、微信公众号和 YouTube 链接。 |
| ScrapeCreators | `SCRAPECREATORS_API_KEY` | 搜索 X、TikTok、Instagram、Threads、Pinterest、LinkedIn 等近期公开内容。 |
| Web 搜索 | `BRAVE_API_KEY`、`EXA_API_KEY`、`SERPER_API_KEY` 或 `PARALLEL_API_KEY` 任选一个 | 没有内置 Web Search 时的选题研究补充。 |
| Apify | `APIFY_API_TOKEN` | 旧社媒爬虫的兼容备用，优先使用 ScrapeCreators。 |
| Firecrawl | `FIRECRAWL_API_KEY` | 旧公开网页抓取连接器的兼容配置；当前公共 Skill 不直接调用。 |
| 推理/搜索兼容 | `PERPLEXITY_API_KEY`、`OPENROUTER_API_KEY`、`OPENAI_API_KEY`、`XAI_API_KEY`、`GOOGLE_API_KEY` 等 | 旧 Last30Days 后端变量；当前 Content Studio 使用宿主能力，不绕过宿主调用。 |

把这些变量放在：

```text
~/.config/content-studio/social-research.env
```

这些 Key 只用于公开内容的只读研究，不代表发布授权。公共插件不会因为检测到 Key 就自动调用付费接口，也不会发布、点赞、关注、读取私密内容或绕过验证码。当前 X 媒体下载脚本仍使用 `yt-dlp`；TwitterAPI.io、TikHub 和 ScrapeCreators 同时作为宿主连接器及后续公共只读适配器的稳定配置名。

完整变量清单见 [环境变量示例](.env.example)。每个变量前都标明了用途、对应 Skill，以及“已使用／兼容预留／暂未接入”状态；Provider 的整体边界见 [配置说明](docs/configuration.md)。

可参考仓库中的 [环境变量示例](.env.example)，但不要把真实值复制进仓库。建议将配置文件权限设为 `600`：

```bash
chmod 600 ~/.config/content-studio/*.env
```

配置优先级固定为：

1. 命令行参数；
2. 当前进程环境变量；
3. `CONTENT_STUDIO_ENV_FILE` 显式指定的文件；
4. 仓库根目录 `.env`；
5. Provider 专用配置文件；
6. 用户级统一 `~/.config/content-studio/.env`；
7. 不含个人信息的公共默认值。

真实 Provider 调用可能产生费用。先使用 `--dry-run` 检查参数和输出计划，再决定是否执行。

## 输出目录

所有产物都应写入用户指定目录或当前工作区。通过统一 runner 执行时，默认位置为：

```text
outputs/content-studio/<skill-name>/
```

示例：

```bash
./plugins/content-studio/bin/content-studio run \
  --output-dir ./outputs/content-studio/voice-demo \
  content-prod-voice-doubao-tts-generation \
  synthesize-volcengine-tts.py -- \
  --text "你好，Content Studio" \
  --output ./outputs/content-studio/voice-demo/voice.mp3 \
  --dry-run
```

runner 成功时退出码为 `0` 并输出稳定 JSON；失败时返回非 `0`，错误输出会经过脱敏和长度限制。产物不会写入已安装插件目录。

## 更新、卸载与回滚

### 全局安装到当前 Codex 用户

`codex plugin marketplace add` 和 `codex plugin add` 写入的是当前用户的 Codex 配置，因此安装后可在所有项目的新任务中使用，不需要逐个仓库安装：

```bash
cd /absolute/path/to/content-studio
codex plugin marketplace add "$PWD"
codex plugin add content-studio@content-studio-local
```

本机当前仓库的绝对路径示例：

```bash
codex plugin marketplace add /Users/bytedance/personal-projects/content-studio
codex plugin add content-studio@content-studio-local
```

安装或更新后新建 Codex 任务，让 Skill 列表重新加载。凭据始终保存在 `~/.config/content-studio/.env`，不要写进插件缓存或 `~/.agents/skills`。

更新仓库后重新安装：

```bash
git pull
codex plugin remove content-studio@content-studio-local
codex plugin add content-studio@content-studio-local
```

然后新建 Codex 任务，确认 Skill 列表已刷新。

只卸载插件：

```bash
codex plugin remove content-studio@content-studio-local
```

卸载插件不会删除仓库、`~/.config/content-studio/` 配置或工作区产物。旧版迁移和回滚说明见 [docs/migration-0.2.0.md](docs/migration-0.2.0.md)。

## 开发与验证

仓库是唯一源码。不要直接编辑 `~/.agents/skills` 或 Codex 插件缓存中的安装副本。

提交前运行：

```bash
python3 scripts/audit_public_plugin.py
python3 scripts/smoke_test.py
python3 /path/to/plugin-creator/scripts/validate_plugin.py plugins/content-studio
```

CI 会检查插件 manifest、21 个 Skill、Python/JS/Shell/JSON 语法、敏感数据、相对路径、资产来源、许可证和压缩包体积。默认测试不会登录账号、发布内容或调用付费 API。

更多说明：

- [配置与输出](docs/configuration.md)
- [公共工作流](docs/workflows.md)
- [安全边界](docs/security.md)
- [第三方资产声明](THIRD_PARTY_NOTICES.md)
- [私有扩展边界](docs/private-extension-boundary.md)

## 范围边界

公共插件不包含账号发布、KnowFlow 运维、个人复刻音色、私人机器人身份、品牌预设、私有群 ID、内部接口或用户凭据。未来这些能力应由独立的 `content-studio-private` 扩展引用公共 Skill，而不是复制公共实现。
