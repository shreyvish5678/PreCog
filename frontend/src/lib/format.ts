export function formatPercent(value: number | undefined | null) {
  const safe = typeof value === "number" ? value : 0;
  return `${Math.round(safe * 100)}%`;
}

export function formatScore(value: number | undefined | null) {
  const safe = typeof value === "number" ? value : 0;
  return safe.toFixed(3);
}

export function prettyJson(value: unknown) {
  return JSON.stringify(value, null, 2);
}
