import { useCallback, useEffect, useMemo, useState } from "react";
import {
  ActivityIndicator,
  FlatList,
  Platform,
  Pressable,
  RefreshControl,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";
import * as Location from "expo-location";
import type { NativeStackScreenProps } from "@react-navigation/native-stack";

import { fetchStations, Station } from "../api";
import StationMap from "../components/StationMap";
import { colors, distance, formatDistance, levelColor } from "../theme";
import type { RootStack } from "../../App";

type Props = NativeStackScreenProps<RootStack, "Stations">;
type Coords = { lat: number; lon: number };

export default function StationsScreen({ navigation }: Props) {
  const [stations, setStations] = useState<Station[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [query, setQuery] = useState("");
  const [location, setLocation] = useState<Coords | null>(null);
  const [mode, setMode] = useState<"list" | "map">("list");

  const load = useCallback(async () => {
    setLoading(true);
    try {
      setStations((await fetchStations()).stations);
      setError(null);
    } catch (e) {
      setError(String(e));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
    (async () => {
      const { status } = await Location.requestForegroundPermissionsAsync();
      if (status !== "granted") return;
      const pos = await Location.getCurrentPositionAsync({});
      setLocation({ lat: pos.coords.latitude, lon: pos.coords.longitude });
    })().catch(() => {});
  }, [load]);

  const rows = useMemo(() => {
    const q = query.trim().toLowerCase();
    const list = stations
      .filter((s) => !q || s.name.toLowerCase().includes(q))
      .map((s) => ({
        ...s,
        dist: location ? distance(location.lat, location.lon, s.lat, s.lon) : null,
      }));
    return list.sort((a, b) =>
      a.dist !== null && b.dist !== null ? a.dist - b.dist : a.name.localeCompare(b.name),
    );
  }, [stations, query, location]);

  const open = (s: Station) => navigation.navigate("Station", { id: s.id, name: s.name });

  return (
    <View style={styles.screen}>
      <View style={styles.bar}>
        <TextInput
          style={styles.search}
          placeholder="Search a station"
          placeholderTextColor={colors.muted}
          value={query}
          onChangeText={setQuery}
          autoCorrect={false}
        />
        {Platform.OS !== "web" && (
          <Pressable style={styles.toggle} onPress={() => setMode(mode === "list" ? "map" : "list")}>
            <Text style={styles.toggleText}>{mode === "list" ? "Map" : "List"}</Text>
          </Pressable>
        )}
      </View>

      {error && (
        <Pressable onPress={load} style={styles.error}>
          <Text style={styles.errorText}>Can't reach the API. Tap to retry.</Text>
        </Pressable>
      )}

      {loading && stations.length === 0 ? (
        <ActivityIndicator style={{ marginTop: 40 }} color={colors.accent} />
      ) : mode === "map" ? (
        <View style={{ flex: 1 }}>
          <StationMap stations={rows} location={location} onSelect={open} />
        </View>
      ) : (
        <FlatList
          data={rows}
          keyExtractor={(s) => s.id}
          refreshControl={<RefreshControl refreshing={loading} onRefresh={load} />}
          contentContainerStyle={{ paddingBottom: 24 }}
          renderItem={({ item }) => (
            <Pressable style={styles.row} onPress={() => open(item)}>
              <View style={[styles.dot, { backgroundColor: levelColor(item.bikes, item.in_service) }]} />
              <View style={{ flex: 1 }}>
                <Text style={styles.name} numberOfLines={1}>{item.name}</Text>
                <Text style={styles.meta}>
                  {item.in_service
                    ? `${item.mechanical ?? "?"} mechanical · ${item.ebike ?? "?"} e-bikes`
                    : "Out of service"}
                  {item.dist !== null ? ` · ${formatDistance(item.dist)}` : ""}
                </Text>
              </View>
              <View style={styles.counts}>
                <Text style={styles.count}>{item.bikes}</Text>
                <Text style={styles.countLabel}>bikes</Text>
              </View>
              <View style={styles.counts}>
                <Text style={styles.count}>{item.docks}</Text>
                <Text style={styles.countLabel}>docks</Text>
              </View>
            </Pressable>
          )}
        />
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.bg },
  bar: { flexDirection: "row", gap: 8, padding: 12 },
  search: {
    flex: 1, backgroundColor: colors.card, borderRadius: 10, paddingHorizontal: 12,
    paddingVertical: 10, fontSize: 16, color: colors.text, borderWidth: 1, borderColor: colors.border,
  },
  toggle: { backgroundColor: colors.accent, borderRadius: 10, paddingHorizontal: 14, justifyContent: "center" },
  toggleText: { color: "#fff", fontWeight: "600" },
  error: { marginHorizontal: 12, marginBottom: 8, padding: 12, borderRadius: 10, backgroundColor: "#FEE2E2" },
  errorText: { color: colors.none },
  row: {
    flexDirection: "row", alignItems: "center", gap: 12, backgroundColor: colors.card,
    marginHorizontal: 12, marginBottom: 8, padding: 14, borderRadius: 12,
  },
  dot: { width: 10, height: 10, borderRadius: 5 },
  name: { fontSize: 16, fontWeight: "600", color: colors.text },
  meta: { fontSize: 13, color: colors.muted, marginTop: 2 },
  counts: { alignItems: "center", minWidth: 44 },
  count: { fontSize: 18, fontWeight: "700", color: colors.text },
  countLabel: { fontSize: 11, color: colors.muted },
});
