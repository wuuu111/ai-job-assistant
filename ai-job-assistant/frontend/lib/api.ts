export type User = {
  id: string;
  email: string;
  full_name: string;
  plan: string;
  credits: number;
};

export type Resume = {
  id: string;
  title: string;
  raw_text?: string;
  parsed_json: Record<string, unknown>;
  is_default: boolean;
  created_at: string;
};

export type Job = {
  id: string;
  company_name: string;
  job_title: string;
  location?: string | null;
  job_url?: string | null;
  raw_jd: string;
  parsed_json: Record<string, unknown>;
  required_skills: string[];
  preferred_skills: string[];
  responsibilities: string[];
  created_at: string;
};

export type MatchReport = {
  id: string;
  match_score: number;
  missing_keywords: string[];
  strengths: string[];
  weaknesses: string[];
  suggestions: string[];
};

export type Generation = {
  id: string;
  resume_id: string;
  job_id: string;
  type: string;
  status: "pending" | "running" | "success" | "failed";
  output?: string | null;
  error_message?: string | null;
  created_at: string;
};

export type Application = {
  id: string;
  job_id: string;
  status: string;
  applied_at?: string | null;
  deadline?: string | null;
  interview_date?: string | null;
  notes?: string | null;
};

export type AgentStep = {
  id: string;
  node_name: string;
  status: string;
  input_summary: Record<string, unknown>;
  output_summary: Record<string, unknown>;
  latency_ms?: number | null;
  error_message?: string | null;
  created_at: string;
};

export type AgentArtifact = {
  id: string;
  type: string;
  name: string;
  data: Record<string, unknown>;
  created_at: string;
};

export type AgentRun = {
  id: string;
  resume_id: string;
  mode: string;
  status: string;
  input_json: Record<string, unknown>;
  summary: Record<string, unknown>;
  error_message?: string | null;
  created_at: string;
  updated_at: string;
  steps?: AgentStep[];
  artifacts?: AgentArtifact[];
};

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

export function getToken() {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem("access_token");
}

export function setToken(token: string) {
  window.localStorage.setItem("access_token", token);
}

export function clearToken() {
  window.localStorage.removeItem("access_token");
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers);
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (!(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  const response = await fetch(`${API_BASE_URL}${path}`, { ...options, headers });
  if (response.status === 401) {
    clearToken();
    if (typeof window !== "undefined") window.location.href = "/login";
  }
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: "Request failed" }));
    throw new Error(error.detail || "Request failed");
  }
  return response.json();
}

export const api = {
  register: (data: { email: string; password: string; full_name: string }) =>
    request<User>("/api/auth/register", { method: "POST", body: JSON.stringify(data) }),
  login: (data: { email: string; password: string }) =>
    request<{ access_token: string }>("/api/auth/login", { method: "POST", body: JSON.stringify(data) }),
  me: () => request<User>("/api/auth/me"),
  getProfile: () => request<Record<string, unknown> | null>("/api/users/profile"),
  updateProfile: (data: Record<string, unknown>) =>
    request<Record<string, unknown>>("/api/users/profile", { method: "PUT", body: JSON.stringify(data) }),
  listResumes: () => request<Resume[]>("/api/resumes"),
  uploadResume: (data: FormData) => request<Resume>("/api/resumes/upload", { method: "POST", body: data }),
  listJobs: () => request<Job[]>("/api/jobs"),
  getJob: (id: string) => request<Job>(`/api/jobs/${id}`),
  createJob: (data: Partial<Job> & { company_name: string; job_title: string; raw_jd: string }) =>
    request<Job>("/api/jobs", { method: "POST", body: JSON.stringify(data) }),
  runMatch: (data: { resume_id: string; job_id: string }) =>
    request<MatchReport>("/api/match", { method: "POST", body: JSON.stringify(data) }),
  createGeneration: (data: { resume_id: string; job_id: string; type: string }) =>
    request<{ generation_id: string; status: string }>("/api/generations", {
      method: "POST",
      body: JSON.stringify(data)
    }),
  getGeneration: (id: string) => request<Generation>(`/api/generations/${id}`),
  listApplications: () => request<Application[]>("/api/applications"),
  createApplication: (data: Partial<Application> & { job_id: string }) =>
    request<Application>("/api/applications", { method: "POST", body: JSON.stringify(data) }),
  updateApplication: (id: string, data: Partial<Application>) =>
    request<Application>(`/api/applications/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  createBatchAgentRun: (data: { resume_id: string; job_urls: string[] }) =>
    request<{ run_id: string; status: string }>("/api/agent-runs/batch-job-triage", {
      method: "POST",
      body: JSON.stringify(data)
    }),
  listAgentRuns: () => request<AgentRun[]>("/api/agent-runs"),
  getAgentRun: (id: string) => request<AgentRun>(`/api/agent-runs/${id}`),
  confirmAgentRun: (id: string, data: { candidate_ids: string[] }) =>
    request<{ run_id: string; status: string; created_application_ids: string[] }>(`/api/agent-runs/${id}/confirm`, {
      method: "POST",
      body: JSON.stringify(data)
    })
};
