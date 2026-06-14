---
name: image-styles
description: "图片风格参考指南 - 提供各类图片生成的风格提示词模板和最佳实践。与 gemini-image-gen 或 poe-image-gen 配合使用。触发短语：'图片风格'、'风格参考'、'什么风格'、'prompts 模板'。"
---

# 图片风格参考指南

这是图片生成的**风格提示词参考库**，提供各类场景的风格模板。

**使用方式：** 选择合适的风格，复制提示词模板，配合 `gemini-image-gen` 或 `poe-image-gen` 使用。

> **重要：面向华人用户，所有图片中的文字内容必须使用中文。**
>
> 提示词请使用中文描述，确保生成的图片包含中文标注。

---

## 风格速查表

### 通用视觉风格

| 风格 | 适合场景 | 文件 |
|------|----------|------|
| 教育插画 | 技术概念、教程、知识分享 | `educational-illustration.json` |
| PPT 演示 | 业务汇报、数据可视化 | `presentation-slide.json` |
| 3D 产品渲染 | 产品展示、商业广告 | `3d-product.json` |
| 科技未来 | 科技产品、创新概念 | `tech-futuristic.json` |
| 水彩插画 | 文艺内容、书籍封面 | `watercolor-illustration.json` |
| 极简扁平 | UI 设计、图标、信息图 | `minimal-flat.json` |
| 赛博朋克 | 游戏、科幻内容 | `cyberpunk.json` |
| 手绘素描 | 概念草图、设计稿 | `sketch-handdrawn.json` |

### 内容创作三件套

| 风格 | 用途 | 尺寸 |
|------|------|------|
| 文章封面图 | 博客/公众号主图 | 16:9 / 2:3 |
| 金句卡片 | 社媒传播、朋友圈 | 1:1 / 4:5 |
| 知识总结图 | 框架可视化、长图 | 9:16 / 2:3 |

### 个人品牌风格

| 风格 | 特点 | 适合内容 |
|------|------|----------|
| Notion 风格 | 黑白灰+强调色，永不过时 | 技术/方法论 |
| 渐变卡片 | 紫蓝/橙粉渐变，视觉吸引 | 小红书/社媒 |
| 手绘暖风 | 暖色调手绘，有温度 | 个人品牌/故事 |

### 小红书插画风格

| 风格 | 用途 | 文件 |
|------|------|------|
| Q版连环画 | 痛点故事、产品教育、强记忆点 | `xhs-comic-q-cute.json` |
| 手绘笔记风 | AI 学习、求职经验、方法论 | `xhs-warm-doodle-note.json` |
| 3D软萌吉祥物 | 产品功能、工具演示、品牌记忆 | `xhs-soft-3d-mascot.json` |
| 白板解释风 | 框架、流程、清单、英语结构 | `xhs-whiteboard-explainer.json` |
| 扁平职业插画 | 职场、留学生求职、SaaS 产品 | `xhs-flat-editorial.json` |
| 渐变科技海报 | AI 趋势、工具合集、强 hook 封面 | `xhs-gradient-tech-poster.json` |

小红书插画默认不在图片里生成中文标题。先生成无文字主视觉，再用卡片渲染工具后期叠加准确中文、页码、CTA 和披露信息。

默认主体优先使用原创小猫吉祥物：圆润、聪明、表情清楚，适合学习、求职、效率和产品场景。只有当内容更适合其他隐喻时，再切换为小熊、兔子、猫头鹰、迷你机器人、云朵助手、PDF 文档拟人、手机链接卡片、HR 与简历页、动物小剧场等。动物/吉祥物必须是原创形象，不要模仿已有 IP。

---

## 快速使用

### 1. 选择风格

查看 `themes/` 目录下的 JSON 文件，或直接参考下方风格说明。

### 2. 复制提示词模板

每种风格都有 `prefix`（前缀）和 `suffix`（后缀），组合成完整提示词：

```
[prefix] + [你的主题] + [suffix]
```

### 3. 生成图片

使用其他图片生成 skill：

```
/gemini-image-gen "Educational illustration: How DNS works. Warm colors, clean composition"
```

---

## 风格详解

### 教育插画 (Educational Illustration)

