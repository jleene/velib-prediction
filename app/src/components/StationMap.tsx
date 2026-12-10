import MapView, { Marker } from "react-native-maps";
import { StyleSheet } from "react-native";

import { Station } from "../api";
import { levelColor } from "../theme";

type Props = {
  stations: Station[];
  location: { lat: number; lon: number } | null;
  onSelect: (s: Station) => void;
};

export default function StationMap({ stations, location, onSelect }: Props) {
  const center = location ?? { lat: 48.8566, lon: 2.3522 };
  return (
    <MapView
      style={StyleSheet.absoluteFill}
      showsUserLocation
      initialRegion={{
        latitude: center.lat,
        longitude: center.lon,
        latitudeDelta: 0.02,
        longitudeDelta: 0.02,
      }}
    >
      {stations.map((s) => (
        <Marker
          key={s.id}
          coordinate={{ latitude: s.lat, longitude: s.lon }}
          pinColor={levelColor(s.bikes, s.in_service)}
          title={s.name}
          description={`${s.bikes} bikes · ${s.docks} docks`}
          onCalloutPress={() => onSelect(s)}
        />
      ))}
    </MapView>
  );
}
