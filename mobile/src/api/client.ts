import Constants from "expo-constants";
import * as SecureStore from "expo-secure-store";

import type {
  CalendarDaySummary,
  DayResponse,
  NewTaskPayload,
  Task,
  TaskUpdatePayload,
} from "./types";

const extra = (Constants.expoConfig?.extra ?? {}) as {
  apiBaseUrl?: string;
  apiToken?: string;
};

const SERVER_URL_KEY = "server_base_url";
const SERVER_TOKEN_KEY = "server_token";

export async function getServerConfig(): Promise<{ baseUrl: string; token: string }> {
  const baseUrl = (await SecureStore.getItemAsync(SERVER_URL_KEY)) ?? extra.apiBaseUrl ?? "";
  const token = (await SecureStore.getItemAsync(SERVER_TOKEN_KEY)) ?? extra.apiToken ?? "";
  return { baseUrl, token };
}

export async function setServerConfig(baseUrl: string, token: string): Promise<void> {
  await SecureStore.setItemAsync(SERVER_URL_KEY, baseUrl);
  await SecureStore.setItemAsync(SERVER_TOKEN_KEY, token);
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const { baseUrl, token } = await getServerConfig();
  if (!baseUrl) {
    throw new Error("Server URL not configured yet. Set it in Settings.");
  }
  const res = await fetch(`${baseUrl.replace(/\/$/, "")}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
      ...(options.headers ?? {}),
    },
  });
  if (!res.ok) {
    const text = await res.text().catch(() => "");
    throw new Error(`${res.status} ${res.statusText}${text ? `: ${text}` : ""}`);
  }
  return (await res.json()) as T;
}

export function getDay(date: string): Promise<DayResponse> {
  return request<DayResponse>(`/days/${date}`);
}

export function getCalendarMonth(month: string): Promise<CalendarDaySummary[]> {
  return request<CalendarDaySummary[]>(`/calendar?month=${month}`);
}

export function createTask(payload: NewTaskPayload): Promise<Task> {
  return request<Task>("/tasks", { method: "POST", body: JSON.stringify(payload) });
}

export function updateTask(id: number, payload: TaskUpdatePayload): Promise<Task> {
  return request<Task>(`/tasks/${id}`, { method: "PATCH", body: JSON.stringify(payload) });
}

export function registerDevice(expoPushToken: string): Promise<unknown> {
  return request("/devices", {
    method: "POST",
    body: JSON.stringify({ expo_push_token: expoPushToken }),
  });
}

export function triggerAgentRun(kind: string = "manual"): Promise<unknown> {
  return request(`/agent/run?kind=${kind}`, { method: "POST" });
}
