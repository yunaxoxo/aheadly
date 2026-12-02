// Mirrors foresight/telemetry.py and foresight/server.py.

export type EventType =
  | "call" | "hit" | "wait_hit" | "miss" | "speculate" | "wasted" | "cancel" | "epoch" | "width" | "passthrough";

export interface TelemetryEvent {
  t: number;
  type: EventType;
  tool?: string;
  ms?: number;
  saved_ms?: number;
  id?: string;
  reason?: string;
  epoch?: number;
  dropped?: number;
  width?: number;
}

export interface Summary {
  source: "live" | "sample";
  trace: string;
  events: number;
  calls: number;
  hits: number;
  wait_hits: number;
  misses: number;
  hit_rate: number | null;
  speculations: number;
  wasted: number;
  cancelled: number;
  epochs: number;
  saved_ms: number;
  wasted_ms: number;
  width: number | null;
  passthrough: string | null;
  tools: Record<string, Partial<Record<"call" | "hit" | "wait_hit" | "miss", number>>>;
}
