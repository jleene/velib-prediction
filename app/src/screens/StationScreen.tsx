import { useCallback, useEffect, useState } from "react";
import { ActivityIndicator, Pressable, RefreshControl, ScrollView, StyleSheet, Text, View } from "react-native";
import type { NativeStackScreenProps } from "@react-navigation/native-stack";

import { fetchStation, ForecastPoint, Station } from "../api";
import { colors, formatHorizon, levelColor } from "../theme";
import type { RootStack } from "../../App";

type Props = NativeStackScreenProps<RootStack, "Station">;

function timeOf(iso: string) {
  const d = new Date(iso);
  return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

function Bar({ bikes, docks }: { bikes: number; docks: number }) {
  const total = Math.max(bikes + docks, 1);
  return (
    <View style={styles.bar}>
      <View style={{ flex: bikes / total, backgroundColor: colors.bikes }} />
      <View style={{ flex: docks / total, backgroundColor: colors.docks }} />
    </View>
  );
}

export default function StationScreen({ route }: Props) {
  const [station, setStation] = useState<Station | null>(null);
  const [forecast, setForecast] = useState<ForecastPoint[]>([]);
  const [updated, setUpdated] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await fetchStation(route.params.id);
      setStation(res.station);
      setForecast(res.forecast);
      setUpdated(res.updated_at);
      setError(null);
    } catch (e) {
      setError(String(e));
    } finally {
      setLoading(false);
    }
  }, [route.params.id]);

  useEffect(() => {
    load();
  }, [load]);

  if (!station) {
    return (
      <View style={styles.center}>
        {error ? (
          <Pressable onPress={load}><Text style={{ color: colors.none }}>Can't reach the API. Tap to retry.</Text></Pressable>
        ) : (
          <ActivityIndicator color={colors.accent} />
        )}
      </View>
    );
  }

  return (
    <ScrollView
      style={styles.screen}
      contentContainerStyle={{ padding: 16, gap: 16 }}
      refreshControl={<RefreshControl refreshing={loading} onRefresh={load} />}
    >
      <View style={styles.card}>
        <Text style={styles.label}>Now{updated ? ` · ${timeOf(updated)}` : ""}</Text>
        {station.in_service ? (
          <>
            <View style={styles.nowRow}>
              <View style={styles.nowBox}>
                <Text style={[styles.big, { color: levelColor(station.bikes) }]}>{station.bikes}</Text>
                <Text style={styles.muted}>bikes</Text>
              </View>
              <View style={styles.nowBox}>
                <Text style={[styles.big, { color: levelColor(station.docks) }]}>{station.docks}</Text>
                <Text style={styles.muted}>free docks</Text>
              </View>
            </View>
            <Text style={styles.muted}>
              {station.mechanical ?? "?"} mechanical · {station.ebike ?? "?"} e-bikes · {station.capacity} docks in total
            </Text>
          </>
        ) : (
          <Text style={[styles.big, { color: colors.off, fontSize: 22 }]}>Out of service</Text>
        )}
      </View>

      {forecast.length > 0 && (
        <View style={styles.card}>
          <Text style={styles.label}>Forecast</Text>
          {forecast.map((f) => (
            <View key={f.horizon_min} style={styles.fRow}>
              <View style={{ width: 92 }}>
                <Text style={styles.fWhen}>{formatHorizon(f.horizon_min)}</Text>
                <Text style={styles.mutedSmall}>{timeOf(f.time)}</Text>
              </View>
              <View style={{ flex: 1, gap: 4 }}>
                <Bar bikes={f.bikes} docks={f.docks} />
                <Text style={styles.mutedSmall}>~{f.bikes} bikes · ~{f.docks} docks</Text>
              </View>
            </View>
          ))}
          <Text style={[styles.mutedSmall, { marginTop: 8 }]}>
            Estimates from the station's current state and its usual profile for that time.
          </Text>
        </View>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.bg },
  center: { flex: 1, alignItems: "center", justifyContent: "center", backgroundColor: colors.bg },
  card: { backgroundColor: colors.card, borderRadius: 14, padding: 16, gap: 10 },
  label: { fontSize: 13, fontWeight: "600", color: colors.muted, textTransform: "uppercase", letterSpacing: 0.5 },
  nowRow: { flexDirection: "row", gap: 12 },
  nowBox: { flex: 1, backgroundColor: colors.bg, borderRadius: 12, padding: 12, alignItems: "center" },
  big: { fontSize: 36, fontWeight: "800" },
  muted: { color: colors.muted, fontSize: 14 },
  mutedSmall: { color: colors.muted, fontSize: 12 },
  fRow: { flexDirection: "row", alignItems: "center", gap: 12, paddingVertical: 6 },
  fWhen: { fontSize: 15, fontWeight: "600", color: colors.text },
  bar: { height: 10, borderRadius: 5, overflow: "hidden", flexDirection: "row", backgroundColor: colors.docks },
});
