import { ms, pct } from "../format";
import type { Summary } from "../types";

/** The session in seven numbers, each with what it means. */
export function Stats({ s }: { s: Summary }) {
  const served = s.hits + s.wait_hits;
  // The two figures that say whether foresight helped come first and larger; the counts follow.
  const items: [string, string, string, boolean][] = [
    ["Time saved", ms(s.saved_ms), "server time the client did not wait for", true],
    ["Answered early", `${served}`, `${s.hits} ready, ${s.wait_hits} still running · ${pct(s.hit_rate)} of reads`, true],
    ["Calls", String(s.calls), "tool calls the client made", false],
    ["Speculated", String(s.speculations), `${s.wasted} unused · ${ms(s.wasted_ms)} of server work`, false],
    ["Writes", String(s.epochs), "each one discarded every speculation in flight", false],
    ["Width now", s.width === null ? "—" : `K = ${s.width}`, "speculations launched after each call", false],
  ];
  return (
    <dl className="stats">
      {items.map(([label, value, note, hero]) => (
        <div key={label} data-hero={hero || undefined}>
          <dt>{label}</dt>
          <dd className="num">{value}</dd>
          <dd className="note">{note}</dd>
        </div>
      ))}
    </dl>
  );
}
