# AI Video Studio — Database Schema

Engine: **Supabase PostgreSQL** (via SQLAlchemy 2.x + Alembic; SQLite fallback only for offline schema/unit tests).

## Phase 1 Core Tables

1. `users` — UUID PK, unique `email`, `full_name`, `hashed_password`, `is_active`, timestamps.
2. `projects` — UUID PK, `owner_id` FK -> `users.id` (CASCADE), `name`, `description`, `brand_name`, `industry`, `target_audience`, `preferred_language`, `content_tone`, `brand_colors` (JSON), `logo_url`, `social_platforms` (JSON), `content_objectives`, `is_archived`, timestamps.
3. `project_settings` — UUID PK, `project_id` FK -> `projects.id` (unique, CASCADE), `default_orientation`, `default_format`, `default_duration_sec`, `auto_retry_limit`, `automation_mode`, preferred provider IDs, `extra_config` (JSON).
4. `media_assets` — UUID PK, `project_id` FK -> `projects.id` (CASCADE), `name`, `media_type`, `storage_bucket`, `storage_key`, `mime_type`, `size_bytes`, `status`, `version`, `production_mode`, `metadata_json` (JSON), timestamps.
5. `production_jobs` — UUID PK, `project_id` FK -> `projects.id` (CASCADE), `workflow_state`, `current_step`, `retry_count`, `error_message`, `checkpoint_json` (JSON), timestamps.
6. `notifications` — UUID PK, `user_id` FK -> `users.id` (CASCADE), `project_id` FK -> `projects.id` (SET NULL), `level`, `title`, `message`, `is_read`, `created_at`.
7. `system_events` — UUID PK, `event_type`, `severity`, `source`, `message`, `details_json` (JSON), `created_at`.
