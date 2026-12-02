import { clock } from "../format";
import type { TelemetryEvent } from "../types";

const W = 640;
const H = 120;
const PAD = 24;

/** Speculation width K over session time, as a step line. Write epochs are ticks along the floor. */
export function WidthChart({ events }: { events: TelemetryEvent[] }) {
  const widths = events.filter((e) => e.type === "width" && e.width !== undefined);
  const epochs = events.filter((e) => e.type === "epoch");
  const end = events.at(-1)?.t ?? 0;
  if (widths.length === 0 || end === 0) return <p className="empty">No width changes recorded yet.</p>;

  const x = (t: number) => PAD + (t / end) * (W - 2 * PAD);
  const y = (k: number) => H - PAD - (k / 3) * (H - 2 * PAD);
  let d = "";
  widths.forEach((e, i) => {
    d += i === 0 ? `M${x(e.t)},${y(e.width!)}` : `H${x(e.t)}V${y(e.width!)}`;
  });
  d += `H${x(end)}`;

  return (
    <figure className="chart">
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`Width over ${clock(end)}: from ${widths[0]!.width} to ${widths.at(-1)!.width}`}>
        {[0, 1, 2, 3].map((k) => (
          <g key={k}>
            <line x1={PAD} x2={W - PAD} y1={y(k)} y2={y(k)} className="grid" />
            <text x={PAD - 8} y={y(k) + 4} className="axis" textAnchor="end">{k}</text>
          </g>
        ))}
        {epochs.map((e, i) => (
          <line key={i} x1={x(e.t)} x2={x(e.t)} y1={H - PAD} y2={H - PAD + 6} className="epoch" />
        ))}
        <path d={d} className="step" />
        <text x={W - PAD} y={H - 4} className="axis" textAnchor="end">{clock(end)}</text>
      </svg>
      <figcaption>Width K over the session. Ticks below the axis are writes.</figcaption>
    </figure>
  );
}
