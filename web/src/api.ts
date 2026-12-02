import sample from "./sample.json";
import type { Summary, TelemetryEvent } from "./types";

const SAMPLE = sample as unknown as { summary: Summary; events: TelemetryEvent[] };

async function getJson<T>(url: string): Promise<T> {
  const response = await fetch(url, { headers: { Accept: "application/json" } });
  if (!(response.headers.get("content-type") ?? "").includes("application/json")) {
    throw new TypeError("no cockpit server here");
  }
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  return (await response.json()) as T;
}

export interface Snapshot {
  summary: Summary;
  events: TelemetryEvent[];
}

/** One poll. The first failure to reach a server switches the page to the bundled sample for good. */
export async function poll(previous: Snapshot | null, after: number): Promise<{ snapshot: Snapshot; next: number }> {
  if (previous?.summary.source === "sample") return { snapshot: previous, next: after };
  try {
    const [summary, page] = await Promise.all([
      getJson<Summary>("api/summary"),
      getJson<{ next: number; events: TelemetryEvent[] }>(`api/events?after=${after}`),
    ]);
    const events = [...(previous?.events ?? []), ...page.events].slice(-2000);
    return { snapshot: { summary, events }, next: page.next };
  } catch (error) {
    if (error instanceof TypeError) return { snapshot: SAMPLE, next: 0 };
    throw error;
  }
}
