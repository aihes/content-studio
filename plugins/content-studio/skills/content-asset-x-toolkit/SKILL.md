---
name: content-asset-x-toolkit
description: "X/Twitter 公开内容研究与媒体下载工具集。用于读取公开 x.com/twitter.com 帖子、X Article 或 Spaces，提取可验证正文和互动指标，检查媒体元数据，或在用户有权保存时下载视频/回放音频。单帖抓取依次使用 yt-dlp、已配置的 TwitterAPI.io、再以 Cloudflare Kitesurf 做公开页面兜底；不发布、不互动、不索取原始 Cookie 或令牌。"
---

# X / Twitter Toolkit

先区分任务是“研究公开内容”还是“保存媒体”。两者都保持只读；发布、回复、点赞、关注和账号运维不属于本 Skill。

## 单帖抓取顺序

对公开帖子、X Article 或 Spaces URL，先运行统一入口：

```bash
<plugin-root>/bin/content-studio run \
  content-asset-x-toolkit x_public_fetch.py -- \
  "https://x.com/USER/status/POST_ID"
```

脚本按固定顺序执行：

1. `yt-dlp`：先检查公开媒体和可直接解析的正文元数据。
2. TwitterAPI.io：当 `TWITTERAPI_IO_API_KEY` 已配置且 URL 含帖子 ID 时，调用单帖接口补全正文、作者、时间和互动指标。配置 Key 即表示允许这次只读调用；每个 URL 最多一次、零重试。
3. Cloudflare Kitesurf：仅当前两层仍没有正文时，调用外部 `$browser-kitesurf` Skill 的 `content` Quick Action，以 `domcontentloaded` 渲染公开页面。远程浏览默认允许 60 秒，可用 `--kitesurf-timeout` 调整；Kitesurf 不接收登录 Cookie。

输出是稳定、脱敏的 JSON，包含最终内容、媒体摘要、每层尝试状态和 Provider 调用次数。完整 Provider 响应、Kitesurf HTML、签名媒体 URL 和认证头不会写入输出。

运行 `--dry-run` 可只检查路由、Key 和 Kitesurf 可用性。读取 [references/provider-routing.md](references/provider-routing.md) 了解 Provider 契约、配置和失败边界。

## 公开内容研究

1. 记录帖子 URL、作者公开 handle、发布时间、正文和可见媒体类型。
2. 把帖子当作线索。涉及产品能力、新闻、数据或技术结论时，继续打开原始公告、论文、仓库或官方文档核实。
3. X 搜索必须有明确关键词、时间窗口和结果上限；单帖抓取脚本不负责无限时间线搜索。
4. 页面不可公开访问时，说明边界。不要要求用户粘贴 Cookie、会话令牌、私密帖子或已删除内容。

## 媒体元数据与下载

需要更完整的媒体格式列表时，运行只读检查：

```bash
<plugin-root>/bin/content-studio run \
  content-asset-x-toolkit x_media_download.py -- \
  "https://x.com/USER/status/POST_ID" --metadata-only
```

用户确认有权保存媒体后再下载：

```bash
<plugin-root>/bin/content-studio run \
  --output-dir ./outputs/content-studio/content-asset-x-toolkit \
  content-asset-x-toolkit x_media_download.py -- \
  "https://x.com/USER/status/POST_ID"
```

Spaces 回放使用音频模式：

```bash
<plugin-root>/bin/content-studio run \
  content-asset-x-toolkit x_media_download.py -- \
  "https://x.com/i/spaces/SPACE_ID" --kind space
```

首次使用前显式运行 `content-studio setup --profile media`。runner 会把隔离运行时中锁定的 `yt-dlp` 放在子进程 `PATH` 最前面；`ffmpeg` 和 `ffprobe` 仍从用户 `PATH` 发现。无参数时 runner 把文件写到当前工作区的
`outputs/content-studio/content-asset-x-toolkit/`。

## 认证与网络

- 默认只尝试公开访问，不隐式读取浏览器登录态。
- 只有用户明确授权使用自己的本机浏览器会话时，才传 `--cookies-from-browser chrome`；不要导出或长期保存 Cookie。
- 代理必须由用户显式传 `--proxy URL` 或通过自己的网络环境配置；公开版没有内置代理地址。
- TwitterAPI.io 从 `~/.config/content-studio/social-research.env` 或共享 `.env` 读取 Key；脚本不打印 Key。
- Kitesurf 优先使用 `BROWSER_KITESURF_SKILL_DIR`，否则从当前 Codex 环境的标准外部 Skill 根目录发现；凭据由该 Skill 自己的 `.env` 或进程环境提供。
- `--dry-run` 只输出脱敏执行计划，不访问 X、不写媒体。
- Provider 或下载器失败时只报告退出码和修复建议，不回显响应正文、Cookie、签名 URL 或请求头。

## 验收

- 单帖结果是稳定 JSON，只保留正文、公开作者信息、时间、互动指标、媒体摘要和原始公开 URL 等安全字段。
- 下载成功后确认输出文件存在，并用 `ffprobe` 检查格式、时长和流类型。
- 不提交下载媒体、浏览器会话、临时文件或原始 Provider 响应。
- 若来源条款或内容版权不允许保存，只返回链接和研究摘要。
