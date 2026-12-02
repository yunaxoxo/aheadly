import { clock } from "../format";
import type { TelemetryEvent } from "../types";

const W = 1000;

interface Lane {
  label: string;
  note: string;
  draw: (x: (t: number) => number) => React.ReactNode;
}

/**
 * The session on one time axis. Writes are full-height rules through every lane, so you see each one wipe the
 * speculation in flight. Lane labels are HTML, so they stay readable at any width.
 */
export function Timeline({ events, live }: { events: TelemetryEvent[]; live: boolean }) {
  const end = events.at(-1)?.t ?? 0;
  if (end === 0) return <p className="empty">No events yet.</p>;
  const x = (t: number) => (t / end) * W;
  const of = (...types: string[]) => events.filter((e) => types.includes(e.type));
  const writes = of("epoch");
  const ticks = (list: TelemetryEvent[], cls: string, width = 3) =>
    list.map((e, i) => (
      <rect key={i} className={cls} x={x(e.t) - width / 2} y={4} width={width} height={16}>
        <title>{`${clock(e.t)} · ${e.tool ?? e.type}`}</title>
      </rect>
    ));

  const widths = of("width");
  let step = "";
  widths.forEach((e, i) => {
    const y = 22 - (e.width ?? 0) * 6;
    step += i === 0 ? `M${x(e.t)},${y}` : `H${x(e.t)}V${y}`;
  });
  if (widths.length) step += `H${W}`;

  const lanes: Lane[] = [
    { label: "Answered early", note: "a speculation served the call", draw: () => ticks(of("hit", "wait_hit"), "gain") },
    { label: "Asked the server", note: "nothing was ready", draw: () => ticks(of("call"), "plain") },
    {
      label: "Speculated",
      note: "red: finished unused or cancelled",
      draw: () => [...ticks(of("speculate"), "spec", 2), ...ticks(of("wasted", "cancel"), "waste", 2)],
    },
    { label: "Guesses in parallel", note: "K, 0 to 3; falls when guesses miss", draw: () => <path d={step} className="step" /> },
  ];

  return (
    <figure className="timeline">
      {lanes.map((lane) => (
        <div className="lane" key={lane.label}>
          <div className="lane-label">
            <span>{lane.label}</span>
            <span className="lane-note">{lane.note}</span>
          </div>
          <svg viewBox={`0 0 ${W} 24`} preserveAspectRatio="none" aria-hidden="true">
            {writes.map((e, i) => (
              <line key={i} className="write" x1={x(e.t)} x2={x(e.t)} y1={0} y2={24} />
            ))}
            {lane.draw(x)}
          </svg>
        </div>
      ))}
      <div className="lane axis">
        <div className="lane-label"><span className="key">write: everything in flight dropped</span></div>
        <div className="axis-labels num">
          <span>{clock(0)}</span>
          <span>{live ? `now · ${clock(end)}` : clock(end)}</span>
        </div>
      </div>
      <figcaption className="sr">
        Session of {clock(end)}: {of("hit", "wait_hit").length} calls answered early, {of("call").length} asked the server,
        {" "}{writes.length} writes.
      </figcaption>
    </figure>
  );
}
