import React, {useMemo} from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {buildMorphPlan, morphAt, morphTiming, ringToPath, Pt} from './morph'; // copied from scripts/
import chun from './chun.json'; // scripts/fetch-glyph.sh 春 src/chun.json

const PAPER = '#EBE1DA';
const INK = '#A9576D';
const LEAF = '#5F9E63';
const mix = (a: string, b: string, t: number) => {
  const h = (c: string) => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16));
  const [r1, g1, b1] = h(a);
  const [r2, g2, b2] = h(b);
  const c = (x: number, y: number) => Math.round(x + (y - x) * t);
  return `rgb(${c(r1, r2)},${c(g1, g2)},${c(b1, b2)})`;
};

/**
 * Skill smoke test — 春 (9 strokes) into a 9-leaf rosette, using ONLY the
 * public API of content-prod-video-create-shape-morph-effect. Nothing reaches into the
 * engine's internals; if this renders cleanly the skill genuinely generalises
 * past the 花 → lotus case it was extracted from.
 */

const BOX = 1024;
const CENTER: Pt = [BOX / 2, BOX / 2];

/** A leaf, authored ALREADY rotated to `deg` and placed at `at`. */
const leafAt = (deg: number, at: Pt, len: number, w: number): string => {
  const r = ((deg - 90) * Math.PI) / 180;
  const cos = Math.cos(r);
  const sin = Math.sin(r);
  const P = (x: number, y: number) =>
    `${(at[0] + x * cos - y * sin).toFixed(2)} ${(at[1] + x * sin + y * cos).toFixed(2)}`;
  return [
    `M ${P(0, 0)}`,
    `C ${P(-w * 0.55, -len * 0.12)} ${P(-w, -len * 0.46)} ${P(-w * 0.34, -len * 0.82)}`,
    `C ${P(-w * 0.16, -len * 0.94)} ${P(0, -len)} ${P(0, -len)}`,
    `C ${P(w * 0.16, -len * 0.94)} ${P(w * 0.34, -len * 0.82)} ${P(w * 0.34, -len * 0.82)}`,
    `C ${P(w, -len * 0.46)} ${P(w * 0.55, -len * 0.12)} ${P(0, 0)}`,
    'Z',
  ].join(' ');
};

export const SmokeTest: React.FC = () => {
  const frame = useCurrentFrame();

  const plan = useMemo(() => {
    // targets are authored in their FINAL positions — this is what lets the
    // angle-based pairing do its job
    const targets = Array.from({length: 9}).map((_, i) =>
      leafAt((i / 9) * 360, CENTER, 340, 132)
    );
    return buildMorphPlan(chun.strokes as string[], targets, {
      samples: 220,
      center: CENTER,
      transformSource: ([x, y]) => [x, BOX - y] as Pt, // glyph data is y-up
    });
  }, []);

  return (
    <AbsoluteFill style={{background: PAPER}}>
      <svg width={1920} height={1080} viewBox="0 0 1920 1080">
        <g transform="translate(448 28)">
          {plan.pairs.map((p, i) => {
            const {tShape, tMove} = morphTiming(frame, i, {
              start: 30,
              span: 100,
              stagger: 6,
              lead: 14,
            });
            const ring = morphAt(p, tShape, tMove, 40, plan.center);
            return (
              <path
                key={i}
                d={ringToPath(ring)}
                fill={mix(INK, LEAF, tShape)}
                opacity={0.88}
              />
            );
          })}
        </g>
      </svg>
    </AbsoluteFill>
  );
};
