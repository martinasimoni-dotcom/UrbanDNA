/**
 * Landing: the spatial DNA on black.
 *
 * The drawing is decorative and labelled "Illustrative scheme": its geometry
 * encodes no values. Two ribbons of fine lines and points twist around each
 * other; the ten rungs carry the ten dimension colours, in the fixed order of
 * the catalogue.
 */

import { useMemo } from "react";
import type { Category } from "../data/types";

interface Props {
  categories: Category[];
  onExplore: () => void;
}

// Deterministic PRNG: the drawing is identical on every load.
function mulberry32(seed: number) {
  let a = seed;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const W = 800;
const H = 900;
const Y0 = 70;
const Y1 = 850;
const TURNS = 1.5;
const R = 170;
const W0 = 58;

const cx = (t: number) => 430 + 55 * Math.sin(t * Math.PI * 1.2 + 0.5);
const angle = (t: number, sign: number) =>
  TURNS * 2 * Math.PI * t + 0.4 + (sign > 0 ? 0 : Math.PI);

function point(sign: number, t: number, m = 0) {
  const a = angle(t, sign);
  return {
    x: cx(t) + R * Math.sin(a) + m * W0 * Math.cos(a),
    y: Y0 + t * (Y1 - Y0) + m * 8 * Math.sin(a),
    z: Math.cos(a),
  };
}

const STRAND_COLORS: Record<number, [string, string]> = {
  1: ["#79DFE8", "#5AB6FF"],
  [-1]: ["#F472D0", "#B69CFF"],
};

interface Drawing {
  slivers: Array<{ x: number; y: number; w: number; h: number; c: string; o: number }>;
  rungs: Array<{ d: string; line: string; color: string }>;
  ribbons: Array<{ d: string; color: string; opacity: number }>;
  dots: Array<{ d: string; color: string; width: number; opacity: number }>;
}

function buildDrawing(colors: string[]): Drawing {
  const rnd = mulberry32(11);
  const ribbons: Drawing["ribbons"] = [];
  const NL = 34;
  const N = 170;
  for (const sign of [1, -1]) {
    const [c0, c1] = STRAND_COLORS[sign]!;
    for (let i = 0; i < NL; i++) {
      const m = -1 + (2 * i) / (NL - 1);
      const pts = Array.from({ length: N + 1 }, (_, j) => point(sign, j / N, m));
      for (let j = 0; j < N; j += 10) {
        const seg = pts.slice(j, j + 11);
        const z = seg.reduce((s, p) => s + p.z, 0) / seg.length;
        ribbons.push({
          d: "M" + seg.map((p) => `${p.x.toFixed(1)} ${p.y.toFixed(1)}`).join("L"),
          color: Math.abs(m) < 0.55 ? c0 : c1,
          opacity: (0.18 + (0.62 * (z + 1)) / 2) * 0.85,
        });
      }
    }
  }

  const dotBins = new Map<string, Array<[number, number]>>();
  for (const sign of [1, -1]) {
    for (let k = 0; k < 900; k++) {
      const t = rnd();
      const m = -1.05 + rnd() * 2.1;
      const p = point(sign, t, m);
      const depth = p.z > 0.35 ? 2 : p.z > -0.35 ? 1 : 0;
      const key = `${sign}:${depth}`;
      const list = dotBins.get(key) ?? [];
      list.push([p.x + (rnd() - 0.5) * 2.4, p.y + (rnd() - 0.5) * 2.4]);
      dotBins.set(key, list);
    }
  }
  const dots: Drawing["dots"] = [];
  for (const [key, list] of dotBins) {
    const [s, b] = key.split(":").map(Number) as [number, number];
    const [front, back] = STRAND_COLORS[s]!;
    dots.push({
      d: list.map(([x, y]) => `M${x.toFixed(1)} ${y.toFixed(1)}h0`).join(""),
      color: b === 2 ? front : back,
      width: [1.2, 1.8, 2.6][b]!,
      opacity: [0.4, 0.7, 0.95][b]!,
    });
  }

  // The ten rungs, one per dimension, avoiding the strand crossings.
  const rungPositions = [0.065, 0.15, 0.235, 0.35, 0.43, 0.51, 0.59, 0.69, 0.79, 0.885];
  const rungs: Drawing["rungs"] = rungPositions.map((t, k) => {
    const a = point(1, t);
    const b = point(-1, t);
    const n = 34;
    let d = "";
    for (let i = 0; i < n; i++) {
      d += `M${(a.x + ((b.x - a.x) * i) / (n - 1) + (rnd() - 0.5) * 1.2).toFixed(1)} ${(a.y + ((b.y - a.y) * i) / (n - 1) + (rnd() - 0.5) * 1.2).toFixed(1)}h0`;
    }
    return {
      d,
      line: `M${a.x.toFixed(1)} ${a.y.toFixed(1)}L${b.x.toFixed(1)} ${b.y.toFixed(1)}`,
      color: colors[k % colors.length]!,
    };
  });

  const slivers: Drawing["slivers"] = Array.from({ length: 80 }, () => ({
    x: 120 + rnd() * 300,
    y: 90 + rnd() * 740,
    w: [6, 10, 18, 34, 60][Math.floor(rnd() * 5)]!,
    h: [1, 2, 2, 3][Math.floor(rnd() * 4)]!,
    c: ["#5AB6FF", "#F472D0", "#79DFE8", "#B69CFF"][Math.floor(rnd() * 4)]!,
    o: 0.12 + rnd() * 0.4,
  }));

  return { slivers, rungs, ribbons, dots };
}

export function LandingDNA({ categories, onExplore }: Props) {
  const colors = useMemo(() => categories.map((c) => c.color), [categories]);
  const drawing = useMemo(() => buildDrawing(colors), [colors]);

  return (
    <section className="landing" aria-labelledby="landing-title">
      <svg
        className="landing__dna"
        viewBox={`0 0 ${W} ${H}`}
        preserveAspectRatio="xMidYMid meet"
        role="img"
        aria-label="Illustrative scheme of a double helix with ten rungs, one for each urban dimension. The drawing represents no values."
      >
        <defs>
          <filter id="dna-glow" x="-30%" y="-30%" width="160%" height="160%">
            <feGaussianBlur stdDeviation="6" />
          </filter>
        </defs>
        {drawing.slivers.map((s, i) => (
          <rect key={i} x={s.x} y={s.y} width={s.w} height={s.h} fill={s.c} opacity={s.o} />
        ))}
        <g filter="url(#dna-glow)" opacity="0.5">
          {drawing.ribbons.slice(0, 560).map((r, i) => (
            <path key={i} d={r.d} stroke={r.color} strokeWidth="0.7" fill="none" opacity={r.opacity} />
          ))}
        </g>
        {drawing.ribbons.map((r, i) => (
          <path key={i} d={r.d} stroke={r.color} strokeWidth="0.7" fill="none" opacity={r.opacity} />
        ))}
        {drawing.dots.map((d, i) => (
          <path
            key={i}
            d={d.d}
            stroke={d.color}
            strokeWidth={d.width}
            strokeLinecap="round"
            fill="none"
            opacity={d.opacity}
          />
        ))}
        <g filter="url(#dna-glow)" opacity="0.9">
          {drawing.rungs.map((r, i) => (
            <path key={i} d={r.d} stroke={r.color} strokeWidth="3.4" strokeLinecap="round" fill="none" />
          ))}
        </g>
        {drawing.rungs.map((r, i) => (
          <g key={i}>
            <path d={r.line} stroke={r.color} strokeWidth="0.7" opacity="0.55" fill="none" />
            <path d={r.d} stroke={r.color} strokeWidth="3.4" strokeLinecap="round" fill="none" />
          </g>
        ))}
      </svg>

      <div className="landing__copy">
        <h1 id="landing-title">
          The Moreless
          <br />
          City
        </h1>
        <p className="landing__lead">Reading the spatial structure of cities.</p>
        <button type="button" className="cta" onClick={onExplore}>
          Explore the cities
        </button>
      </div>

      <p className="landing__foot">
        <span>11 cities · 10 dimensions</span>
        <span>Illustrative scheme — the shape does not represent values</span>
      </p>
    </section>
  );
}
