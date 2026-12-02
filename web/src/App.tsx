import { useEffect, useRef, useState } from "react";
import { poll, type Snapshot } from "./api";
import { EventLog } from "./components/EventLog";
import { Stats } from "./components/Stats";
import { WidthChart } from "./components/WidthChart";

const EVERY_MS = 1000;

export function App() {
  const [snap, setSnap] = useState<Snapshot | null>(null);
  const [error, setError] = useState<string | null>(null);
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

  if (error) return <main className="shell"><p role="alert">{error}</p></main>;
  if (!snap) return <main className="shell" aria-busy="true" />;
  const { summary: s, events } = snap;

  return (
    <main className="shell">
      <header className="top">
        <h1><img className="mark" src="./favicon.svg" alt="" width={22} height={22} />foresight <span>cockpit</span></h1>
        <p className="source" role="status">
          {s.source === "sample" ? (
            <>Sample data · run <code>foresight cockpit session.jsonl</code> for yours</>
          ) : (
            `Live · ${s.trace}`
          )}
        </p>
      </header>
      {s.passthrough && <p className="notice">Passing traffic through unchanged: {s.passthrough}</p>}
      <Stats s={s} />
      <div className="pair">
        <section aria-labelledby="w-h">
          <h2 id="w-h">Speculation width</h2>
          <WidthChart events={events} />
          <h2 id="t-h">By tool</h2>
          <table aria-labelledby="t-h">
            <thead>
              <tr><th scope="col">tool</th><th scope="col">server</th><th scope="col">early</th><th scope="col">missed</th></tr>
            </thead>
            <tbody>
              {Object.entries(s.tools).map(([tool, c]) => (
                <tr key={tool}>
                  <th scope="row">{tool}</th>
                  <td className="num">{c.call ?? 0}</td>
                  <td className="num">{(c.hit ?? 0) + (c.wait_hit ?? 0)}</td>
                  <td className="num">{c.miss ?? 0}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
        <section aria-labelledby="e-h">
          <h2 id="e-h">
            Events <span className="count">newest {Math.min(200, events.length)} of {events.length}</span>
          </h2>
          <p className="legend">
            <span className="key" data-k="gain">answered early</span>
            <span className="key" data-k="waste">unused, cancelled or a write</span>
            <span className="key" data-k="other">everything else</span>
          </p>
          <EventLog events={events} />
        </section>
      </div>
    </main>
  );
}
