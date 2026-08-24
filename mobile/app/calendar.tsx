import { useEffect, useState } from "react";
import { useRouter } from "expo-router";
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { getCalendarMonth } from "../src/api/client";
import type { CalendarDaySummary } from "../src/api/types";
import { monthKey, todayKey } from "../src/dateUtils";

const WEEKDAY_LABELS = ["S", "M", "T", "W", "T", "F", "S"];

export default function CalendarScreen() {
  const router = useRouter();
  const now = new Date();
  const [year, setYear] = useState(now.getFullYear());
  const [month, setMonth] = useState(now.getMonth()); // 0-indexed
  const [days, setDays] = useState<CalendarDaySummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setLoading(true);
    setError(null);
    getCalendarMonth(monthKey(year, month))
      .then(setDays)
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load"))
      .finally(() => setLoading(false));
  }, [year, month]);

  function shiftMonth(delta: number) {
    let m = month + delta;
    let y = year;
    if (m < 0) {
      m = 11;
      y -= 1;
    } else if (m > 11) {
      m = 0;
      y += 1;
    }
    setMonth(m);
    setYear(y);
  }

  const firstOfMonth = new Date(year, month, 1);
  const startWeekday = firstOfMonth.getDay();
  const blanks = Array.from({ length: startWeekday });

  return (
    <SafeAreaView style={styles.container} edges={["top"]}>
      <View style={styles.header}>
        <Pressable onPress={() => router.back()} hitSlop={12}>
          <Text style={styles.close}>✕</Text>
        </Pressable>
        <Text style={styles.title}>
          {firstOfMonth.toLocaleDateString(undefined, { month: "long", year: "numeric" })}
        </Text>
        <View style={{ width: 24 }} />
      </View>

      <View style={styles.monthNav}>
        <Pressable onPress={() => shiftMonth(-1)}>
          <Text style={styles.nav}>‹ prev</Text>
        </Pressable>
        <Pressable onPress={() => shiftMonth(1)}>
          <Text style={styles.nav}>next ›</Text>
        </Pressable>
      </View>

      {loading ? (
        <ActivityIndicator style={{ marginTop: 40 }} />
      ) : error ? (
        <Text style={styles.error}>{error}</Text>
      ) : (
        <ScrollView contentContainerStyle={styles.grid}>
          {WEEKDAY_LABELS.map((d, i) => (
            <Text key={`h${i}`} style={styles.weekday}>
              {d}
            </Text>
          ))}
          {blanks.map((_, i) => (
            <View key={`b${i}`} style={styles.cell} />
          ))}
          {days.map((day) => {
            const dayNum = Number(day.date.split("-")[2]);
            const isToday = day.date === todayKey();
            return (
              <Pressable
                key={day.date}
                style={[styles.cell, isToday && styles.cellToday]}
                onPress={() => router.push({ pathname: "/", params: { date: day.date } })}
              >
                <Text style={[styles.cellNum, isToday && styles.cellNumToday]}>{dayNum}</Text>
                {day.total > 0 && (
                  <View style={styles.dotsRow}>
                    {day.done > 0 && <View style={[styles.dot, { backgroundColor: "#059669" }]} />}
                    {day.pending > 0 && <View style={[styles.dot, { backgroundColor: "#2563eb" }]} />}
                    {day.skipped > 0 && <View style={[styles.dot, { backgroundColor: "#dc2626" }]} />}
                  </View>
                )}
              </Pressable>
            );
          })}
        </ScrollView>
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: "#fff" },
  header: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    paddingHorizontal: 16,
    paddingTop: 8,
  },
  close: { fontSize: 20, color: "#6b7280" },
  title: { fontSize: 17, fontWeight: "700", color: "#111827" },
  monthNav: { flexDirection: "row", justifyContent: "space-between", paddingHorizontal: 20, paddingVertical: 10 },
  nav: { color: "#2563eb", fontWeight: "600" },
  error: { color: "#dc2626", padding: 16, textAlign: "center" },
  grid: { flexDirection: "row", flexWrap: "wrap", paddingHorizontal: 8 },
  weekday: { width: "14.28%", textAlign: "center", color: "#9ca3af", fontSize: 12, marginBottom: 6 },
  cell: {
    width: "14.28%",
    aspectRatio: 1,
    alignItems: "center",
    justifyContent: "center",
    marginBottom: 4,
  },
  cellToday: { backgroundColor: "#eff6ff", borderRadius: 999 },
  cellNum: { fontSize: 14, color: "#111827" },
  cellNumToday: { fontWeight: "700", color: "#2563eb" },
  dotsRow: { flexDirection: "row", gap: 3, marginTop: 3 },
  dot: { width: 5, height: 5, borderRadius: 3 },
});
