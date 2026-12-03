import type {
  DashboardData,
  MediaAsset,
  Project,
  ProjectSettings,
  ProviderInfo,
  SystemHealth,
  User,
} from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";
const TOKEN_KEY = "avs_access_token";

export function getStoredToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(TOKEN_KEY);
}

export function setStoredToken(token: string | null): void {
  if (typeof window === "undefined") return;
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

async function apiFetch<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string> | undefined),
  };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const errBody = await res.json();
      if (errBody?.detail) detail = String(errBody.detail);
    } catch {
      // ignore non-JSON error
    }
    throw new Error(detail);
  }

  if (res.status === 204) {
    return undefined as T;
  }
  return res.json() as Promise<T>;
}

export const api = {
  auth: {
    register: (email: string, password: string, full_name: string) =>
      apiFetch<{ access_token: string; user: User }>("/auth/register", {
        method: "POST",
        body: JSON.stringify({ email, password, full_name }),
      }),
    login: (email: string, password: string) =>
      apiFetch<{ access_token: string; user: User }>("/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      }),
    me: () => apiFetch<User>("/auth/me"),
  },
  projects: {
    list: (includeArchived = false, search = "") => {
      const params = new URLSearchParams();
      if (includeArchived) params.set("include_archived", "true");
      if (search.trim()) params.set("search", search.trim());
      const qs = params.toString();
      return apiFetch<Project[]>(`/projects${qs ? `?${qs}` : ""}`);
    },
    get: (id: string) => apiFetch<Project>(`/projects/${id}`),
    create: (data: Partial<Project> & { name: string }) =>
      apiFetch<Project>("/projects", {
        method: "POST",
        body: JSON.stringify(data),
      }),
    update: (id: string, data: Partial<Project>) =>
      apiFetch<Project>(`/projects/${id}`, {
        method: "PUT",
        body: JSON.stringify(data),
      }),
    updateSettings: (id: string, data: Partial<ProjectSettings>) =>
      apiFetch<ProjectSettings>(`/projects/${id}/settings`, {
        method: "PUT",
        body: JSON.stringify(data),
      }),
    delete: (id: string) =>
      apiFetch<void>(`/projects/${id}`, {
        method: "DELETE",
      }),
  },
  media: {
    listForProject: (projectId: string) => apiFetch<MediaAsset[]>(`/media/project/${projectId}`),
    requestUploadUrl: (payload: {
      project_id: string;
      filename: string;
      mime_type: string;
      size_bytes: number;
      media_type: MediaAsset["media_type"];
    }) =>
      apiFetch<{
        media_id: string;
        storage_bucket: string;
        storage_key: string;
        signed_url: string | null;
        storage_configured: boolean;
        message: string;
      }>("/media/upload-url", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    completeUpload: (mediaId: string) =>
      apiFetch<MediaAsset>(`/media/${mediaId}/complete`, { method: "POST" }),
  },
  system: {
    health: () => apiFetch<SystemHealth>("/system/health"),
    providers: () =>
      apiFetch<{
        free_first_policy: boolean;
        never_auto_switch_to_paid: boolean;
        providers: ProviderInfo[];
      }>("/system/providers"),
    dashboard: () => apiFetch<DashboardData>("/system/dashboard"),
    events: () =>
      apiFetch<
        Array<{
          id: string;
          event_type: string;
          severity: string;
          source: string;
          message: string;
          details: Record<string, unknown>;
          created_at: string;
        }>
      >("/system/events"),
  },
  agents: {
    list: () =>
      apiFetch<
        Array<{
          agent_id: string;
          agent_name: string;
          responsibility: string;
          retry_limit: number;
          last_status: string;
          last_run_at: string | null;
          last_error: string | null;
        }>
      >("/agents"),
    executions: () =>
      apiFetch<
        Array<{
          id: string;
          agent_id: string;
          agent_name: string;
          provider_id: string;
          status: string;
          error_message: string;
          started_at: string;
          completed_at: string | null;
        }>
      >("/agents/executions"),
    supervisorScan: () =>
      apiFetch<{ execution_id: string; status: string; report: Record<string, unknown> }>(
        "/agents/supervisor/scan",
        { method: "POST" }
      ),
    testLlm: (provider_id: string, prompt: string) =>
      apiFetch<{ provider_id: string; model: string; text: string }>("/agents/test-llm", {
        method: "POST",
        body: JSON.stringify({ provider_id, prompt }),
      }),
    botStatus: () =>
      apiFetch<{
        enabled: boolean;
        is_running: boolean;
        interval_seconds: number;
        cycles_completed: number;
        last_run_at: string | null;
        last_summary: string;
        learned_profile: Record<string, unknown>;
      }>("/agents/bot/status"),
    botToggle: () =>
      apiFetch<{ enabled: boolean; last_summary: string }>("/agents/bot/toggle", {
        method: "POST",
      }),
    botRunNow: () =>
      apiFetch<{
        enabled: boolean;
        cycles_completed: number;
        last_summary: string;
        learned_profile: Record<string, unknown>;
      }>("/agents/bot/run-now", { method: "POST" }),
  },
  research: {
    analyzeVideo: (payload: {
      project_id: string;
      source_url: string;
      title?: string;
      transcript?: string;
      provider_id?: string;
    }) =>
      apiFetch<{
        video_source_id: string;
        analysis_report_id: string;
        title: string;
        analysis: Record<string, unknown>;
        provider_warning: string;
      }>("/research/analyze-video", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    start: (payload: { project_id: string; topic: string; provider_id?: string }) =>
      apiFetch<{
        research_report_id: string;
        trend_report_id: string;
        topic: string;
        summary: string;
        sources_count: number;
        verified_signals_count: number;
        provider_warning: string;
      }>("/research/start", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    forProject: (projectId: string) =>
      apiFetch<{
        video_analyses: Array<{
          id: string;
          central_topic: string;
          opening_hook: string;
          report: Record<string, unknown>;
          created_at: string;
        }>;
        research_reports: Array<{
          id: string;
          topic: string;
          summary: string;
          sources: Array<{ id: string; title: string; url: string; publisher: string }>;
          created_at: string;
        }>;
        trend_reports: Array<{
          id: string;
          subject: string;
          verified_signals: Array<{ title: string; url: string; publisher: string; observed_at: string }>;
          ai_predictions: string[];
          created_at: string;
        }>;
      }>(`/research/project/${projectId}`),
  },
  studio: {
    listJobs: (projectId: string) =>
      apiFetch<
        Array<{
          id: string;
          workflow_state: string;
          current_step: string;
          error_message: string;
          checkpoint: Record<string, unknown>;
          created_at: string;
        }>
      >(`/studio/jobs/project/${projectId}`),
    createJob: (project_id: string, topic: string) =>
      apiFetch<{ id: string; workflow_state: string }>("/studio/jobs", {
        method: "POST",
        body: JSON.stringify({ project_id, topic }),
      }),
    generateIdeas: (
      jobId: string,
      topic: string,
      research_summary = "",
      provider_id = "code_template"
    ) =>
      apiFetch<{
        job_id: string;
        workflow_state: string;
        ideas: Array<{ id: string; title: string; hook: string; format_type: string }>;
      }>(`/studio/jobs/${jobId}/ideas`, {
        method: "POST",
        body: JSON.stringify({ topic, research_summary, provider_id }),
      }),
    selectIdea: (ideaId: string) =>
      apiFetch<{ idea_id: string; is_selected: boolean }>(`/studio/ideas/${ideaId}/select`, {
        method: "POST",
      }),
    generateScript: (
      jobId: string,
      payload: {
        idea_id?: string;
        title: string;
        format_type: "short" | "long";
        orientation: "landscape" | "portrait";
        duration_sec: number;
        language: string;
        provider_id?: string;
      }
    ) =>
      apiFetch<{
        script_id: string;
        workflow_state: string;
        opening_hook: string;
        scenes: Array<{ scene_number: number; narration: string; visual_prompt: string }>;
      }>(`/studio/jobs/${jobId}/script`, {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    approveScript: (scriptId: string) =>
      apiFetch<{ script_id: string; job_id: string; workflow_state: string; message?: string }>(
        `/studio/scripts/${scriptId}/approve`,
        { method: "POST" }
      ),
    cancelJob: (jobId: string) =>
      apiFetch<{ job_id: string; workflow_state: string }>(`/studio/jobs/${jobId}/cancel`, {
        method: "POST",
      }),
    autoRun: (payload: {
      project_id: string;
      topic: string;
      orientation?: "landscape" | "portrait";
      format_type?: "short" | "long";
      duration_sec?: number;
    }) =>
      apiFetch<{
        job_id: string;
        script_id: string;
        title: string;
        orientation: "landscape" | "portrait";
        format_type: "short" | "long";
        sources_count: number;
        scenes: Array<{
          scene_number: number;
          duration_sec: number;
          narration: string;
          visual_prompt: string;
          on_screen_text: string;
        }>;
      }>("/studio/auto-run", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    fromScript: (payload: {
      project_id: string;
      title: string;
      script_text: string;
      orientation: "landscape" | "portrait";
      format_type?: "short" | "long";
      visual_style: string;
    }) =>
      apiFetch<{
        job_id: string;
        script_id: string;
        title: string;
        orientation: "landscape" | "portrait";
        visual_style: string;
        scenes: Array<{
          scene_number: number;
          duration_sec: number;
          narration: string;
          visual_prompt: string;
          on_screen_text: string;
        }>;
      }>("/studio/from-script", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    stockImages: (topic: string) =>
      apiFetch<Array<{ title: string; url: string }>>(
        `/studio/stock-images?topic=${encodeURIComponent(topic)}`
      ),
  },
  wizard: {
    analyze: (payload: {
      mode: "link" | "script";
      video_url?: string;
      title?: string;
      script_text?: string;
    }) =>
      apiFetch<{
        job_id: string;
        project_id: string;
        title: string;
        analysis: { summary: string; detected_topic: string; hook: string };
        trending: Array<{ title: string; url: string; publisher: string }>;
        suggestions: Array<{
          title: string;
          angle: string;
          format_type: string;
          duration_sec: number;
        }>;
        images: Array<{ title: string; url: string }>;
      }>("/wizard/analyze", { method: "POST", body: JSON.stringify(payload) }),
    prepareVideo: (payload: {
      job_id: string;
      chosen_angle?: string;
      user_instruction?: string;
      visual_style: string;
      orientation: "landscape" | "portrait";
    }) =>
      apiFetch<{
        job_id: string;
        project_id: string;
        script_id: string;
        title: string;
        visual_style: string;
        orientation: "landscape" | "portrait";
        scenes: Array<{
          scene_number: number;
          duration_sec: number;
          narration: string;
          visual_prompt: string;
          on_screen_text: string;
        }>;
      }>("/wizard/prepare-video", { method: "POST", body: JSON.stringify(payload) }),
    revise: (payload: {
      job_id: string;
      feedback: string;
      visual_style?: string;
      orientation?: "landscape" | "portrait";
    }) =>
      apiFetch<{
        job_id: string;
        project_id: string;
        title: string;
        visual_style: string;
        orientation: "landscape" | "portrait";
        scenes: Array<{
          scene_number: number;
          duration_sec: number;
          narration: string;
          visual_prompt: string;
          on_screen_text: string;
        }>;
        applied_note: string;
      }>("/wizard/revise", { method: "POST", body: JSON.stringify(payload) }),
    thumbnails: (jobId: string) =>
      apiFetch<{
        job_id: string;
        title: string;
        thumbnails: Array<{
          id: number;
          headline: string;
          badge: string;
          accent: string;
          bg_image: string | null;
        }>;
      }>(`/wizard/thumbnails?job_id=${encodeURIComponent(jobId)}`, { method: "POST" }),
    masterAgent: () =>
      apiFetch<{
        enabled: boolean;
        is_running: boolean;
        cycles_completed: number;
        last_summary: string;
        learned_profile: Record<string, unknown>;
        monitored_agents: Array<{ id: string; name: string; role: string; status: string }>;
      }>("/wizard/master-agent"),
    trainNow: () =>
      apiFetch<{
        enabled: boolean;
        cycles_completed: number;
        last_summary: string;
      }>("/wizard/master-agent/train", { method: "POST" }),
  },
  publishing: {
    forProject: (projectId: string) =>
      apiFetch<{
        records: Array<{
          id: string;
          platform: string;
          status: string;
          title: string;
          description: string;
          caption: string;
          hashtags: string[];
          pinned_comment: string;
          thumbnail_concepts: string[];
          is_approved: boolean;
          published_url: string;
          error_message: string;
        }>;
        social_accounts: Array<{
          id: string;
          platform: string;
          account_name: string;
          is_connected: boolean;
        }>;
      }>(`/publishing/project/${projectId}`),
    prepare: (payload: {
      project_id: string;
      platform: "youtube" | "instagram";
      title: string;
      summary?: string;
      provider_id?: string;
    }) =>
      apiFetch<{ id: string; status: string; title: string; is_approved: boolean }>(
        "/publishing/prepare",
        { method: "POST", body: JSON.stringify(payload) }
      ),
    approve: (recordId: string) =>
      apiFetch<{ id: string; is_approved: boolean; status: string }>(
        `/publishing/${recordId}/approve`,
        { method: "POST" }
      ),
    publish: (recordId: string) =>
      apiFetch<{ id: string; status: string }>(`/publishing/${recordId}/publish`, {
        method: "POST",
      }),
  },
};
