/**
 * Shape morphing between two arbitrary closed SVG outlines.
 *
 * The whole trick is point correspondence — the thing the reference sketch was
 * showing with its little yellow dots. Two shapes can only interpolate cleanly
 * if they are described by the same number of points, walking the outline in
 * the same direction, starting from a corresponding place. Get any of those
 * three wrong and the shape folds through itself and reads as mush.
 *
 * We render inside Chromium, so we don't need a path-parsing library: the
 * browser's own `getTotalLength` / `getPointAtLength` samples any path
 * exactly. That is far more robust than hand-parsing arcs and béziers.
 */

export type Pt = [number, number];

/** Uniformly sample `n` points along a path's outline. */
export const samplePath = (d: string, n: number): Pt[] => {
  const el = document.createElementNS('http://www.w3.org/2000/svg', 'path');
  el.setAttribute('d', d);
  const len = el.getTotalLength();
  const pts: Pt[] = [];
  for (let i = 0; i < n; i++) {
    const p = el.getPointAtLength((i / n) * len);
    pts.push([p.x, p.y]);
  }
  return pts;
};

export const centroid = (pts: Pt[]): Pt => {
  let x = 0;
  let y = 0;
  for (const p of pts) {
    x += p[0];
    y += p[1];
  }
  return [x / pts.length, y / pts.length];
};

/** Signed area — used to detect and fix winding direction. */
const signedArea = (pts: Pt[]): number => {
  let a = 0;
  for (let i = 0; i < pts.length; i++) {
    const [x1, y1] = pts[i];
    const [x2, y2] = pts[(i + 1) % pts.length];
    a += x1 * y2 - x2 * y1;
  }
  return a / 2;
};

/** Force both rings to wind the same way, or the morph turns inside-out. */
export const matchWinding = (ref: Pt[], target: Pt[]): Pt[] =>
  signedArea(ref) * signedArea(target) < 0 ? [...target].reverse() : target;

/**
 * Rotate `b`'s starting index to the offset that minimises total travel
 * against `a`. Without this, two perfectly good rings still swirl into each
 * other because point 0 of one sits opposite point 0 of the other.
 */
export const alignStart = (a: Pt[], b: Pt[]): Pt[] => {
  const n = a.length;
  let best = 0;
  let bestCost = Infinity;
  // coarse sweep then refine — full O(n²) is wasted precision at this scale
  const coarse = Math.max(1, Math.floor(n / 90));
  for (let pass = 0; pass < 2; pass++) {
    const step = pass === 0 ? coarse : 1;
    const from = pass === 0 ? 0 : Math.max(0, best - coarse);
    const to = pass === 0 ? n : Math.min(n, best + coarse + 1);
    for (let off = from; off < to; off += step) {
      let cost = 0;
      for (let i = 0; i < n; i += 4) {
        const p = a[i];
        const q = b[(i + off) % n];
        const dx = p[0] - q[0];
        const dy = p[1] - q[1];
        cost += dx * dx + dy * dy;
        if (cost > bestCost) break;
      }
      if (cost < bestCost) {
        bestCost = cost;
        best = off;
      }
    }
  }
  return b.map((_, i) => b[(i + best) % n]);
};

/** Prepare a target ring so it can be lerped against `from` directly. */
export const correspond = (from: Pt[], to: Pt[]): Pt[] =>
  alignStart(from, matchWinding(from, to));

export const lerpRing = (a: Pt[], b: Pt[], t: number): Pt[] =>
  a.map((p, i) => [
    p[0] + (b[i][0] - p[0]) * t,
    p[1] + (b[i][1] - p[1]) * t,
  ]);

/**
 * Emit a closed path through the points. Catmull-Rom → cubic bézier keeps the
 * outline soft, which matters here: sampled polygons read as faceted, and a
 * lotus petal that looks faceted looks cheap.
 */
export const ringToPath = (pts: Pt[], smooth = true): string => {
  const n = pts.length;
  if (n < 3) return '';
  if (!smooth) {
    return `M ${pts.map((p) => `${p[0].toFixed(2)} ${p[1].toFixed(2)}`).join(' L ')} Z`;
  }
  const at = (i: number) => pts[((i % n) + n) % n];
  let d = `M ${at(0)[0].toFixed(2)} ${at(0)[1].toFixed(2)}`;
  for (let i = 0; i < n; i++) {
    const p0 = at(i - 1);
    const p1 = at(i);
    const p2 = at(i + 1);
    const p3 = at(i + 2);
    const c1x = p1[0] + (p2[0] - p0[0]) / 6;
    const c1y = p1[1] + (p2[1] - p0[1]) / 6;
    const c2x = p2[0] - (p3[0] - p1[0]) / 6;
    const c2y = p2[1] - (p3[1] - p1[1]) / 6;
    d += ` C ${c1x.toFixed(2)} ${c1y.toFixed(2)} ${c2x.toFixed(2)} ${c2y.toFixed(2)} ${p2[0].toFixed(2)} ${p2[1].toFixed(2)}`;
  }
  return d + ' Z';
};

