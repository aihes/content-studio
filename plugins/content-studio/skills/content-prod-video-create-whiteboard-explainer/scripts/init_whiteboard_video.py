#!/usr/bin/env python3
"""Initialize a portable, non-destructive whiteboard explainer production."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path


ASPECTS = {
    "16:9": (1920, 1080),
    "9:16": (1080, 1920),
    "1:1": (1080, 1080),
}


def write_text_if_missing(path: Path, value: str) -> bool:
    if path.exists() or path.is_symlink():
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8")
    return True


def write_json_if_missing(path: Path, value: object) -> bool:
    return write_text_if_missing(
        path, json.dumps(value, ensure_ascii=False, indent=2) + "\n"
    )


def copy_if_missing(source: Path, destination: Path) -> bool:
    if destination.exists() or destination.is_symlink():
        return False
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("production", type=Path)
    parser.add_argument("--topic", required=True)
    parser.add_argument("--audience", required=True)
    parser.add_argument("--goal", required=True)
    parser.add_argument("--aspect", choices=sorted(ASPECTS), default="16:9")
    parser.add_argument("--duration", type=int, default=90)
    parser.add_argument("--language", default="zh-CN")
    args = parser.parse_args()

    if args.duration < 15 or args.duration > 300:
        parser.error("--duration must be between 15 and 300 seconds")

    production = args.production.expanduser().resolve()
    width, height = ASPECTS[args.aspect]
    for directory in [
        "preproduction/keyframes",
        "public/whiteboard-assets",
        "src/components",
        "audio",
        "subtitles",
        "out",
        "qa",
    ]:
        (production / directory).mkdir(parents=True, exist_ok=True)

    plan = {
        "version": 1,
        "style": "whiteboard-explainer",
        "topic": args.topic,
        "audience": args.audience,
        "communication_goal": args.goal,
        "language": args.language,
        "aspect_ratio": args.aspect,
        "width": width,
        "height": height,
        "fps": 30,
        "target_duration_seconds": args.duration,
        "engine": "remotion",
        "palette": {
            "paper": "#FFFFFF",
            "ink": "#172033",
            "primary": "#1D72FF",
            "attention": "#F7C948",
            "success": "#36C275",
        },
        "narrative_beats": ["hook", "problem", "model", "choices", "decision", "close"],
        "scenes": [],
        "preproduction_gate": {"required_keyframes": 3, "approved": False},
    }
    scenes = {
        "version": 1,
        "fps": 30,
        "scenes": [
            {
                "id": beat,
                "claim": "",
                "spoken_text": "",
                "visual_proposition": {"subject": "", "action": "", "consequence": ""},
                "reveal_regions": [],
                "source_ids": [],
            }
            for beat in plan["narrative_beats"]
        ],
    }

    package_metadata = {
        "name": "content-studio-whiteboard-production",
        "version": "1.0.0",
        "private": True,
        "scripts": {
            "studio": "remotion studio src/index.ts --public-dir=public",
            "typecheck": "tsc -p tsconfig.json",
            "still": "remotion still src/index.ts WhiteboardExplainer preproduction/keyframes/review.png --public-dir=public --frame=150",
            "render": "remotion render src/index.ts WhiteboardExplainer out/video.mp4 --public-dir=public --codec=h264 --pixel-format=yuv420p",
        },
        "dependencies": {
            "@remotion/cli": "4.0.487",
            "@remotion/media": "4.0.487",
            "react": "18.3.1",
            "react-dom": "18.3.1",
            "remotion": "4.0.487",
        },
        "devDependencies": {
            "@types/react": "18.3.24",
            "@types/react-dom": "18.3.7",
            "typescript": "5.9.2",
        },
    }
    production_metadata = {
        "id": production.name,
        "commands": {
            "install": "npm ci",
            "studio": "npm run studio",
            "typecheck": "npm run typecheck",
            "still": "npm run still",
            "render": "npm run render",
        },
        "format": {"width": width, "height": height, "fps": 30},
    }

    title_literal = json.dumps(args.topic, ensure_ascii=False)
    index_source = "import {registerRoot} from 'remotion';\nimport {Root} from './Root';\n\nregisterRoot(Root);\n"
    root_source = """import React from 'react';
