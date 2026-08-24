export type TaskCategory =
  | "sleep"
  | "run"
  | "workout"
  | "class"
  | "coffee"
  | "assignment"
  | "custom";

export type TaskSource = "fixed" | "agent" | "user";
export type TaskStatus = "pending" | "done" | "skipped";

export interface Task {
  id: number;
  date: string; // YYYY-MM-DD
  start_time: string; // HH:MM:SS
  end_time: string; // HH:MM:SS
  title: string;
  category: TaskCategory;
  source: TaskSource;
  status: TaskStatus;
  note: string | null;
  canvas_url: string | null;
  created_at: string;
  updated_at: string;
}

export interface AgentRun {
  id: number;
  ran_at: string;
  kind: string;
  status: "ok" | "canvas_session_expired" | "error";
  summary: string | null;
}

export interface DayResponse {
  date: string;
  tasks: Task[];
  last_agent_run: AgentRun | null;
}

export interface CalendarDaySummary {
  date: string;
  total: number;
  done: number;
  pending: number;
  skipped: number;
}

export interface NewTaskPayload {
  date: string;
  start_time: string;
  end_time: string;
  title: string;
  category?: TaskCategory;
  note?: string | null;
}

export interface TaskUpdatePayload {
  title?: string;
  start_time?: string;
  end_time?: string;
  status?: TaskStatus;
  note?: string | null;
}
