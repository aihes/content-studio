---
name: content-asset-x-toolkit
description: "X/Twitter 公开内容研究与媒体下载工具集。用于用户提供公开 x.com/twitter.com 帖子或 Spaces 链接，要求只读查看、提取可验证信息、检查媒体元数据，或在用户有权保存时下载视频/回放音频。公开版不依赖私有 connector，不发布、不互动、不索取原始 Cookie 或令牌。"
---

# X / Twitter Toolkit

先区分任务是“研究公开内容”还是“保存媒体”。两者都保持只读；发布、回复、点赞、关注和账号运维不属于本 Skill。

## 公开内容研究

1. 使用当前环境可用的网页搜索或浏览能力打开用户给出的公开 URL。
2. 记录帖子 URL、作者公开 handle、发布时间、正文要点和可见媒体类型。
3. 把帖子当作线索。涉及产品能力、新闻、数据或技术结论时，继续打开原始公告、论文、仓库或官方文档核实。
4. X 搜索必须有明确关键词、时间窗口和结果上限；不要无限翻页。
5. 页面不可公开访问时，说明边界。不要要求用户粘贴 Cookie、会话令牌、私密帖子或已删除内容。

公开版没有内置账号、私有数据源或内部 connector。若当前环境没有可用的浏览能力，仍可用下面的本地脚本读取 `yt-dlp` 能解析的公开元数据。

## 媒体元数据与下载

先运行只读检查：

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

脚本通过 `PATH` 查找 `yt-dlp`、`ffmpeg` 和 `ffprobe`，不包含固定安装路径。无参数时 runner 把文件写到当前工作区的
`outputs/content-studio/content-asset-x-toolkit/`。

## 认证与网络

- 默认只尝试公开访问，不隐式读取浏览器登录态。
- 只有用户明确授权使用自己的本机浏览器会话时，才传 `--cookies-from-browser chrome`；不要导出或长期保存 Cookie。
- 代理必须由用户显式传 `--proxy URL` 或通过自己的网络环境配置；公开版没有内置代理地址。
- `--dry-run` 只输出脱敏执行计划，不访问 X、不写媒体。
- Provider 或下载器失败时只报告退出码和修复建议，不回显响应正文、Cookie、签名 URL 或请求头。

## 验收

- 元数据结果是稳定 JSON，只保留标题、ID、时长、媒体类型和原始公开 URL等安全字段。
- 下载成功后确认输出文件存在，并用 `ffprobe` 检查格式、时长和流类型。
- 不提交下载媒体、浏览器会话、临时文件或原始 Provider 响应。
- 若来源条款或内容版权不允许保存，只返回链接和研究摘要。
