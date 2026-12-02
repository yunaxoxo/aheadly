import { ms, pct } from "../format";
import type { Summary } from "../types";

/** The session in seven numbers, each with what it means. */
export function Stats({ s }: { s: Summary }) {
  const served = s.hits + s.wait_hits;
  const items: [string, string, string][] = [
    ["Calls", String(s.calls), "tool calls the client made"],
    ["Answered early", `${served}`, `${s.hits} ready, ${s.wait_hits} still running · ${pct(s.hit_rate)} of reads`],
    ["Time saved", ms(s.saved_ms), "server time the client did not wait for"],
    ["Speculated", String(s.speculations), `${s.wasted} unused · ${ms(s.wasted_ms)} of server work`],
    ["Writes", String(s.epochs), "each one discarded every speculation in flight"],
    ["Width now", s.width === null ? "—" : `K = ${s.width}`, "speculations launched after each call"],
  ];
  return (
    <dl className="stats">
      {items.map(([label, value, note]) => (
        <div key={label}>
          <dt>{label}</dt>
          <dd className="num">{value}</dd>
          <dd className="note">{note}</dd>
        </div>
      ))}
    </dl>
  );
}
