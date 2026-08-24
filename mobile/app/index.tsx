import { useCallback, useEffect, useState } from "react";
import { useLocalSearchParams, useRouter } from "expo-router";
import {
  ActivityIndicator,
  FlatList,
  Pressable,
  RefreshControl,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { getDay } from "../src/api/client";
import { TaskDetailModal } from "../src/components/TaskDetailModal";
import { TaskRow } from "../src/components/TaskRow";
import type { DayResponse, Task } from "../src/api/types";
import { addDays, formatDayHeader, todayKey } from "../src/dateUtils";

export default function DayScreen() {
  const params = useLocalSearchParams<{ date?: string }>();
  const router = useRouter();
  const [date, setDate] = useState(params.date ?? todayKey());
  const [data, setData] = useState<DayResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedTask, setSelectedTask] = useState<Task | null>(null);

  useEffect(() => {
    if (params.date && params.date !== date) {
      setDate(params.date);
    }
    // only react when the incoming param actually changes
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [params.date]);

  const load = useCallback(async (d: string) => {
    setError(null);
    try {
      const result = await getDay(d);
      setData(result);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load");
    }
  }, []);

  useEffect(() => {
    setLoading(true);
    load(date).finally(() => setLoading(false));
  }, [date, load]);

  async function onRefresh() {
    setRefreshing(true);
    await load(date);
    setRefreshing(false);
  }

  function handleSaved(updated: Task) {
    setData((prev) =>
      prev ? { ...prev, tasks: prev.tasks.map((t) => (t.id === updated.id ? updated : t)) } : prev
    );
  }

  return (
    <SafeAreaView style={styles.container} edges={["top"]}>
      <View style={styles.header}>
        <Pressable onPress={() => setDate((d) => addDays(d, -1))} hitSlop={12}>
          <Text style={styles.nav}>‹</Text>
        </Pressable>
        <Text style={styles.headerTitle} numberOfLines={1}>
          {formatDayHeader(date)}
        </Text>
        <Pressable onPress={() => setDate((d) => addDays(d, 1))} hitSlop={12}>
          <Text style={styles.nav}>›</Text>
        </Pressable>
      </View>

      <View style={styles.toolbar}>
        <Pressable onPress={() => setDate(todayKey())}>
          <Text style={styles.toolbarLink}>Today</Text>
        </Pressable>
        <View style={styles.toolbarRight}>
          <Pressable onPress={() => router.push("/calendar")}>
            <Text style={styles.toolbarLink}>📅 Calendar</Text>
          </Pressable>
          <Pressable onPress={() => router.push("/settings")}>
            <Text style={styles.toolbarLink}>⚙️</Text>
          </Pressable>
        </View>
      </View>

      {data?.last_agent_run?.status === "canvas_session_expired" && (
        <View style={styles.banner}>
          <Text style={styles.bannerText}>
            Canvas session expired — run save_canvas_session.py on the server to reconnect.
          </Text>
        </View>
      )}

      {loading ? (
        <ActivityIndicator style={{ marginTop: 40 }} />
      ) : error ? (
        <Text style={styles.error}>{error}</Text>
      ) : (
        <FlatList
          data={data?.tasks ?? []}
          keyExtractor={(t) => String(t.id)}
          renderItem={({ item }) => <TaskRow task={item} onPress={() => setSelectedTask(item)} />}
          refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} />}
          contentContainerStyle={{ paddingVertical: 12 }}
          ListEmptyComponent={<Text style={styles.empty}>Nothing scheduled.</Text>}
        />
      )}

      <TaskDetailModal task={selectedTask} onClose={() => setSelectedTask(null)} onSaved={handleSaved} />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: "#f9fafb" },
  header: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    paddingHorizontal: 16,
    paddingTop: 8,
  },
  nav: { fontSize: 28, color: "#111827", paddingHorizontal: 12 },
  headerTitle: { flex: 1, textAlign: "center", fontSize: 17, fontWeight: "700", color: "#111827" },
  toolbar: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    paddingHorizontal: 16,
    paddingVertical: 10,
  },
  toolbarRight: { flexDirection: "row", gap: 20 },
  toolbarLink: { color: "#2563eb", fontWeight: "600" },
  banner: { backgroundColor: "#fef3c7", padding: 10, marginHorizontal: 16, borderRadius: 8, marginBottom: 4 },
  bannerText: { color: "#92400e", fontSize: 12 },
  error: { color: "#dc2626", padding: 16, textAlign: "center" },
  empty: { textAlign: "center", color: "#9ca3af", marginTop: 40 },
});