/** Rotate a ring about a pivot — used to swing each stroke into petal angle. */
export const rotateRing = (pts: Pt[], deg: number, pivot: Pt): Pt[] => {
  const r = (deg * Math.PI) / 180;
  const cos = Math.cos(r);
  const sin = Math.sin(r);
  return pts.map(([x, y]) => {
    const dx = x - pivot[0];
    const dy = y - pivot[1];
    return [pivot[0] + dx * cos - dy * sin, pivot[1] + dx * sin + dy * cos] as Pt;
  });
};

export const translateRing = (pts: Pt[], dx: number, dy: number): Pt[] =>
  pts.map(([x, y]) => [x + dx, y + dy] as Pt);

/* ------------------------------------------------------------------ *
 * Normalised-frame morphing
 *
 * Interpolating two outlines where they *sit* couples two different things —
 * travelling across the frame, and changing shape — into one lerp. A long
 * hooked stroke and a fat petal distribute their perimeter very differently,
 * so that combined lerp pinches: the outline folds inward and reads as a
 * crumpled bag rather than a petal opening.
 *
 * Instead we describe each outline in its own canonical frame (centroid at
 * the origin, principal axis along +x, unit scale), morph the *shapes* there,
 * and separately lerp the placement. The shape comparison becomes apples to
 * apples, and — as a bonus — position, rotation and scale can carry their own
 * easing, so a stroke can fly first and re-form second.
 * ------------------------------------------------------------------ */

export type Frame = {ring: Pt[]; c: Pt; angle: number; scale: number};

/** Principal axis via second moments, disambiguated by the farthest point. */
export const normalizeRing = (pts: Pt[]): Frame => {
  const c = centroid(pts);
  let sxx = 0;
  let syy = 0;
  let sxy = 0;
  for (const [x, y] of pts) {
    const dx = x - c[0];
    const dy = y - c[1];
    sxx += dx * dx;
    syy += dy * dy;
    sxy += dx * dy;
  }
  let angle = 0.5 * Math.atan2(2 * sxy, sxx - syy);

  // the axis is a line, not a direction — point it at the farthest vertex so
  // two shapes never end up canonically flipped 180° from each other
  let far = 0;
  let farI = 0;
  pts.forEach(([x, y], i) => {
    const d = (x - c[0]) ** 2 + (y - c[1]) ** 2;
    if (d > far) {
      far = d;
      farI = i;
    }
  });
  const fa = Math.atan2(pts[farI][1] - c[1], pts[farI][0] - c[0]);
  if (Math.cos(fa - angle) < 0) angle += Math.PI;

  const scale = Math.sqrt((sxx + syy) / pts.length) || 1;
  const cos = Math.cos(-angle);
  const sin = Math.sin(-angle);
  const ring = pts.map(([x, y]) => {
    const dx = (x - c[0]) / scale;
    const dy = (y - c[1]) / scale;
    return [dx * cos - dy * sin, dx * sin + dy * cos] as Pt;
  });
  return {ring, c, angle, scale};
};

/** Put a canonical ring back into world space. */
export const placeRing = (
  ring: Pt[],
  c: Pt,
  angle: number,
  scale: number
): Pt[] => {
  const cos = Math.cos(angle);
  const sin = Math.sin(angle);
  return ring.map(([x, y]) => [
    c[0] + (x * cos - y * sin) * scale,
    c[1] + (x * sin + y * cos) * scale,
  ] as Pt);
};

/** Shortest-way angular lerp, so nothing spins the long way round. */
export const lerpAngle = (a: number, b: number, t: number): number => {
  let d = b - a;
  while (d > Math.PI) d -= Math.PI * 2;
  while (d < -Math.PI) d += Math.PI * 2;
  return a + d * t;
};

export const scaleRing = (pts: Pt[], s: number, pivot: Pt): Pt[] =>
  pts.map(([x, y]) => [
    pivot[0] + (x - pivot[0]) * s,
    pivot[1] + (y - pivot[1]) * s,
  ] as Pt);

/* ================================================================== *
 * High-level API
 *
 * Everything above is the machinery. This is what a production should
 * actually call: hand it two lists of SVG paths, get back pairs you can
 * evaluate per frame.
 * ================================================================== */

export type MorphPair = {
  sourceIndex: number;
  targetIndex: number;
  /** shape, in each end's own canonical frame */
  fromShape: Pt[];
  toShape: Pt[];
  /** placement of each end */
  from: {c: Pt; angle: number; scale: number};
  to: {c: Pt; angle: number; scale: number};
};

export type MorphPlan = {pairs: MorphPair[]; center: Pt};

export type PlanOptions = {
  samples?: number;
  /** 'angle' (default) pairs by centroid bearing about `center` — almost always right. */
  pairBy?: 'angle' | 'index';
  /** Defaults to the centroid of all target centroids. */
  center?: Pt;
  /** Applied to sampled source points; use for the y-flip on glyph data. */
  transformSource?: (p: Pt) => Pt;
  transformTarget?: (p: Pt) => Pt;
};