import {Composition} from 'remotion';
import {WhiteboardExplainer} from './WhiteboardExplainer';

export const Root: React.FC = () => (
  <Composition
    id="WhiteboardExplainer"
    component={WhiteboardExplainer}
    durationInFrames={__DURATION_FRAMES__}
    fps={30}
    width={__WIDTH__}
    height={__HEIGHT__}
  />
);
"""
    root_source = root_source.replace("__DURATION_FRAMES__", str(args.duration * 30))
    root_source = root_source.replace("__WIDTH__", str(width)).replace("__HEIGHT__", str(height))
    video_source = """import React from 'react';
import {AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig} from 'remotion';
import {HandMarker, RevealedRegion, markerTipForRegion, type RevealRegion} from './components/WhiteboardPrimitives';

const topic = __TOPIC__;

export const WhiteboardExplainer: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const safe = Math.max(48, Math.round(width * 0.042));
  const titleTop = Math.round(height * 0.055);
  const isPortrait = height > width;
  const landscapeDiagramTop = Math.round(height * 0.21);
  const diagramMaxHeight = isPortrait
    ? height * 0.46
    : Math.max(260, height - landscapeDiagramTop - Math.round(height * 0.22));
  const diagramScale = Math.min((width - safe * 2) / 1600, diagramMaxHeight / 600);
  const diagramWidth = 1600 * diagramScale;
  const diagramHeight = 600 * diagramScale;
  const diagramX = (width - diagramWidth) / 2;
  const diagramTop = isPortrait
    ? (height - diagramHeight) / 2 - height * 0.02
    : landscapeDiagramTop;
  const revealStart = Math.round(fps * 1.2);
  const revealDuration = Math.round(fps * 4);
  const region: RevealRegion = {
    id: 'example-claim',
    x: diagramX,
    y: diagramTop,
    width: diagramWidth,
    height: diagramHeight,
    start: revealStart,
    duration: revealDuration,
    direction: 'leftRight',
  };
  const tip = markerTipForRegion(frame, region);
  const markerOpacity = interpolate(
    frame,
    [revealStart - 8, revealStart, revealStart + revealDuration, revealStart + revealDuration + 8],
    [0, 1, 1, 0],
    {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'},
  );

  return (
    <AbsoluteFill
      style={{
        backgroundColor: '#FFFFFF',
        backgroundImage: 'radial-gradient(circle at 20% 18%, rgba(23,32,51,0.025) 0 1px, transparent 1.5px)',
        backgroundSize: '18px 18px',
        color: '#172033',
        fontFamily: 'PingFang SC, Arial, sans-serif',
      }}
    >
      <div
        style={{
          position: 'absolute',
          left: safe,
          right: safe,
          top: titleTop,
          fontSize: Math.max(54, Math.round(width * 0.055)),
          fontWeight: 900,
          lineHeight: 1.08,
          textAlign: 'center',
          opacity: interpolate(frame, [0, fps * 0.6], [0, 1], {
            extrapolateLeft: 'clamp',
            extrapolateRight: 'clamp',
          }),
        }}
      >
        {topic}
      </div>
      <RevealedRegion
        frame={frame}
        region={region}
        source="whiteboard-assets/example-scene.svg"
        sourceWidth={diagramWidth}
        sourceHeight={diagramHeight}
        sourceX={diagramX}
        sourceY={diagramTop}
      />
      <HandMarker
        tipX={tip.x}
        tipY={tip.y}
        scale={Math.max(0.12, diagramScale * 0.18)}
        opacity={markerOpacity}
      />
      <div
        style={{
          position: 'absolute',
          left: safe,
          right: safe,
          bottom: Math.max(42, Math.round(height * 0.055)),
          color: '#36445A',
          fontSize: Math.max(30, Math.round(width * 0.022)),
          fontWeight: 700,
          lineHeight: 1.35,
          textAlign: 'center',
        }}
      >
        白板视频的关键，不是装饰，而是让观点被画出来。
      </div>
    </AbsoluteFill>
  );
};
""".replace("__TOPIC__", title_literal)

    skill_root = Path(__file__).resolve().parents[1]
    created = {
        "package.json": write_json_if_missing(production / "package.json", package_metadata),
        "package-lock.json": copy_if_missing(
            skill_root / "assets/package-lock.json", production / "package-lock.json"
        ),
        ".gitignore": write_text_if_missing(
            production / ".gitignore", "node_modules/\nout/\n.remotion/\n.DS_Store\n"
        ),
        "production.json": write_json_if_missing(production / "production.json", production_metadata),
        "preproduction/whiteboard-plan.json": write_json_if_missing(
            production / "preproduction/whiteboard-plan.json", plan
        ),
        "video_brief.md": write_text_if_missing(
            production / "video_brief.md",
            f"# {args.topic}\n\n## Audience\n\n{args.audience}\n\n## Goal\n\n{args.goal}\n\n## Hook\n\n\n## Core claim\n\n\n## Closing action\n\n",
        ),
        "voiceover.txt": write_text_if_missing(production / "voiceover.txt", ""),
        "caption.txt": write_text_if_missing(production / "caption.txt", ""),
        "scenes.json": write_json_if_missing(production / "scenes.json", scenes),
        "source_note.md": write_text_if_missing(
            production / "source_note.md",
            "# Sources\n\nRecord the source, claim supported, access date, and asset license.\n",
        ),
        "qa/checklist.md": write_text_if_missing(
            production / "qa/checklist.md",
            "# Whiteboard QA\n\n- [ ] Three keyframes approved before TTS/full render\n- [ ] Eight final frames inspected\n- [ ] Marker tip follows reveal boundary\n- [ ] Arrow endpoints avoid labels and interiors\n- [ ] Subtitles align to the first spoken word in final audio\n- [ ] Safe areas and text fit pass\n- [ ] H.264/yuv420p video and AAC audio verified\n- [ ] ffprobe and full decode pass\n",
        ),
        "src/components/WhiteboardPrimitives.tsx": copy_if_missing(
            skill_root / "assets/WhiteboardPrimitives.tsx",
            production / "src/components/WhiteboardPrimitives.tsx",
        ),
        "public/whiteboard-assets/hand-marker.png": copy_if_missing(
            skill_root / "assets/hand-marker.png",
            production / "public/whiteboard-assets/hand-marker.png",
        ),
        "public/whiteboard-assets/hand-marker.json": copy_if_missing(
            skill_root / "assets/hand-marker.json",
            production / "public/whiteboard-assets/hand-marker.json",
        ),
        "public/whiteboard-assets/example-scene.svg": copy_if_missing(
            skill_root / "assets/example-scene.svg",
            production / "public/whiteboard-assets/example-scene.svg",
        ),
        "src/index.ts": write_text_if_missing(production / "src/index.ts", index_source),
        "src/Root.tsx": write_text_if_missing(production / "src/Root.tsx", root_source),
        "src/WhiteboardExplainer.tsx": write_text_if_missing(
            production / "src/WhiteboardExplainer.tsx", video_source
        ),
        "tsconfig.json": write_json_if_missing(
            production / "tsconfig.json",
            {
                "compilerOptions": {
                    "target": "ES2022",
                    "lib": ["DOM", "ES2022"],
                    "module": "ESNext",
                    "moduleResolution": "Bundler",
                    "jsx": "react-jsx",
                    "strict": True,
                    "esModuleInterop": True,
                    "resolveJsonModule": True,
                    "noEmit": True,
                    "skipLibCheck": True,
                },
                "include": ["src"],
            },
        ),
    }
    print(json.dumps({"ok": True, "production": str(production), "created": created}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