**用途：** 将复杂概念转化为易懂的视觉故事

**提示词模板：**
```
Educational illustration in friendly, approachable style: [主题]
Clear visual storytelling, warm colors, simple and easy to understand,
professional but friendly cartoon style, clean composition, concept-focused
```

**适合：**
- 技术概念可视化（区块链、神经网络、云计算）
- 学习教程配图
- 知识分享内容
- 儿童教育材料

**技巧：** 使用类比和隐喻，如 "CPU 像大脑，RAM 像工作台"

---

### PPT 演示 (Presentation Slide)

**用途：** 专业商务演示的视觉风格

**提示词模板：**
```
Professional presentation slide design with clean modern aesthetic: [主题]
High contrast colors, clear visual hierarchy, minimal clutter,
plenty of white space for text overlay, corporate professional style
```

**适合：**
- 业务汇报、业绩报告
- 数据可视化、仪表板
- 项目时间线、架构图
- 商业计划书

**配色方案：**
- 企业蓝：深蓝 + 浅蓝 + 白色
- 商务灰：深灰 + 中灰 + 白色
- 科技风：蓝色 + 橙色 + 白色

---

### 3D 产品渲染 (3D Product Render)

**用途：** 产品展示、商业广告

**提示词模板：**
```
Professional product photography, 3D render: [产品描述]
Studio lighting, clean white background, soft shadows,
premium quality, commercial advertising style, photorealistic
```

**适合：**
- 产品展示图
- 电商主图
- 广告素材
- 包装设计预览

**技巧：** 指定材质（金属、玻璃、塑料）和光照方向

---

### 科技未来 (Tech Futuristic)

**用途：** 科技产品、创新概念展示

**提示词模板：**
```
Futuristic technology visualization: [主题]
Holographic elements, neon accents, clean lines,
advanced technology aesthetic, blue and cyan color scheme,
dark background with glowing elements
```

**适合：**
- AI/科技产品介绍
- 创新概念展示
- 科技博客配图
- 产品发布会素材

---

### 水彩插画 (Watercolor Illustration)

**用途：** 文艺内容、书籍封面、情感表达

**提示词模板：**
```
Beautiful watercolor illustration: [主题]
Soft flowing colors, artistic brushstrokes, dreamy atmosphere,
delicate details, traditional art style, pastel color palette
```

**适合：**
- 文章封面
- 诗歌、文学作品配图
- 节日贺卡
- 情感表达类内容

---

### 极简扁平 (Minimal Flat)

**用途：** UI 设计、图标、信息图

**提示词模板：**
```
Minimal flat design illustration: [主题]
Clean geometric shapes, limited color palette, no gradients,
simple icons, modern UI aesthetic, vector art style
```

**适合：**
- UI/UX 设计素材
- 信息图表
- 图标设计
- 网页插图

---

### 赛博朋克 (Cyberpunk)

**用途：** 游戏、科幻内容、未来城市

**提示词模板：**
```
Cyberpunk style artwork: [主题]
Neon lights, rain-slicked streets, futuristic cityscape,
high tech low life aesthetic, purple and pink color scheme,
dramatic lighting, cinematic atmosphere
```

**适合：**
- 游戏概念图
- 科幻内容配图
- 夜景城市主题
- 未来主义设计

---

### 手绘素描 (Sketch Handdrawn)

**用途：** 概念草图、设计稿、笔记配图

**提示词模板：**
```
Hand-drawn sketch style: [主题]
Pencil or ink drawing, loose lines, artistic roughness,
concept art style, white background, simple shading
```

**适合：**
- 概念草图
- 设计稿
- 笔记配图
- 白板风格插图

---

## 内容创作三件套

### 文章封面图 (Blog Cover)

**用途：** 博客/公众号主图，一眼识别是你的文章

**提示词模板：**
```
Blog article cover image design: [主题]
Gradient background, bold minimalist typography, simple geometric shapes,
clean modern design, professional aesthetic, suitable for blog header
```

**适合：**
- 博客文章头图
- 公众号封面
- Notion 页面封面
- 小红书封面图

**尺寸：** 16:9（博客）/ 2:3（小红书）

---

### 金句卡片 (Quote Card)

**用途：** 文章精华提炼，高传播性