const meanPoint = (pts: Pt[]): Pt => {
  let x = 0;
  let y = 0;
  for (const p of pts) {
    x += p[0];
    y += p[1];
  }
  return [x / pts.length, y / pts.length];
};

/**
 * Sample both sets, decide who becomes whom, and pre-solve correspondence in
 * canonical frames. Call once (useMemo) — the result is frame-independent.
 *
 * If the counts differ, only min(N, M) pairs are produced. Handle the surplus
 * yourself: extra targets should bloom AFTER the morph, extra sources should
 * retire BEFORE it. See SKILL.md §1.
 */
export const buildMorphPlan = (
  sourcePaths: string[],
  targetPaths: string[],
  opts: PlanOptions = {}
): MorphPlan => {
  const n = opts.samples ?? 240;

  const src = sourcePaths.map((d) => {
    const pts = samplePath(d, n);
    return opts.transformSource ? pts.map(opts.transformSource) : pts;
  });
  const tgt = targetPaths.map((d) => {
    const pts = samplePath(d, n);
    return opts.transformTarget ? pts.map(opts.transformTarget) : pts;
  });

  const center = opts.center ?? meanPoint(tgt.map(meanPoint));

  const bearing = (r: Pt[]) => {
    const c = meanPoint(r);
    const a = Math.atan2(c[1] - center[1], c[0] - center[0]);
    return (a + Math.PI * 2) % (Math.PI * 2);
  };

  let sIdx = src.map((_, i) => i);
  let tIdx = tgt.map((_, i) => i);
  if ((opts.pairBy ?? 'angle') === 'angle') {
    sIdx = [...sIdx].sort((a, b) => bearing(src[a]) - bearing(src[b]));
    tIdx = [...tIdx].sort((a, b) => bearing(tgt[a]) - bearing(tgt[b]));
  }

  const count = Math.min(sIdx.length, tIdx.length);
  const pairs: MorphPair[] = [];
  for (let k = 0; k < count; k++) {
    const si = sIdx[k];
    const ti = tIdx[k];
    const a = normalizeRing(src[si]);
    const b = normalizeRing(tgt[ti]);
    pairs.push({
      sourceIndex: si,
      targetIndex: ti,
      fromShape: a.ring,
      toShape: correspond(a.ring, b.ring),
      from: {c: a.c, angle: a.angle, scale: a.scale},
      to: {c: b.c, angle: b.angle, scale: b.scale},
    });
  }
  return {pairs, center};
};

/**
 * Evaluate one pair. `tShape` and `tMove` are deliberately separate — that
 * separation is the entire technique. Feeding the same value to both gives a
 * geometrically correct morph that reads as a cross-fade.
 */
export const morphAt = (
  pair: MorphPair,
  tShape: number,
  tMove: number,
  /** outward arc on the flight path, in world units */
  bulge = 0,
  bulgeFrom?: Pt
): Pt[] => {
  const shape = lerpRing(pair.fromShape, pair.toShape, tShape);
  let cx = pair.from.c[0] + (pair.to.c[0] - pair.from.c[0]) * tMove;
  let cy = pair.from.c[1] + (pair.to.c[1] - pair.from.c[1]) * tMove;
  if (bulge !== 0 && bulgeFrom) {
    const a = Math.atan2(pair.to.c[1] - bulgeFrom[1], pair.to.c[0] - bulgeFrom[0]);
    const k = Math.sin(Math.min(1, Math.max(0, tMove)) * Math.PI) * bulge;
    cx += Math.cos(a) * k;
    cy += Math.sin(a) * k;
  }
  return placeRing(
    shape,
    [cx, cy],
    lerpAngle(pair.from.angle, pair.to.angle, tMove),
    pair.from.scale + (pair.to.scale - pair.from.scale) * tMove
  );
};

export type TimingOptions = {
  /** frame the first piece begins moving */
  start: number;
  /** frames each piece takes to travel */
  span: number;
  /** frames between consecutive pieces; >10 reads as sequential, not grouped */
  stagger?: number;
  /** frames the shape change lags behind the travel — the "bloom" knob */
  lead?: number;
  /** clamp+ease function; pass Remotion's interpolate wrapper */
  ease?: (t: number) => number;
};

const smooth = (t: number) => {
  const c = Math.min(1, Math.max(0, t));
  return c * c * (3 - 2 * c);
};

/** Per-piece progress. Returns the two clocks the morph needs. */
export const morphTiming = (
  frame: number,
  index: number,
  o: TimingOptions
): {tMove: number; tShape: number} => {
  const e = o.ease ?? smooth;
  const stagger = o.stagger ?? 6;
  const lead = o.lead ?? 14;
  const a0 = o.start + index * stagger;
  return {
    tMove: e((frame - a0) / o.span),
    tShape: e((frame - (a0 + lead)) / o.span),
  };
};
