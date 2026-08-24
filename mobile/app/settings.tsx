import { useEffect, useState } from "react";
import { useRouter } from "expo-router";
import { Pressable, StyleSheet, Text, TextInput, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { getServerConfig, setServerConfig } from "../src/api/client";

export default function SettingsScreen() {
  const router = useRouter();
  const [baseUrl, setBaseUrl] = useState("");
  const [token, setToken] = useState("");
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    getServerConfig().then((cfg) => {
      setBaseUrl(cfg.baseUrl);
      setToken(cfg.token);
    });
  }, []);

  async function handleSave() {
    await setServerConfig(baseUrl.trim(), token.trim());
    setSaved(true);
    setTimeout(() => router.back(), 400);
  }

  return (
    <SafeAreaView style={styles.container}>
      <Text style={styles.heading}>Server settings</Text>

      <Text style={styles.label}>Backend URL</Text>
      <TextInput
        style={styles.input}
        placeholder="https://your-vps-domain.example.com"
        autoCapitalize="none"
        autoCorrect={false}
        value={baseUrl}
        onChangeText={setBaseUrl}
      />

      <Text style={styles.label}>Access token</Text>
      <TextInput
        style={styles.input}
        placeholder="API_BEARER_TOKEN from the backend .env"
        autoCapitalize="none"
        autoCorrect={false}
        secureTextEntry
        value={token}
        onChangeText={setToken}
      />

      <Pressable style={styles.button} onPress={handleSave}>
        <Text style={styles.buttonText}>{saved ? "Saved ✓" : "Save"}</Text>
      </Pressable>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: "#fff", padding: 20 },
  heading: { fontSize: 20, fontWeight: "700", marginBottom: 20, color: "#111827" },
  label: { fontSize: 13, color: "#6b7280", marginBottom: 6, marginTop: 12 },
  input: { borderWidth: 1, borderColor: "#e5e7eb", borderRadius: 10, padding: 12, fontSize: 14 },
  button: { backgroundColor: "#111827", borderRadius: 10, padding: 14, alignItems: "center", marginTop: 24 },
  buttonText: { color: "#fff", fontWeight: "700" },
});
