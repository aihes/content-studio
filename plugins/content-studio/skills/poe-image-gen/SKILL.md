---
name: poe-image-gen
description: "Generate images using POE nano-banana-pro model. Use when Claude needs to create images from text descriptions for: (1) Creating single images with POE's advanced image generation, (2) Generating images with specific aspect ratios for social media or web content, (3) Batch generating multiple images from prompts, (4) Using web search enhancement for better context. Trigger on phrases like \"generate image with POE\", \"create picture using POE\", \"POE image generation\", or when working on tasks requiring POE's image capabilities."
---

# POE Image Generation

Generate high-quality images using POE's nano-banana-pro model with support for various aspect ratios and web search enhancement.

## Quick Start

### Single Image Generation

Generate an image from a text prompt:

```bash
python scripts/generate_image.py "电影画面中沉睡的猫，浅景深，暗角效果，高度细致"
```

With specific aspect ratio:

```bash
python scripts/generate_image.py "A serene mountain landscape at sunset" --aspect_ratio 16:9
```

With 4K high resolution:

```bash
python scripts/generate_image.py "如梦似幻的奇幻艺术中的龙" --image_size 4K
```

With web search enabled for better context:

```bash
python scripts/generate_image.py "Latest fashion trends 2024" --web_search
```

Combine all options:

```bash
python scripts/generate_image.py "壮丽的龙在天空中" --aspect_ratio 16:9 --image_size 4K --web_search
```

From a prompt file:

```bash
python scripts/generate_image.py --prompt_file my_prompt.txt --aspect_ratio 1:1
```

The script will:
- Generate the image using POE's nano-banana-pro model
- Save it to `scripts/output/poe_image_<timestamp>.png`
- Print the file path to stdout
- Print generation metadata to stderr

### Batch Image Generation

Generate multiple images from a list of prompts:

```bash
python scripts/batch_generate.py --prompts_file prompts.json --aspect_ratio 9:16
```

The prompts file should be a JSON array:

```json
[
  "A cozy coffee shop interior with warm lighting",
  "Modern minimalist office workspace",
  "Vibrant street market scene in Asia"
]
```

Or a JSON object with prompts key:

```json
{
  "prompts": [
    "Sunset over city skyline",
    "Abstract geometric pattern in blue tones"
  ]
}
```

Save results to a JSON file:

```bash
python scripts/batch_generate.py --prompts_file prompts.json --output_json results.json
```

## Common Workflows

### Social Media Content

**Instagram Story (Vertical)**:
```bash
python scripts/generate_image.py "Motivational quote background with nature" --aspect_ratio 9:16
```

**Instagram Post (Square)**:
```bash
python scripts/generate_image.py "Product photography of artisan coffee" --aspect_ratio 1:1
```

**Twitter/X Header**:
```bash
python scripts/generate_image.py "Tech-themed banner" --aspect_ratio 21:9
```

### Web Content with Context

**Blog Post with Research**:
```bash
python scripts/generate_image.py "Illustration of quantum computing concepts" --web_search --aspect_ratio 16:9
```

**News Article Header**:
```bash
python scripts/generate_image.py "Climate change impact visualization" --web_search
```

## Configuration

### Environment Setup

Set your POE API key as an environment variable. Add to your `~/.zshrc` or `~/.bashrc`:

```bash
export POE_API_KEY="your_api_key_here"
```

Then reload your shell:

```bash
source ~/.zshrc  # or source ~/.bashrc
```

## Aspect Ratios & Features

For detailed information about supported aspect ratios and features, see [references/options.md](references/options.md).

**Quick reference:**
- Social media: `1:1`, `9:16`, `16:9`
- Web content: `16:9`, `21:9`
- Default: `9:16` (vertical/portrait)

**Features:**
- `--web_search`: Enable web search for better context (useful for current events, trends)
- `--aspect_ratio`: Specify output dimensions
- `--prompt_file`: Load prompt from file

## Output Location

All generated images are saved to:
```
scripts/output/poe_image_<timestamp>.png
```

The timestamp ensures unique filenames and prevents overwriting.

## Error Handling

If generation fails:
- Verify `POE_API_KEY` environment variable is set
- Check stderr for error messages
- Ensure network connectivity to api.poe.com
- Try regenerating with different parameters
- Check if the prompt is appropriate

## Tips for Better Results

1. **Be specific**: Include details about style, mood, composition, and subject
2. **Use web search**: Enable `--web_search` for topics requiring current information
3. **Iterate**: Try variations of prompts to refine results
4. **Use context**: Specify lighting, perspective, and atmosphere

Example of a well-structured prompt:
```
"Professional product photography of a modern smartphone on a clean white surface,
soft studio lighting from the left, shallow depth of field, minimalist composition"
```

Example with web search:
```
python scripts/generate_image.py "2024 Paris Olympics opening ceremony highlights" --web_search --aspect_ratio 16:9
```
