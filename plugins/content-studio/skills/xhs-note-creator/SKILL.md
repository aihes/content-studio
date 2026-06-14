---
name: xhs-note-creator
description: Create Xiaohongshu-style note copy and render carousel image cards. Use when the user needs titles, body copy, tags, cover/card scripts, or local card rendering for XHS. This team plugin is render-only and does not publish to Xiaohongshu or manage account cookies.
---

# Xiaohongshu Note Creator

Use this skill to create Xiaohongshu-ready图文笔记素材: title options, body copy, hashtags, carousel card copy, and rendered image cards.

This plugin deliberately excludes account publishing. Do not ask for, store, or use Xiaohongshu cookies. Do not call publishing scripts.

## Workflow

1. Write the note package:
   - 3-8 title options, each under 20 Chinese characters when possible.
   - One polished body copy with a practical hook, skimmable paragraphs, and clear CTA.
   - 5-10 relevant tags.
   - A carousel outline where each image has one clear point.

2. Create render Markdown for card images:

```markdown
---
emoji: "AI"
title: "封面大标题"
subtitle: "封面副标题"
---

# 第一页正文

---

# 第二页正文
```

3. Render image cards locally:

```bash
python3 scripts/render_xhs.py content.md -t sketch -m separator -o out
```

Common options:

```bash
python3 scripts/render_xhs.py content.md -t playful-geometric -m auto-split -o out
python3 scripts/render_xhs.py content.md -t professional -m auto-fit -o out
python3 scripts/render_xhs_v2.py content.md -o out-v2
```

Outputs are normally `cover.png`, `card_1.png`, `card_2.png`, and so on. Generated images belong in a local `outputs/` or temporary directory and must not be committed.

## Defaults

- Default theme: `sketch` for a warmer hand-drawn community feel.
- Professional content can use `professional` or `botanical`.
- For comic-style posts, use short page copy and pair this skill with the image-generation or illustration skills instead of overloading text cards.
- Keep every card focused on one idea. Avoid dense tables unless the user explicitly asks for a checklist/table card.

## Available Resources

- `scripts/render_xhs.py`: main renderer with theme and pagination support.
- `scripts/render_xhs_v2.py`: alternate renderer.
- `scripts/render_xhs.js` / `scripts/render_xhs_v2.js`: JS renderers used by the Python wrappers.
- `assets/`: card templates and themes.
- `STYLES.md`: style reference.
- `demos/`: safe demo markdown.

## Boundaries

- No publishing automation.
- No account login, cookies, tokens, or browser sessions.
- No scraping private content.
- No claims like guaranteed offer, guaranteed traffic, or guaranteed conversion.
