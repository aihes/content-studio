import React from "react";
import {Img, staticFile, useCurrentFrame, useVideoConfig} from "remotion";

export type PixelSpriteProps = {
  frames: readonly string[];
  assetFps: number;
  frameWidth: number;
  frameHeight: number;
  pivotX: number;
  pivotY: number;
  rootX: number;
  rootY: number;
  scale?: number;
  facing?: "left" | "right";
  opacity?: number;
};

export const PixelSprite: React.FC<PixelSpriteProps> = ({
  frames,
  assetFps,
  frameWidth,
  frameHeight,
  pivotX,
  pivotY,
  rootX,
  rootY,
  scale = 1,
  facing = "right",
  opacity = 1,
}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();

  if (frames.length === 0) {
    throw new Error("PixelSprite requires at least one frame");
  }
  if (!Number.isInteger(scale) || scale < 1) {
    throw new Error("PixelSprite scale must be a positive integer");
  }

  const frameIndex = Math.floor((frame * assetFps) / fps) % frames.length;
  const width = frameWidth * scale;
  const height = frameHeight * scale;

  return (
    <div
      style={{
        position: "absolute",
        left: Math.round(rootX),
        top: Math.round(rootY),
        width: 0,
        height: 0,
        opacity,
      }}
    >
      <Img
        src={staticFile(frames[frameIndex])}
        style={{
          position: "absolute",
          left: -pivotX * scale,
          top: -pivotY * scale,
          width,
          height,
          maxWidth: "none",
          imageRendering: "pixelated",
          transform: facing === "left" ? "scaleX(-1)" : undefined,
          transformOrigin: `${pivotX * scale}px ${pivotY * scale}px`,
        }}
      />
    </div>
  );
};
