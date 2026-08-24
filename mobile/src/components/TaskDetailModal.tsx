import { useEffect, useState } from "react";
import {
  Linking,
  Modal,
  Pressable,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";

import { updateTask } from "../api/client";
import type { Task, TaskStatus } from "../api/types";
import { formatTime } from "../dateUtils";

const STATUS_OPTIONS: { key: TaskStatus; label: string }[] = [
  { key: "pending", label: "Pending" },
  { key: "done", label: "Done" },
  { key: "skipped", label: "Skipped" },
];

export function TaskDetailModal({
  task,
  onClose,
  onSaved,
}: {
  task: Task | null;
  onClose: () => void;
  onSaved: (task: Task) => void;
}) {
  const [status, setStatus] = useState<TaskStatus>("pending");
  const [note, setNote] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (task) {
      setStatus(task.status);
      setNote(task.note ?? "");
      setError(null);
    }
  }, [task]);

  if (!task) return null;

  async function handleSave() {
    setSaving(true);
    setError(null);
    try {
      const updated = await updateTask(task!.id, { status, note });
      onSaved(updated);
      onClose();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to save");
    } finally {
      setSaving(false);
    }
  }

  return (
    <Modal visible transparent animationType="slide" onRequestClose={onClose}>
      <View style={styles.backdrop}>
        <View style={styles.sheet}>
          <Text style={styles.time}>
            {formatTime(task.start_time)} – {formatTime(task.end_time)}
          </Text>
          <Text style={styles.title}>{task.title}</Text>

          {task.canvas_url && (
            <Pressable onPress={() => Linking.openURL(task.canvas_url!)}>
              <Text style={styles.link}>View on Canvas →</Text>
            </Pressable>
          )}

          <View style={styles.statusRow}>
            {STATUS_OPTIONS.map((opt) => (
              <Pressable
                key={opt.key}
                onPress={() => setStatus(opt.key)}
                style={[styles.statusPill, status === opt.key && styles.statusPillActive]}
              >
                <Text style={[styles.statusText, status === opt.key && styles.statusTextActive]}>
                  {opt.label}
                </Text>
              </Pressable>
            ))}
          </View>

          <Text style={styles.label}>Notes for the agent (what happened?)</Text>
          <TextInput
            style={styles.noteInput}
            multiline
            placeholder="e.g. skipped the run, felt tired"
            value={note}
            onChangeText={setNote}
          />

          {error && <Text style={styles.error}>{error}</Text>}

          <View style={styles.actionsRow}>
            <Pressable style={styles.cancelButton} onPress={onClose} disabled={saving}>
              <Text style={styles.cancelText}>Cancel</Text>
            </Pressable>
            <Pressable style={styles.saveButton} onPress={handleSave} disabled={saving}>
              <Text style={styles.saveText}>{saving ? "Saving…" : "Save"}</Text>
            </Pressable>
          </View>
        </View>
      </View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  backdrop: { flex: 1, backgroundColor: "rgba(0,0,0,0.4)", justifyContent: "flex-end" },
  sheet: {
    backgroundColor: "#fff",
    borderTopLeftRadius: 20,
    borderTopRightRadius: 20,
    padding: 20,
    paddingBottom: 32,
  },
  time: { fontSize: 13, color: "#6b7280", marginBottom: 4 },
  title: { fontSize: 20, fontWeight: "700", color: "#111827", marginBottom: 8 },
  link: { color: "#2563eb", marginBottom: 12, fontWeight: "600" },
  statusRow: { flexDirection: "row", gap: 8, marginTop: 8, marginBottom: 16 },
  statusPill: {
    paddingVertical: 8,
    paddingHorizontal: 14,
    borderRadius: 20,
    backgroundColor: "#f3f4f6",
  },
  statusPillActive: { backgroundColor: "#111827" },
  statusText: { color: "#374151", fontWeight: "600" },
  statusTextActive: { color: "#fff" },
  label: { fontSize: 13, color: "#6b7280", marginBottom: 6 },
  noteInput: {
    borderWidth: 1,
    borderColor: "#e5e7eb",
    borderRadius: 10,
    padding: 12,
    minHeight: 80,
    textAlignVertical: "top",
    fontSize: 14,
  },
  error: { color: "#dc2626", marginTop: 10 },
  actionsRow: { flexDirection: "row", justifyContent: "flex-end", gap: 12, marginTop: 20 },
  cancelButton: { paddingVertical: 10, paddingHorizontal: 16 },
  cancelText: { color: "#6b7280", fontWeight: "600" },
  saveButton: { backgroundColor: "#111827", paddingVertical: 10, paddingHorizontal: 20, borderRadius: 10 },
  saveText: { color: "#fff", fontWeight: "700" },
});
