import { useEffect } from "react";
import * as Notifications from "expo-notifications";
import { Stack, useRouter } from "expo-router";
import { GestureHandlerRootView } from "react-native-gesture-handler";
import { SafeAreaProvider } from "react-native-safe-area-context";

import { registerDevice } from "../src/api/client";
import { registerForPushNotificationsAsync } from "../src/notifications";

export default function RootLayout() {
  const router = useRouter();

  useEffect(() => {
    registerForPushNotificationsAsync()
      .then((token) => {
        if (token) return registerDevice(token);
      })
      .catch(() => {
        // best-effort: settings may not be configured yet on first launch
      });
  }, []);

  const lastResponse = Notifications.useLastNotificationResponse();
  useEffect(() => {
    if (lastResponse?.actionIdentifier === Notifications.DEFAULT_ACTION_IDENTIFIER) {
      const url = lastResponse.notification.request.content.data?.url;
      if (typeof url === "string") {
        router.push(url as never);
      }
    }
  }, [lastResponse, router]);

  return (
    <GestureHandlerRootView style={{ flex: 1 }}>
      <SafeAreaProvider>
        <Stack screenOptions={{ headerShown: false }}>
          <Stack.Screen name="index" />
          <Stack.Screen name="calendar" />
          <Stack.Screen name="settings" options={{ presentation: "modal" }} />
        </Stack>
      </SafeAreaProvider>
    </GestureHandlerRootView>
  );
}
