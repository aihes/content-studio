# 高质量信息源参考

> 用于 AI News Radar 的权威信息源列表

核心入口优先级：
1. Topfeed：发现一手创作者、RSS/Atom feed 和长期输出源。
2. 用户显式配置且授权的社区或 Lark 群：发现实践问题与近实时线索。
3. 官方/社区/视频/新闻来源：交叉验证事实、热度和差异化空间。

全域 AI 日报还必须按 [full-spectrum-daily-scan.md](full-spectrum-daily-scan.md) 独立覆盖国内热点、国外热点、指定社交媒体和 AI 前沿四条公开信息线。这里的来源表是候选池，不得用一张聚合榜替代四线覆盖。

## 国内公开来源类型

| 类型 | 例子 | 证据用途 |
|------|------|----------|
| 公司/实验室官方 | 模型、产品、研究博客与发布页 | 核实发布日期、规格、可用性；性能数字默认标记为厂商自述 |
| 政府/监管/高校 | 政策原文、会议通知、科研成果页 | 核实政策、活动和机构信息，区分预告与已发生事实 |
| AI/科技媒体 | 原创采访、现场报道、行业数据 | 补充影响和背景；重要事实回到原始文件或受访方核验 |
| 公开开发者社区 | GitHub/Gitee、技术博客、公开论坛 | 观察采用与复现，不能用热度替代技术结论 |

## 指定社交媒体覆盖

全域扫描默认分别检查 Bilibili、Douyin、Xiaohongshu、WeChat Search/Channels、微信公众号、Weibo、Kuaishou、Zhihu、Tencent Video、YouTube、Reddit、Hacker News 和 X。每个平台都要记录 `verified-public`、`verified-provider`、`public-limited`、`login-required`、`paid-fallback-not-authorized`、`unavailable` 或 `no-qualified-signal`，并诚实说明登录墙、索引缺失、时间信息不足等限制。只有公开可核验的标题、账号、日期、URL 和可见互动数据可以进入证据表。国内社媒需要付费兜底时调用 `$content-idea-china-social-radar`，不要在本 Skill 中复制 Provider 实现。

## 深度技术与原理

| 名称 | URL | 作者/机构 | 特点 | 更新频率 |
|------|-----|-----------|------|----------|
| **Lil'Log** | lilianweng.github.io | Lilian Weng (OpenAI) | Agent、RLHF、Transformer 教科书级综述 | 月更 |
| **Interconnects** | interconnects.ai | Nathan Lambert (AI2) | RLHF、对齐、开源模型生态 | 周更 |
| **Karpathy Blog** | karpathy.ai | Andrej Karpathy | 从零手写 LLM，教学式深度文章 | 不定期 |
| **Sebastian Raschka** | sebastianraschka.com | Sebastian Raschka | LLM 训练与微调实战教程 | 周更 |

## AI 工程与实战

| 名称 | URL | 作者/机构 | 特点 | 更新频率 |
|------|-----|-----------|------|----------|
| **Latent Space** | latent.space | Swyx & Alessio | AI 工程师必读，行业趋势，访谈 | 周更 |
| **Simon Willison** | simonwillison.net | Simon Willison | 实用主义，LLM 编程辅助与安全 | 日更 |
| **Chip Huyen** | huyenchip.com | Chip Huyen | MLOps 和生产环境系统设计 | 月更 |
| **Hugging Face Blog** | huggingface.co/blog | HF Team | 开源模型解读与优化技巧 | 周更 |
| **LangChain Blog** | blog.langchain.dev | LangChain Team | Agent 架构、RAG 最佳实践 | 周更 |
| **Anthropic Blog** | anthropic.com/research | Anthropic | Claude 相关研究、安全、对齐 | 周更 |

## RSS/Atom 聚合与创作者目录

| 名称 | URL | 特点 | 使用方式 |
|------|-----|------|----------|
| **Topfeed** | topfeed.xyz | 核心入口；聚合约 166 个 RSS/Atom feeds（2026-06-26 快照），覆盖 AI、coding、design、startup、ceo、writing、product 等标签；适合发现长期稳定输出的个人博客和创作者 | 作为“源头发现”入口，按 tag/关键词筛选 feed，再追踪详情页里的原始文章标题；不要单独作为热点结论，需与 Lark 群、Reddit/HN/YouTube/官方来源交叉验证 |

### Topfeed 代表目录（2026-06-26 快照）

| 标签 | 代表来源 | 使用重点 |
|------|----------|----------|
| `ai` | Ben's Bites、Andrej Karpathy、Cursor、Amp、Maggie Appleton、OpenAI Developers、Anthropic Research | 捕捉 AI 产品、Agent、模型发布和研究源头；输出时保留原始文章标题 |
| `coding` | Simon Willison、Shu Ding、CSS-Tricks、Josh Comeau、阮一峰、Dan Luu | 捕捉工程实践、开发者工具、架构经验和实用教程 |
| `product` | Linear、Vercel Blog、GitHub Blog、Lenny's Newsletter、Zed Blog | 捕捉产品更新、开发者产品策略和工程产品化方向 |
| `startup` | a16z、The Pragmatic Engineer、Naval Ravikant、Andrew Chen、Platformer | 捕捉商业模式、创业、增长和行业结构变化 |
| `ceo` | Paul Graham、Guillermo Rauch、Sam Altman、Dario Amodei、DHH、Reid Hoffman | 捕捉创始人观点、公司战略和行业判断 |
| `design` | Making Software、Poche Explore、Google Design、Luke Wroblewski、Rauno Freiberg | 捕捉产品设计、交互、信息架构和软件审美 |
| `writing` | Derek Sivers、Tim Ferriss、Nadia Asparouhova、Dingyi | 捕捉个人知识管理、写作方法和长期主义表达 |

