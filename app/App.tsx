import { NavigationContainer } from "@react-navigation/native";
import { createNativeStackNavigator } from "@react-navigation/native-stack";
import { StatusBar } from "expo-status-bar";

import StationScreen from "./src/screens/StationScreen";
import StationsScreen from "./src/screens/StationsScreen";
import { colors } from "./src/theme";

export type RootStack = {
  Stations: undefined;
  Station: { id: string; name: string };
};

const Stack = createNativeStackNavigator<RootStack>();

export default function App() {
  return (
    <NavigationContainer>
      <StatusBar style="dark" />
      <Stack.Navigator
        screenOptions={{
          headerStyle: { backgroundColor: colors.bg },
          headerShadowVisible: false,
          headerTintColor: colors.accent,
          headerTitleStyle: { color: colors.text },
          contentStyle: { backgroundColor: colors.bg },
        }}
      >
        <Stack.Screen name="Stations" component={StationsScreen} options={{ title: "Vélib forecast" }} />
        <Stack.Screen name="Station" component={StationScreen} options={({ route }) => ({ title: route.params.name })} />
      </Stack.Navigator>
    </NavigationContainer>
  );
}
