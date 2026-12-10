import { StyleSheet, Text, View } from "react-native";

import { colors } from "../theme";

// react-native-maps has no web version: the map view is phone-only.
export default function StationMap() {
  return (
    <View style={styles.box}>
      <Text style={styles.text}>The map is available in the phone app.</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  box: { flex: 1, alignItems: "center", justifyContent: "center", padding: 24 },
  text: { color: colors.muted, fontSize: 15 },
});
