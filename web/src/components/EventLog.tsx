import { clock, ms } from "../format";
import type { TelemetryEvent } from "../types";

function say(e: TelemetryEvent): string {
  switch (e.type) {
    case "call": return `${e.tool} answered by the server in ${ms(e.ms ?? 0)}`;
    case "hit": return `${e.tool} answered from a finished speculation, ${ms(e.saved_ms ?? 0)} saved`;
    case "wait_hit": return `${e.tool} joined a running speculation, ${ms(e.saved_ms ?? 0)} saved`;
    case "miss": return `${e.tool} was not predicted`;
    case "speculate": return `speculating ${e.tool}`;
    case "wasted": return `${e.tool} speculation went unused (${ms(e.ms ?? 0)})`;
    case "cancel": return `cancelled ${e.id}: ${e.reason}`;
    case "epoch": return `${e.tool} writes: epoch ${e.epoch}, ${e.dropped} in-flight dropped`;
    case "width": return `width set to ${e.width}`;
    case "passthrough": return `passing through: ${e.reason}`;
  }
}

/** The newest events first, in words. */
export function EventLog({ events }: { events: TelemetryEvent[] }) {
  const recent = events.slice(-200).reverse();
  return (
    <ol className="events" tabIndex={0} aria-label="Session events, newest first">
      {recent.map((e, i) => (
        <li key={events.length - i} data-type={e.type}>
          <span className="num">{clock(e.t)}</span>
          <span>{say(e)}</span>
        </li>
      ))}
    </ol>
  );
}
