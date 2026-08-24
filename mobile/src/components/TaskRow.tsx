import { Pressable, StyleSheet, Text, View } from "react-native";

import type { Task } from "../api/types";
import { formatTime } from "../dateUtils";
import { CATEGORY_META } from "./categoryMeta";

const STATUS_LABEL: Record<Task["status"], string> = {
  pending: "",
  done: "✓ done",
  skipped: "✗ skipped",
};

export function TaskRow({ task, onPress }: { task: Task; onPress: () => void }) {
  const meta = CATEGORY_META[task.category];
  return (
    <Pressable onPress={onPress} style={[styles.row, { borderLeftColor: meta.color }]}>
      <View style={styles.timeCol}>
        <Text style={styles.time}>{formatTime(task.start_time)}</Text>
        <Text style={styles.timeMuted}>{formatTime(task.end_time)}</Text>
      </View>
      <View style={styles.body}>
        <Text style={styles.title}>
          {meta.emoji} {task.title}
        </Text>
        {task.status !== "pending" && (
          <Text style={[styles.status, { color: meta.color }]}>{STATUS_LABEL[task.status]}</Text>
        )}
        {!!task.note && (
          <Text style={styles.note} numberOfLines={2}>
            {task.note}
          </Text>
        )}
      </View>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  row: {
    flexDirection: "row",
    borderLeftWidth: 4,
    backgroundColor: "#fff",
    borderRadius: 10,
    padding: 12,
    marginHorizontal: 16,
    marginVertical: 6,
    shadowColor: "#000",
    shadowOpacity: 0.05,
    shadowRadius: 4,
    shadowOffset: { width: 0, height: 1 },
    elevation: 1,
  },
  timeCol: { width: 76, marginRight: 10 },
  time: { fontSize: 13, fontWeight: "600", color: "#111827" },
  timeMuted: { fontSize: 12, color: "#9ca3af" },
  body: { flex: 1 },
  title: { fontSize: 15, fontWeight: "600", color: "#111827" },
  status: { fontSize: 12, marginTop: 2, fontWeight: "600" },
  note: { fontSize: 12, color: "#6b7280", marginTop: 4 },
});
