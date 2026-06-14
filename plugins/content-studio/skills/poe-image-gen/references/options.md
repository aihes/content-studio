# POE Image Generation Options

This document describes all available options for the POE nano-banana-pro image generation model.

## Aspect Ratios

The POE API supports various aspect ratios to fit different use cases.

### Square Format

| Ratio | Description | Best For |
|-------|-------------|----------|
| `1:1` | Perfect square | Profile pictures, Instagram posts, thumbnails, icons |

### Landscape (Horizontal)

| Ratio | Description | Best For |
|-------|-------------|----------|
| `16:9` | Standard widescreen | Desktop wallpapers, YouTube thumbnails, presentations, blog headers |
| `21:9` | Ultra-wide | Cinematic content, Twitter/X headers, wide banners |
| `4:3` | Classic display | Traditional presentations, older display formats |
| `3:2` | Photography standard | Photo prints, photography portfolios |

### Portrait (Vertical)

| Ratio | Description | Best For |
|-------|-------------|----------|
| `9:16` | **Default** - Vertical video | Instagram Stories, TikTok, mobile wallpapers, Xiaohongshu posts |
| `4:5` | Instagram portrait | Instagram portrait posts |
| `3:4` | Portrait photo | Portrait photography, book covers |
| `2:3` | Poster format | Movie posters, tall banners |

## Image Size (Resolution)

POE supports high-resolution image generation for better quality.

| Size | Description | Best For |
|------|-------------|----------|
| Standard | Default resolution | Most use cases, faster generation, smaller files |
| `4K` | High resolution (4096px) | Print-quality images, detailed artwork, professional use |

**Usage:**
```bash
python scripts/generate_image.py "your prompt" --image_size 4K
```

**Trade-offs:**
- ✅ 4K: Higher quality, more detail, better for printing
- ⚠️ 4K: Larger file size, slightly longer generation time
- ✅ Standard: Faster, smaller files, sufficient for web/social media

**Recommendation:**
- Use **4K** for: Professional work, print materials, detailed artwork, wallpapers
- Use **Standard** for: Social media posts, quick iterations, web content

## Features

### Web Search Enhancement

Enable web search to improve image generation with current information and context.

**When to use `--web_search`:**
- Current events or recent trends
- Time-sensitive content (e.g., "2024 fashion trends")
- Real-world references that may need fact-checking
- Content requiring up-to-date context

**Example:**
```bash
python scripts/generate_image.py "Latest iPhone design features" --web_search
```

**Trade-offs:**
- ✅ More accurate and contextual results
- ✅ Better handling of current events
- ⚠️ Slightly longer generation time
- ⚠️ May use additional API quota

### Image-Only Mode

The scripts use `image_only: true` by default, which means:
- API returns only image content (no accompanying text)
- Faster generation
- Cleaner output parsing

## Model Information

### nano-banana-pro

**Characteristics:**
- High-quality image generation
- Fast generation speed
- Good understanding of detailed prompts
- Supports multiple languages (including Chinese)

**Recommended prompt structure:**
```
[Subject] + [Style/Medium] + [Details] + [Lighting/Mood] + [Composition]
```

**Examples:**

*English:*
```
"A serene mountain lake at sunset, oil painting style,
vibrant orange and purple sky, reflections on water,
wide angle composition"
```

*Chinese:*
```
"电影画面中沉睡的猫，浅景深，暗角效果，高度细致"
```

## Usage Examples

### Social Media Optimized

**Instagram Story:**
```bash
python scripts/generate_image.py \
  "Minimalist quote background with soft gradients" \
  --aspect_ratio 9:16
```

**Instagram Post:**
```bash
python scripts/generate_image.py \
  "Product flat lay on marble surface" \
  --aspect_ratio 1:1
```

**YouTube Thumbnail:**
```bash
python scripts/generate_image.py \
  "Tech review thumbnail with gadgets" \
  --aspect_ratio 16:9
```

### Content Creation

**Blog Header:**
```bash
python scripts/generate_image.py \
  "Abstract tech background with blue tones" \
  --aspect_ratio 21:9
```

**Article with Research:**
```bash
python scripts/generate_image.py \
  "Diagram explaining blockchain technology" \
  --web_search \
  --aspect_ratio 16:9
```

**High-Quality Wallpaper:**
```bash
python scripts/generate_image.py \
  "如梦似幻的奇幻艺术中的龙，壮丽、天上、空灵、绘画般、史诗、魔幻" \
  --aspect_ratio 16:9 \
  --image_size 4K
```

### Batch Production

**Multiple Social Posts:**
```bash
# Create prompts.json
cat > prompts.json << 'EOF'
[
  "Morning coffee aesthetic with steam",
  "Workspace setup with plants",
  "Golden hour cityscape"
]
EOF

# Generate all with Instagram Story format
python scripts/batch_generate.py \
  --prompts_file prompts.json \
  --aspect_ratio 9:16 \
  --output_json results.json
```

## Best Practices

### 1. Aspect Ratio Selection

- **Mobile-first content**: Use `9:16` (default)
- **Desktop content**: Use `16:9` or `21:9`
- **Universal/Square**: Use `1:1`

### 2. Web Search Usage

Use `--web_search` when:
- ✅ Generating content about current events
- ✅ Referencing real-world locations or people
- ✅ Creating images of recent products or trends

Skip `--web_search` when:
- ❌ Creating abstract or imaginary content
- ❌ Simple artistic compositions
- ❌ Time is critical and speed matters

### 3. Prompt Engineering

**Good prompts include:**
1. Clear subject
2. Style or medium
3. Specific details
4. Lighting/mood
5. Composition notes

**Example progression:**

❌ Bad: "a cat"
⚠️ Okay: "a sleeping cat"
✅ Good: "a sleeping cat in cinematic lighting, shallow depth of field, vignette effect"
✨ Excellent: "电影画面中沉睡的猫，浅景深，暗角效果，高度细致，温暖的侧光，柔和的背景虚化"

## Troubleshooting

### Common Issues

**"No image URL found in response"**
- The API response format may have changed
- Check stderr for the full response
- Verify API key is valid

**"POE_API_KEY environment variable not set"**
- Run: `export POE_API_KEY="your_api_key"`
- Add to `~/.zshrc` or `~/.bashrc` for persistence

**Rate limiting errors**
- Add delays between requests in batch mode
- Reduce concurrent generation count
- Check API usage limits

## API Reference

### Request Format

```json
{
  "model": "nano-banana-pro",
  "messages": [
    {
      "role": "user",
      "content": "your prompt here"
    }
  ],
  "extra_body": {
    "image_only": true,
    "web_search": false,
    "aspect_ratio": "9:16"
  }
}
```

### Authentication

```
Authorization: Bearer YOUR_POE_API_KEY
```

## Resource Links

- POE API Documentation: https://creator.poe.com
- Model Details: nano-banana-pro
- API Endpoint: https://api.poe.com/v1/chat/completions
