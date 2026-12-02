import { ms, pct } from "../format";
import type { Summary } from "../types";

/** The session in four figures: what speculation saved and what it cost, side by side, then how often and what reset it. */
export function Stats({ s }: { s: Summary }) {
  const served = s.hits + s.wait_hits;
  const items: [string, string, string, "gain" | "waste" | undefined][] = [
    ["Time saved", ms(s.saved_ms), "server time the client did not wait for", "gain"],
    ["Time spent on unused guesses", ms(s.wasted_ms), `${s.wasted} of ${s.speculations} speculations went unused`, "waste"],
    ["Answered early", `${served} of ${s.calls}`, `${s.hits} ready, ${s.wait_hits} still running · ${pct(s.hit_rate)} of reads`, undefined],
    ["Writes", String(s.epochs), "each one discarded every speculation in flight", undefined],
  ];
  return (
    <dl className="stats">
      {items.map(([label, value, note, tone]) => (
        <div key={label} data-tone={tone}>
          <dt>{label}</dt>
          <dd className="num">{value}</dd>
          <dd className="note">{note}</dd>
        </div>
      ))}
    </dl>
  );
}
