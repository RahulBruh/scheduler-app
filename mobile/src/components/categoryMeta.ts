import type { TaskCategory } from "../api/types";

export const CATEGORY_META: Record<TaskCategory, { emoji: string; color: string }> = {
  sleep: { emoji: "🌙", color: "#6b7280" },
  run: { emoji: "🏃", color: "#059669" },
  workout: { emoji: "💪", color: "#dc2626" },
  class: { emoji: "📚", color: "#2563eb" },
  coffee: { emoji: "☕", color: "#92400e" },
  assignment: { emoji: "📝", color: "#7c3aed" },
  custom: { emoji: "•", color: "#374151" },
};