**提示词模板：**
```
Quote card design with minimal aesthetic: [主题]
Clean solid background, space for large typography,
minimal decorative elements, social media ready
```

**适合：**
- 文章金句分享
- 朋友圈传播
- Twitter/X 配图
- 小红书图文

**尺寸：** 1:1（通用）/ 4:5（小红书）

---

### 知识总结图 (Knowledge Summary)

**用途：** 文章核心框架可视化，信息密度高，收藏价值

**提示词模板：**
```
Knowledge summary infographic design: [主题]
Structured layout, connected nodes and lines, clear visual hierarchy,
information architecture, clean geometric shapes, professional infographic
```

**适合：**
- 文章框架总结
- 知识体系可视化
- 方法论流程图
- 读书笔记图解

**尺寸：** 9:16（长图）/ 2:3（海报）

---

## 个人品牌风格

### Notion 风格

**特点：** 黑白灰 + 一个强调色，专业、干净、技术感

**提示词模板：**
```
Notion-style minimal design: [主题]
Black white and gray with one accent color (orange/blue),
clean lines, simple geometric icons, boxes and connectors,
professional minimalist aesthetic
```

**适合：** 技术文章、方法论、系统架构图

**优点：** 永不过时，适合技术/方法论内容

---

### 渐变卡片风格

**特点：** 紫蓝/橙粉渐变，圆角卡片 + 投影，现代活泼

**提示词模板：**
```
Modern gradient card design: [主题]
Purple-blue or orange-pink gradient, rounded corner cards,
soft drop shadows, emoji-style icons, modern vibrant aesthetic
```

**适合：** 小红书封面、产品介绍、技巧分享

**优点：** 视觉吸引力强，适合小红书

---

### 手绘暖风风格

**特点：** 暖色调手绘，亲切有温度

**提示词模板：**
```
Hand-drawn illustration in warm style: [主题]
Warm color palette (orange, yellow, peach), friendly doodle elements,
personal touch, soft lines, approachable atmosphere
```

**适合：** 个人品牌配图、故事性内容、情感类文章

**优点：** 差异化明显，个人特色强

---

## 常用参数组合

### 社交媒体

| 平台 | 比例 | 用途 |
|------|------|------|
| Instagram Post | 1:1 | 方形帖子 |
| Instagram Story | 9:16 | 竖版故事 |
| Twitter/X | 16:9 | 横版推文 |
| 小红书 | 3:4 | 竖版笔记 |

### 文章配图

| 类型 | 比例 | 说明 |
|------|------|------|
| 封面图 | 16:9 | 博客、公众号封面 |
| 内容图 | 4:3 | 文章内插图 |
| 头图 | 21:9 | 宽幅横幅 |

---

## 提示词写作技巧

### 1. 结构化描述

```
[风格] + [主体] + [环境/背景] + [光照] + [氛围] + [技术细节]
```

**示例：**
```
Professional product photography: A sleek silver smartphone
on a marble surface, soft studio lighting from the left,
minimalist composition, shallow depth of field, 4K quality
```

### 2. 使用具体形容词

| 模糊 | 具体 |
|------|------|
| 好看的 | 温暖的、明亮的、柔和的 |
| 现代的 | 极简的、几何的、北欧风 |
| 专业的 | 工作室光照、商业级、广告质量 |

### 3. 指定技术参数

- 光照：`studio lighting` / `natural light` / `golden hour`
- 视角：`top-down view` / `isometric` / `close-up`
- 质量：`4K` / `highly detailed` / `photorealistic`

---

## 添加新风格

在 `themes/` 目录下创建 JSON 文件：

```json
{
  "name": "风格名称",
  "display_name": "显示名称",
  "description": "风格描述",
  "prompt_template": {
    "prefix": "前缀提示词",
    "suffix": "后缀提示词"
  },
  "use_cases": ["场景1", "场景2"],
  "tips": ["技巧1", "技巧2"]
}
```

---

## 与其他 Skill 配合

```bash
# 使用 Gemini 生成（高质量）
/gemini-image-gen "[选择的风格提示词]"

# 使用 POE 生成（支持网络搜索）
/poe-image-gen "[选择的风格提示词]"
```
