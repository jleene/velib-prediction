// Client for the forecast API (src/api.py in the repo root).
// Set EXPO_PUBLIC_API_URL to reach it from a phone, e.g. http://192.168.1.20:8000
export const API_URL = process.env.EXPO_PUBLIC_API_URL ?? "http://localhost:8000";

export type Station = {
  id: string;
  name: string;
  lat: number;
  lon: number;
  capacity: number;
  bikes: number;
  mechanical: number | null;
  ebike: number | null;
  docks: number;
  in_service: boolean;
  fill_rate: number | null;
};

export type ForecastPoint = {
  horizon_min: number;
  time: string;
  fill_rate: number;
  bikes: number;
  docks: number;
};

async function get<T>(path: string): Promise<T> {
  const res = await fetch(`${API_URL}${path}`);
  if (!res.ok) throw new Error(`${res.status} on ${path}`);
  return res.json() as Promise<T>;
}

export const fetchStations = () =>
  get<{ updated_at: string; stations: Station[] }>("/stations");

export const fetchStation = (id: string) =>
  get<{ updated_at: string; station: Station; forecast: ForecastPoint[] }>(
    `/stations/${encodeURIComponent(id)}`,
  );
