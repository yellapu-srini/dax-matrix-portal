// Thin typed client for the matrix-portal API.
// Auth is cookie-based (opaque httpOnly session set by /api/auth/verify).
// The client just sets `credentials: "include"` — no bearer needed in prod.

const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8080";

export type AppSummary = {
  id: string;
  name: string;
  status: string;
  latest_run_id: string | null;
  created_at: string;
};

export type Subscription = {
  tenant_id: string;
  tier: "free" | "pro" | "team" | "enterprise";
  apps_limit: number;
  allowed_models: string[];
};

export type Me = {
  user: { id: string; email: string; role: "owner" | "member" };
  tenant: { id: string; name: string };
  subscription: Subscription;
};

export type ModelPrefs = {
  tenant_id: string;
  user_id: string;
  prefs: Record<string, string>;
};

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    message: string,
  ) {
    super(message);
  }
}

async function request<T>(
  path: string,
  init: RequestInit = {},
): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init.headers ?? {}),
    },
    credentials: "include",
    cache: "no-store",
  });
  if (!response.ok) {
    const body = await response.text();
    throw new ApiError(response.status, `${response.status}: ${body}`);
  }
  return response.json() as Promise<T>;
}

export const api = {
  me: () => request<Me>("/api/me"),
  requestMagicLink: (email: string) =>
    request<{ status: string }>("/api/auth/magic-link", {
      method: "POST",
      body: JSON.stringify({ email }),
    }),
  logout: () => request<{ status: string }>("/api/auth/logout", { method: "POST" }),
  listApps: () => request<AppSummary[]>("/api/apps"),
  availableModels: () =>
    request<{ models: string[] }>("/api/models/available"),
  getPrefs: () => request<ModelPrefs>("/api/users/me/model_prefs"),
  putPrefs: (prefs: Record<string, string>) =>
    request<ModelPrefs>("/api/users/me/model_prefs", {
      method: "PUT",
      body: JSON.stringify({ prefs }),
    }),
  createApp: (body: {
    name: string;
    prd_title: string;
    prd_markdown: string;
    model_overrides?: Record<string, string>;
  }) =>
    request<AppSummary>("/api/apps", {
      method: "POST",
      body: JSON.stringify(body),
    }),
};

// 11-agent pipeline names — duplicated from matrix's pipeline_definition so
// the UI can render per-agent model pickers without a round-trip. Keep in
// sync with `sdlc/dax-matrix/src/dax_matrix/agents/` in the sibling repo.
export const AGENTS = [
  "prd-interpreter",
  "epic-generator",
  "story-design",
  "architect",
  "developer",
  "reviewer",
  "build-test",
  "quality-assurance",
  "deployment",
  "observability",
  "anomaly-review",
] as const;