Topfeed 使用原则：
- Topfeed 是“源头目录”和“优质博客雷达”，不是独立热榜。
- posts 数高说明长期稳定输出，readers 数高说明 Topfeed 内有关注信号。
- feed 详情页里的最新文章标题、发布日期和原文链接要作为 topic 素材外显。
- 如果一个 Topfeed 源头同时被多个独立公共来源或用户授权社区提到，可升级为强候选 topic。

## 可选的用户配置社区信号

公开插件不提供任何群名、Chat ID 或账号 profile。用户把自己有权读取的群配置到
`~/.config/content-studio/lark-groups.json` 后，才可将其作为候选线索源。自动 feed 适合提取重复链接和工具名，人类讨论适合提取争议点和实践问题；两者都不能替代原始来源验证，也不应输出完整聊天记录。

## 顶级研究实验室

| 名称 | URL | 特点 |
|------|-----|------|
| **OpenAI Research** | openai.com/research | GPT 系列、DALL-E、Sora |
| **Anthropic Research** | anthropic.com/research | Claude、Constitutional AI |
| **Google DeepMind** | deepmind.google/discover/blog | Gemini、AlphaFold、强化学习 |
| **Meta AI (FAIR)** | ai.meta.com/blog | Llama、PyTorch、多模态 |

## 宏观视野与商业分析

| 名称 | URL | 作者 | 特点 | 更新频率 |
|------|-----|------|------|----------|
| **Stratechery** | stratechery.com | Ben Thompson | AI 商业模式和竞争格局分析 | 周更 |
| **The Batch** | deeplearning.ai/the-batch | DeepLearning.AI | 客观冷静的进展汇总 | 周三 |
| **Last Week in AI** | lastweekin.ai | Jeremie Harris | 最好的周报，覆盖多维度 | 周更 |
| **a *aligned* (alignment newsletter)** | aligned.substack.com | MiRanda | AI 安全与对齐研究汇总 | 周更 |

## YouTube 高质量频道

| 频道 | URL | 特点 |
|------|-----|------|
| **Andrej Karpathy** | youtube.com/@AndrejKarpathy | LLM 原理教学 |
| **3Blue1Brown** | youtube.com/@3blue1brown | 数学可视化 |
| **Yannic Kilcher** | youtube.com/@YannicKilcher | 论文解读 |
| **AI Coffee Break** | youtube.com/@AICoffeeBreak | 论文速览 |
| **Lex Fridman** | youtube.com/@lexfridman | 深度访谈 |
| **AI Engineer** | youtube.com/@aiDotEngineer | AI Engineer World's Fair、Summit 等大会演讲；Agent、context engineering、evals、memory、retrieval 和生产实践 |

## 高影响力 AI 大会

大会源分成两类：工程与产品大会适合发现能直接转化为视频的实践 topic；学术大会适合发现未来 6–18 个月可能进入产品和工程领域的研究 topic。

### 工程与产品大会

