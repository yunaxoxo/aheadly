export const ms = (v: number) => (v >= 1000 ? `${(v / 1000).toFixed(2)} s` : `${v.toFixed(0)} ms`);
export const pct = (v: number | null) => (v === null ? "—" : `${Math.round(v * 100)}%`);
export const clock = (t: number) => {
  const s = Math.floor(t / 1000);
  return `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;
};
