# Xiaohongshu Illustration Style Library

This document records reusable Xiaohongshu illustration directions for Content Studio.

Core rule: generate mostly text-free images first, then add Chinese title, CTA, page number, and disclosure with the local card renderer. This keeps Chinese copy accurate and lets us reuse the same visual asset with multiple titles.

## Moodboard

![XHS illustration style moodboard](assets/xhs-illustration-style-moodboard.png)

The moodboard uses one scene across six styles:

1. warm doodle note;
2. flat editorial;
3. cute Q-version comic;
4. soft 3D mascot/product;
5. whiteboard explainer;
6. gradient tech poster.

## Recommended Presets

| Preset | Best For | Feeling |
| --- | --- | --- |
| `xhs-comic-q-cute` | story carousel, pain-point posts, product education | cute, memorable, high-share |
| `xhs-warm-doodle-note` | AI learning notes, job-search tips, soft guidance | personal, useful, trustworthy |
| `xhs-soft-3d-mascot` | product feature launch, tool demo, brand mascot | polished, friendly, commercial |
| `xhs-whiteboard-explainer` | frameworks, workflows, concept explanations | clear, analytical, methodical |
| `xhs-flat-editorial` | professional topic, career advice, SaaS/product story | clean, modern, credible |
| `xhs-gradient-tech-poster` | AI trend, launch poster, hook cover | bold, techy, scroll-stopping |

## Subject Archetypes

Do not lock every post to a young woman at a desk. Rotate subjects based on the content:

- human creator: student, returnee, product manager, founder, recruiter, AI learner;
- cute mascot: round bear, rabbit, cat, capybara-like plush mascot, tiny robot, cloud character;
- animal metaphor: bear sorting sticky notes, cat checking a resume, rabbit running a task list, owl explaining a concept;
- object character: PDF document with a tired face, resume page turning into a website, phone carrying a link, inbox full of offer letters;
- duo scene: creator plus mascot, HR plus resume page, student plus AI assistant, two animals acting out a workplace phrase.

When using mascots or animals, keep them fictional and original. Do not copy a recognizable character, brand mascot, or copyrighted IP.

## Prompt Pattern

Use this base pattern:

```text
Create a text-free Xiaohongshu carousel illustration.
Subject archetype: <human / bear mascot / animal metaphor / object character / duo scene>.
Scene: <specific moment that explains the post's hook>.
Style preset: <one of the xhs-* presets>.
Composition: vertical social image, clear foreground subject, generous blank space for title overlay, no text, no letters, no numbers, no logos, no watermark.
Quality: polished, clean, warm, mobile-first, high readability at phone size.
```

## Style Notes

### Cute Q-Version Comic

Use for posts that need emotional memory. The scene should feel like a tiny comic panel: one problem, one reaction, one visual punchline.

Good subjects:

- round bear panicking in front of many browser tabs;
- small rabbit dragging a heavy PDF;
- student and tiny robot sorting sticky notes;
- HR character opening a clean online resume link.

### Warm Doodle Note

Use when the post should feel like a personal learning note. Add paper texture, pencil lines, washi tape, sticky notes, and gentle desk objects.

Good subjects:

- creator at a desk planning an AI workflow;
- owl mascot explaining a method;
- cat with a checklist beside a laptop.

### Soft 3D Mascot

Use when the post needs higher perceived product quality. Keep the subject simple and rounded; avoid over-complex scenes.

Good subjects:

- plush bear holding a link card;
- soft 3D robot turning a PDF into a web page;
- tiny mascot standing next to an app dashboard.

### Whiteboard Explainer

Use for frameworks and checklists. It can include arrows, boxes, sticky-note shapes, and abstract icons, but avoid generated text.

Good subjects:

- bear drawing a simple path from PDF to webpage;
- AI assistant organizing tasks on a whiteboard;
- resume page moving through three decision gates.

### Flat Editorial

Use for more professional career and product topics. The palette should be restrained and modern.

Good subjects:

- returnee job-search workspace;
- recruiter scanning candidate pages;
- AI assistant as a subtle sidekick.

### Gradient Tech Poster

Use sparingly for covers and high-energy hooks. Keep the main subject large and the background abstract.

Good subjects:

- silhouette with laptop and glowing workflow shapes;
- mascot holding a glowing task orb;
- phone screen as a portal to a clean online profile.

## QA Checklist

- The image has no generated Chinese text.
- There is enough blank space for local overlay.
- The main subject is understandable in 1 second.
- The subject is not always a girl; rotate mascots, animals, object characters, and duo scenes.
- The style matches the post's emotional job: cute for memory, doodle for trust, 3D for product, whiteboard for clarity.
- No brand/IP imitation, no watermark, no logo unless the user provides authorized brand assets.
