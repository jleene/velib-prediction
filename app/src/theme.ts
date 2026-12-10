export const colors = {
  bg: "#F6F7F9",
  card: "#FFFFFF",
  text: "#14181F",
  muted: "#6B7280",
  border: "#E5E7EB",
  accent: "#0F766E",
  bikes: "#0F766E",
  docks: "#CBD5E1",
  good: "#16A34A",
  low: "#D97706",
  none: "#DC2626",
  off: "#9CA3AF",
};

/** Traffic-light colour for a number of available bikes (or docks). */
export function levelColor(n: number, inService = true): string {
  if (!inService) return colors.off;
  if (n === 0) return colors.none;
  if (n <= 2) return colors.low;
  return colors.good;
}

/** Distance in metres between two points (haversine). */
export function distance(lat1: number, lon1: number, lat2: number, lon2: number): number {
  const r = 6371000;
  const rad = Math.PI / 180;
  const dLat = (lat2 - lat1) * rad;
  const dLon = (lon2 - lon1) * rad;
  const a = Math.sin(dLat / 2) ** 2 + Math.cos(lat1 * rad) * Math.cos(lat2 * rad) * Math.sin(dLon / 2) ** 2;
  return 2 * r * Math.asin(Math.sqrt(a));
}

export function formatDistance(m: number): string {
  return m < 1000 ? `${Math.round(m / 10) * 10} m` : `${(m / 1000).toFixed(1)} km`;
}

export function formatHorizon(min: number): string {
  if (min < 60) return `in ${min} min`;
  if (min < 1440) return `in ${min / 60} h`;
  return "tomorrow";
}