| 大会 | 素材等级 | 官方入口 | 重点方向 | Topic 使用方式 |
|------|----------|----------|----------|----------------|
| **AI Engineer World's Fair / Summit** | **A** | [官网](https://www.ai.engineer/) · [YouTube](https://www.youtube.com/@aiDotEngineer) | Agent、context engineering、evals、memory、retrieval、AI 产品与平台工程 | 当前最贴近 AI Content Studio 的大会源；有大量独立 session 完整视频，优先扫描具体演讲 |
| **NVIDIA GTC** | **A** | [官网与点播](https://www.nvidia.com/gtc/) · [NVIDIA YouTube](https://www.youtube.com/@NVIDIA) | AI 基础设施、训练、推理、physical AI、机器人、加速计算 | Keynote、技术 session、产品演示和采访素材丰富，适合画面驱动选题 |
| **Google I/O** | **A** | [官网与回放](https://io.google/) · [Google for Developers](https://www.youtube.com/@GoogleDevelopers) | Gemini、Android、Chrome、Cloud、开发者工具 | 官方提供 keynote、session、workshop 和产品演示，适合模型能力与产品交互选题 |
| **Microsoft Build** | **A** | [官网](https://build.microsoft.com/) · [Microsoft Developer](https://www.youtube.com/@MicrosoftDeveloper) | Copilot、Azure AI、Windows AI、企业开发平台 | 会后完整 session 较多，适合 Agent 工具链、企业落地和开发者体验选题 |
| **AWS re:Invent** | **A（会后）** | [官网](https://aws.amazon.com/events/reinvent/) · [AWS Events](https://www.youtube.com/@AWSEventsChannel) | 云端 AI 架构、Bedrock、Agent、成本、安全、客户案例 | 大会期间先看 session 目录，会后优先 300–500 level 完整录像和真实客户案例 |
| **Databricks Data + AI Summit** | **A** | [官网](https://www.databricks.com/dataaisummit) · [Databricks YouTube](https://www.youtube.com/@Databricks) | 数据平台、Lakehouse、MLOps、Agent、企业 AI | Keynote、分场演讲、客户案例和演示较完整，适合数据与 AI 工程选题 |
| **GOTO Conferences** | **A** | [官网](https://gotopia.tech/) · [YouTube](https://www.youtube.com/user/GotoConferences) | 软件工程、架构、AI 系统和开发者实践 | 长期积累大量完整技术演讲，时效性不一定最高，但非常适合做有深度的常青内容 |

### 前沿研究大会

| 大会 | 素材等级 | 官方入口 | 重点方向 | Topic 使用方式 |
|------|----------|----------|----------|----------------|
| **NeurIPS** | **B** | [neurips.cc](https://neurips.cc/) | 机器学习、生成模型、推理、对齐、Agent | 只有在找到官方 oral、tutorial 或 workshop 录像时升为 A；否则需要大量原创图解 |
| **ICML** | **B** | [icml.cc](https://icml.cc/) | 机器学习理论、训练、优化、强化学习和机器人 | 优先有公开视频的 keynote、tutorial 和 oral，不直接把单篇论文包装成行业结论 |
| **ICLR** | **B** | [iclr.cc](https://iclr.cc/) | 表征学习、深度学习、LLM、推理与新架构 | OpenReview 适合研究，但视频素材不稳定；找到完整演讲后再提高优先级 |
| **ACL** | **B/C** | [ACL Portal](https://www.aclweb.org/portal/) · [ACL Anthology](https://aclanthology.org/) | NLP、LLM、检索、评测、多语言 | 论文和 slides 较多，但完整视频不统一；默认排在工程大会之后 |
| **CVPR** | **B** | [cvpr.thecvf.com](https://cvpr.thecvf.com/) | 计算机视觉、多模态、视频生成、世界模型、机器人视觉 | Demo 和视觉结果丰富，即使演讲视频不足，也可能因可视化素材升为 A |

### 大会内容筛选规则

- **视频优先硬规则：** 同等 topic 价值下，按 `A > B > C` 排序。A 级进入首批制作候选，B 级需要原创手绘/录屏补足，C 级默认放入研究储备。
- 大会只是候选 topic 的集中入口，不等于事实已经得到验证。
- 优先保留具体演讲或论文的标题、讲者/作者、机构、日期和官方链接。
- A 级 topic 至少列出 2 个明确视频链接，并标出可使用的时间点、演示段或画面类型。
- 厂商大会要区分产品发布、技术实现和客户案例，避免把 keynote 宣传语当作工程结论。
- 学术大会要区分单篇论文和多篇论文共同形成的趋势。
- 同一方向在大会、官方博客、GitHub/HN/Reddit 和一手工程博客中同时出现，才升级为强选题。

## GitHub 趋势

| 来源 | URL | 用途 |
|------|-----|------|
| **Trending** | github.com/trending | 发现热门项目 |
| **Hacker News** | news.ycombinator.com | 技术讨论热点 |
| **Product Hunt** | producthunt.com | 新产品发现 |

## 信息源使用策略

### 按目标选择

| 目标 | 推荐来源 |
|------|----------|
| 学习原理 | Lil'Log、Karpathy、3Blue1Brown |
| 了解趋势 | Latent Space、The Batch、Last Week in AI |
| 工程实践 | Simon Willison、LangChain、Hugging Face |
| 扩充一手博客源 | Topfeed、Simon Willison、个人工程博客 |
| 发现用户授权的社区信号 | 用户配置的 feed 或讨论群；只提取主题和链接 |
| 商业洞察 | Stratechery |
| 前沿研究 | 实验室官方博客 |

### 价值评估维度

1. **时效性** - 是否最新？趋势是否在上升？
2. **深度** - 是否有独特洞察？不是泛泛而谈？
3. **实用性** - 能否转化为行动？对读者有帮助？
4. **差异化** - 市场上是否已有大量类似内容？
5. **受众匹配** - 目标读者是否关心？

### Topic 发现场景

| 场景 | 方法 |
|------|------|
| 技术突破 | 关注实验室博客、论文发布 |
| 工程实践 | 关注工程师博客、教程发布 |
| 产品趋势 | 关注 Product Hunt、Hacker News |
| 商业分析 | 关注 Stratechery、财报分析 |
| 踩坑经验 | 关注社区讨论、GitHub Issues |
| 创作者源头发现 | 关注 Topfeed feed 目录，按 ai/coding/startup/ceo/design 标签筛选 |
| 社区信号发现 | 读取用户显式配置的来源，提取重复链接、工具名、争议点和实践问题 |
