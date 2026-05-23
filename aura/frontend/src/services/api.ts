const API_BASE = "http://127.0.0.1:8742";

class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const url = `${API_BASE}${endpoint}`;
  const config: RequestInit = {
    headers: {
      "Content-Type": "application/json",
      ...options.headers,
    },
    ...options,
  };

  const response = await fetch(url, config);

  if (!response.ok) {
    const text = await response.text();
    throw new ApiError(response.status, text || response.statusText);
  }

  return response.json();
}

export const api = {
  // Health & Status
  health: () => request<{ status: string }>("/api/system/health"),
  status: () => request<any>("/api/system/status"),

  // Chat / Commands
  sendCommand: (text: string, requireConfirmation = true) =>
    request<any>("/api/chat/command", {
      method: "POST",
      body: JSON.stringify({ text, require_confirmation: requireConfirmation }),
    }),

  confirmCommand: (commandId: string) =>
    request<any>(`/api/chat/confirm/${commandId}`, { method: "POST" }),

  cancelCommand: (commandId: string) =>
    request<any>(`/api/chat/cancel/${commandId}`, { method: "POST" }),

  // Voice
  transcribeAudio: async (audioBlob: Blob) => {
    const formData = new FormData();
    formData.append("file", audioBlob, "audio.wav");
    const response = await fetch(`${API_BASE}/api/voice/transcribe`, {
      method: "POST",
      body: formData,
    });
    if (!response.ok) throw new ApiError(response.status, await response.text());
    return response.json();
  },

  speakText: (text: string) =>
    request<any>(`/api/voice/speak?text=${encodeURIComponent(text)}`, {
      method: "POST",
    }),

  // Automation
  launchApp: (name: string) =>
    request<any>(`/api/automation/launch?name=${encodeURIComponent(name)}`, {
      method: "POST",
    }),

  closeApp: (name: string) =>
    request<any>(`/api/automation/close?name=${encodeURIComponent(name)}`, {
      method: "POST",
    }),

  executeCommand: (command: string) =>
    request<any>(
      `/api/automation/execute?command=${encodeURIComponent(command)}`,
      { method: "POST" }
    ),

  browserNavigate: (url: string) =>
    request<any>(
      `/api/automation/browser/navigate?url=${encodeURIComponent(url)}`,
      { method: "POST" }
    ),

  browserSearch: (query: string, engine = "google") =>
    request<any>(
      `/api/automation/browser/search?query=${encodeURIComponent(query)}&engine=${engine}`,
      { method: "POST" }
    ),

  // Memory
  getRecentCommands: (limit = 20) =>
    request<any[]>(`/api/memory/commands/recent?limit=${limit}`),

  getStats: () => request<any>("/api/memory/stats"),

  getPreferences: () => request<any[]>("/api/memory/preferences"),

  // Workflows
  getWorkflows: () => request<any[]>("/api/workflows/"),

  createWorkflow: (data: {
    name: string;
    description: string;
    steps: { action: string; target?: string; params?: Record<string, any> }[];
    triggers?: string[];
  }) =>
    request<any>("/api/workflows/", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  // Windows
  listWindows: () => request<any>("/api/automation/windows"),
  screenInfo: () => request<any>("/api/automation/screen"),
};

export function getWsUrl(): string {
  const base = API_BASE.replace(/^http/, "ws");
  return `${base}/ws`;
}
