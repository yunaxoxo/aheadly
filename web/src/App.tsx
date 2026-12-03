import { useEffect, useRef, useState } from "react";
import { Pause, Play } from "lucide-react";
import { poll, type Snapshot } from "./api";
import { clock } from "./format";
import { EventLog } from "./components/EventLog";
import { Stats } from "./components/Stats";
import { Timeline } from "./components/Timeline";
import type { TelemetryEvent } from "./types";

const EVERY_MS = 1000;

/** Event types grouped the way a reader filters them. */
const GROUPS: [string, TelemetryEvent["type"][]][] = [
  ["All", []],
  ["Answered early", ["hit", "wait_hit"]],
  ["Waste and writes", ["wasted", "cancel", "epoch"]],
  ["Server calls", ["call", "miss"]],
  ["Speculation", ["speculate", "width", "passthrough"]],
];

export function App() {
  const [snap, setSnap] = useState<Snapshot | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [group, setGroup] = useState(0);
  const [paused, setPaused] = useState<Snapshot | null>(null);
  const cursor = useRef(0);

  useEffect(() => {
    let alive = true;
    let current: Snapshot | null = null;
    const tick = async () => {
      try {
        const { snapshot, next } = await poll(current, cursor.current);
        if (!alive) return;
        current = snapshot;
        cursor.current = next;
        setSnap(snapshot);
        if (snapshot.summary.source === "live") setTimeout(tick, EVERY_MS);
      } catch (e) {
        if (alive) setError(String(e));
      }
    };
    void tick();
    return () => {
      alive = false;
    };
  }, []);

  if (error)
    return (
      <main className="shell">
        <div className="problem" role="alert">
          <p>The cockpit could not read the session: {error}</p>
          <button type="button" onClick={() => location.reload()}>Try again</button>
        </div>
      </main>
    );
  if (!snap) return <main className="shell" aria-busy="true" />;

  const live = snap.summary.source === "live";
  const { summary: s, events } = paused ?? snap;
  const types = GROUPS[group]![1];
  const shown = types.length ? events.filter((e) => types.includes(e.type)) : events;

  return (
    <main className="shell">
      <header className="top">
        <h1><img className="mark" src="./mark.svg" alt="" width={22} height={22} />aheadly <span>cockpit</span></h1>
        <p className="clock num" aria-label={`Session length ${clock(events.at(-1)?.t ?? 0)}`}>
          <span>session</span>{clock(events.at(-1)?.t ?? 0)}
        </p>
        <p className="source" role="status">
          {s.source === "sample" ? (
            <>Sample data · run <code>aheadly cockpit session.jsonl</code> for yours</>
          ) : (
            `Live · ${s.trace}${paused ? " · paused" : ""}`
          )}
        </p>
      </header>
      <div className="intro">
      <p className="lede">
        aheadly sits between an AI agent and its tools. While the agent thinks, it runs the read-only call the agent
        will probably make next, so the answer is ready when asked. A write throws every guess away.
      </p>
      <Stats s={s} />
      </div>
      {s.passthrough && <p className="notice">Passing traffic through unchanged: {s.passthrough}</p>}
      <section aria-labelledby="tl-h" className="panel">
        <h2 id="tl-h">The session, as it happened</h2>
        <Timeline events={events} live={live && !paused} />
      </section>
      <div className="pair">
        <section aria-labelledby="t-h" className="panel">
          <h2 id="t-h">By tool</h2>
          <p className="sub">Most answered early first</p>
          <table aria-labelledby="t-h">
            <thead>
              <tr><th scope="col" className="sr">rank</th><th scope="col">tool</th><th scope="col">early</th><th scope="col">server</th><th scope="col">missed</th></tr>
            </thead>
            <tbody>
              {Object.entries(s.tools)
                .map(([tool, c]) => [tool, c, (c.hit ?? 0) + (c.wait_hit ?? 0)] as const)
                .sort((a, b) => b[2] - a[2] || a[0].localeCompare(b[0]))
                .map(([tool, c, early], i) => (
                <tr key={tool}>
                  <td className="rank num">{i + 1}</td>
                  <th scope="row">{tool}</th>
                  <td className="num early">{early}</td>
                  <td className="num">{c.call ?? 0}</td>
                  <td className="num">{c.miss ?? 0}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
        <section aria-labelledby="e-h" className="panel">
          <div className="events-head">
            <h2 id="e-h">
              Events <span className="count">newest {Math.min(200, shown.length)} of {shown.length}</span>
            </h2>
            {live && (
              <button type="button" onClick={() => setPaused(paused ? null : snap)}>
                {paused ? <Play aria-hidden="true" /> : <Pause aria-hidden="true" />}
                {paused ? "Resume" : "Pause"}
              </button>
            )}
          </div>
          <div className="chips" role="group" aria-label="Show events">
            {GROUPS.map(([label], i) => (
              <button key={label} type="button" aria-pressed={i === group} onClick={() => setGroup(i)}>{label}</button>
            ))}
          </div>
          <p className="legend">
            <span className="key" data-k="gain">answered early</span>
            <span className="key" data-k="waste">unused or cancelled</span>
            <span className="key" data-k="write">a write</span>
            <span className="key" data-k="other">everything else</span>
          </p>
          <EventLog events={shown} />
        </section>
      </div>
    </main>
  );
}
