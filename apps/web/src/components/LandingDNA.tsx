/**
 * Landing con la struttura DNA.
 *
 * Il disegno è decorativo e quindi etichettato "Schema illustrativo": le bande
 * non codificano valori e la loro altezza non va letta come un dato. Le dieci
 * categorie restano identificate da etichetta e colore, non dal solo colore.
 */

import { useMemo } from "react";
import { useStore } from "../data/store";
import type { Category } from "../data/types";

interface Props {
  categories: Category[];
  onExplore: () => void;
}

/** Posizioni deterministiche: nessun valore casuale che somigli a un dato. */
function bandGeometry(index: number, total: number) {
  const t = index / Math.max(1, total - 1);
  const phase = t * Math.PI * 2;
  return {
    y: 60 + t * 520,
    amplitude: 92 + Math.sin(phase) * 26,
    phase,
  };
}

export function LandingDNA({ categories, onExplore }: Props) {
  const manifest = useStore((state) => state.release?.manifest ?? null);

  const strands = useMemo(() => {
    const rows = 28;
    return Array.from({ length: rows }, (_, index) => {
      const t = index / (rows - 1);
      const angle = t * Math.PI * 3;
      return {
        y: 40 + t * 560,
        left: 300 - Math.sin(angle) * 150,
        right: 300 + Math.sin(angle) * 150,
      };
    });
  }, []);

  return (
    <section className="landing" aria-labelledby="landing-title">
      <div className="landing__intro">
        <p className="landing__eyebrow">Versione 1.0 · metodo {manifest?.method_version ?? "—"}</p>
        <h1 id="landing-title">The Moreless City</h1>
        <p className="landing__lead">
          Uno strumento per leggere la spazialità urbana di undici città
          attraverso dieci dimensioni e settanta indicatori. Non è un progetto di
          data art: dove il dato manca, l'interfaccia lo dichiara e ne spiega il
          motivo.
        </p>
        <ul className="landing__facts">
          <li>
            <strong>{manifest?.counts.cities ?? 11}</strong> città
          </li>
          <li>
            <strong>{manifest?.counts.categories ?? 10}</strong> dimensioni
          </li>
          <li>
            <strong>{manifest?.counts.indicators ?? 70}</strong> indicatori
          </li>
          <li>
            <strong>{manifest?.counts.records_with_value ?? 0}</strong> valori pubblicati
          </li>
        </ul>
        <button type="button" className="button button--primary" onClick={onExplore}>
          Esplora
        </button>
        {manifest ? <p className="landing__disclaimer">{manifest.disclaimer}</p> : null}
      </div>

      <figure className="landing__figure">
        <svg
          className="dna"
          viewBox="0 0 600 620"
          role="img"
          aria-label="Schema illustrativo di una struttura a doppia elica con dieci bande, una per dimensione urbana. Il disegno non rappresenta valori."
        >
          <g className="dna__strands" aria-hidden="true">
            {strands.map((strand, index) => (
              <line
                key={index}
                x1={strand.left}
                y1={strand.y}
                x2={strand.right}
                y2={strand.y}
                strokeWidth={1}
              />
            ))}
            <path
              d={strands.map((s, i) => `${i === 0 ? "M" : "L"}${s.left},${s.y}`).join(" ")}
              fill="none"
              strokeWidth={1.5}
            />
            <path
              d={strands.map((s, i) => `${i === 0 ? "M" : "L"}${s.right},${s.y}`).join(" ")}
              fill="none"
              strokeWidth={1.5}
            />
          </g>

          <g className="dna__bands">
            {categories.map((category, index) => {
              const geometry = bandGeometry(index, categories.length);
              return (
                <g key={category.key}>
                  <rect
                    x={300 - geometry.amplitude / 2}
                    y={geometry.y}
                    width={geometry.amplitude}
                    height={6}
                    rx={3}
                    fill={category.color}
                  />
                  <text x={300 + geometry.amplitude / 2 + 14} y={geometry.y + 7}>
                    {category.id} {category.name}
                  </text>
                </g>
              );
            })}
          </g>
        </svg>
        <figcaption>
          Schema illustrativo. Le bande identificano le dieci dimensioni; la
          geometria non codifica valori e non deriva da dati.
        </figcaption>
      </figure>
    </section>
  );
}
