# Agent Workshop Pixel Style

## Visual identity

Use low-saturation retro-futurist pixel art: a restrained industrial workshop, readable silhouettes, charcoal machinery, warm gray metal, slate-blue structure, and small cyan status lights. The style should feel like a practical 1990s game interface imagining an agent runtime, not a neon cyberpunk poster.

## Palette

| Role | Suggested colors | Use |
| --- | --- | --- |
| Background | `#171C20`, `#242B30`, `#343C41` | Rooms, panels, distant machinery |
| Neutral metal | `#777F82`, `#A5A6A0`, `#D0CDC2` | Robot and active props |
| Structure | `#526B78`, `#6E8791` | Rails, paths, selected modules |
| Active | `#24C7D9`, `#72D7DF` | Small indicators, current route, cursor |
| Success | `#66806A` | Completion and safe execution |
| Risk | `#9A514D`, `#B9665C` | Errors, timeout, unsafe permission |
| Information | `#F2EFE7`, `#D9E0DE` | Headlines, subtitles, important labels |

Keep cyan, success green, and risk red below roughly 10% of the frame. Never place bright text directly over a busy sprite scene; use a charcoal translucent backing panel.

## Information layer

- Keep titles, subtitles, formulas, evidence, arrows, and source labels in Remotion.
- For a 1920x1080 frame, keep key text at least 140 px from the sides and 100 px from top and bottom.
- Use at least 76 px for a primary headline, 42 px for supporting text, and 30 px for short labels.
- Use no more than two type families. Pixel fonts are for short titles or HUD labels only; Chinese body text uses a clear sans-serif.
- Give each scene one dominant conclusion and no more than three primary information blocks.

## Pixel rendering

- Export transparent RGBA PNG frames at one shared canvas size per action.
- Display with `imageRendering: "pixelated"` and integer scale factors such as 1, 2, or 3.
- Use integer root coordinates. Fractional positions and non-integer scaling soften pixel edges.
- Never trim frames independently at runtime. Variable bounding boxes cause visible shaking.

## Motion

Every motion must explain attention, causality, state, consequence, or completion. A conveyor means repeated feedback; a bridge means incomplete capability; a lock means permission; a radar means speed; a damaged robot means failure. Avoid ambient flashing, constant bobbing, or particles that carry no meaning.
