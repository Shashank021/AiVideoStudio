export interface User {
  id: string;
  email: string;
  full_name: string;
  is_active: boolean;
  created_at: string;
}

export interface ProjectSettings {
  id: string;
  project_id: string;
  default_orientation: "landscape" | "portrait";
  default_format: "short" | "long";
  default_duration_sec: number;
  auto_retry_limit: number;
  automation_mode: "manual" | "semi_auto" | "autonomous";
  preferred_llm_provider: string;
  preferred_tts_provider: string;
  preferred_image_provider: string;
  preferred_video_provider: string;
  extra_config: Record<string, unknown>;
  updated_at: string;
}

export interface Project {
  id: string;
  owner_id: string;
  name: string;
  description: string;
  brand_name: string;
  industry: string;
  target_audience: string;
  preferred_language: string;
  content_tone: string;
  brand_colors: string[];
  logo_url: string;
  social_platforms: string[];
  content_objectives: string;
  is_archived: boolean;
  created_at: string;
  updated_at: string;
  settings?: ProjectSettings | null;
}

export interface MediaAsset {
  id: string;
  project_id: string;
  name: string;
  media_type: "video" | "image" | "audio" | "thumbnail" | "brand";
  storage_bucket: string;
  storage_key: string;
  mime_type: string;
  size_bytes: number;
  status: string;
  version: number;
  production_mode: string;
  metadata_json: Record<string, unknown>;
  created_at: string;
  updated_at: string;
  download_url?: string | null;
}

export interface ProviderInfo {
  provider_id: string;
  name: string;
  category: string;
  tier: "free" | "self_hosted" | "paid";
  is_available: boolean;
  requires_auth: boolean;
  auth_configured: boolean;
  usage_limits: Record<string, unknown>;
  cost_info: string;
  capabilities: string[];
  max_input_size: string;
  max_output_size: string;
  operational_status: "online" | "degraded" | "quota_exceeded" | "offline" | "unconfigured";
  notes: string;
}

export interface SystemHealth {
  status: string;
  timestamp: string;
  architecture: string;
  database: {
    connected: boolean;
    mode: string;
    error: string | null;
  };
  storage: {
    provider: string;
    configured: boolean;
    bucket: string;
  };
  providers: {
    total: number;
    online: number;
  };
}

export interface DashboardData {
  metrics: {
    total_projects: number;
    total_videos_generated: number;
    active_production_jobs: number;
    videos_awaiting_approval: number;
    published_videos: number;
    failed_tasks: number;
    waiting_for_resources: number;
  };
  notifications: Array<{
    id: string;
    level: string;
    title: string;
    message: string;
    is_read: boolean;
    created_at: string;
  }>;
  recent_events: Array<{
    id: string;
    event_type: string;
    severity: string;
    source: string;
    message: string;
    created_at: string;
  }>;
}
