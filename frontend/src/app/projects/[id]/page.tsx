"use client";

import React, { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { ArrowLeft, Save } from "lucide-react";
import { api } from "@/lib/api";
import type { MediaAsset, Project } from "@/lib/types";

export default function ProjectWorkspacePage() {
  const params = useParams<{ id: string }>();
  const projectId = params.id;

  const [project, setProject] = useState<Project | null>(null);
  const [media, setMedia] = useState<MediaAsset[]>([]);
  const [orientation, setOrientation] = useState<"landscape" | "portrait">("landscape");
  const [format, setFormat] = useState<"short" | "long">("short");
  const [duration, setDuration] = useState(60);
  const [automation, setAutomation] = useState<"manual" | "semi_auto" | "autonomous">("semi_auto");
  const [savedMsg, setSavedMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!projectId) return;
    Promise.all([api.projects.get(projectId), api.media.listForProject(projectId)])
      .then(([p, m]) => {
        setProject(p);
        setMedia(m);
        if (p.settings) {
          setOrientation(p.settings.default_orientation);
          setFormat(p.settings.default_format);
          setDuration(p.settings.default_duration_sec);
          setAutomation(p.settings.automation_mode);
        }
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load project"));
  }, [projectId]);

  const handleSaveSettings = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavedMsg(null);
    try {
      await api.projects.updateSettings(projectId, {
        default_orientation: orientation,
        default_format: format,
        default_duration_sec: duration,
        automation_mode: automation,
      });
      setSavedMsg("Project workflow settings saved.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save settings");
    }
  };

  if (error) {
    return (
      <div className="space-y-4">
        <Link href="/projects" className="inline-flex items-center gap-1.5 text-xs text-sky-400">
          <ArrowLeft className="h-3.5 w-3.5" /> Back to Projects
        </Link>
        <div className="rounded-xl border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-300">
          {error}
        </div>
      </div>
    );
  }

  if (!project) {
    return <div className="text-sm text-zinc-400">Loading project workspace...</div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div className="space-y-1">
          <Link href="/projects" className="inline-flex items-center gap-1.5 text-xs text-sky-400 hover:underline">
            <ArrowLeft className="h-3.5 w-3.5" /> All Projects
          </Link>
          <h1 className="text-2xl font-semibold tracking-tight">{project.name}</h1>
          <p className="text-sm text-zinc-400">
            {project.brand_name || "No Brand"} · {project.industry || "General"} · Tone: {project.content_tone}
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="rounded-xl border border-zinc-800/80 bg-zinc-900/50 p-5 space-y-4">
          <h2 className="text-sm font-semibold text-zinc-200">Isolated Project Profile</h2>
          <dl className="grid grid-cols-2 gap-3 text-xs">
            <div>
              <dt className="text-zinc-500">Language</dt>
              <dd className="text-zinc-200 mt-0.5">{project.preferred_language}</dd>
            </div>
            <div>
              <dt className="text-zinc-500">Target Audience</dt>
              <dd className="text-zinc-200 mt-0.5">{project.target_audience || "Not set"}</dd>
            </div>
            <div className="col-span-2">
              <dt className="text-zinc-500">Objectives</dt>
              <dd className="text-zinc-200 mt-0.5">{project.content_objectives || "Not set"}</dd>
            </div>
          </dl>
        </div>

        <form
          onSubmit={handleSaveSettings}
          className="rounded-xl border border-zinc-800/80 bg-zinc-900/50 p-5 space-y-4"
        >
          <h2 className="text-sm font-semibold text-zinc-200">Workflow & Production Settings</h2>
          <div className="grid grid-cols-2 gap-3 text-xs">
            <div>
              <label className="block text-zinc-400 mb-1">Default Orientation</label>
              <select
                value={orientation}
                onChange={(e) => setOrientation(e.target.value as "landscape" | "portrait")}
                className="w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-zinc-100"
              >
                <option value="landscape">Landscape (16:9 - 1920x1080)</option>
                <option value="portrait">Portrait (9:16 - 1080x1920)</option>
              </select>
            </div>
            <div>
              <label className="block text-zinc-400 mb-1">Default Format</label>
              <select
                value={format}
                onChange={(e) => setFormat(e.target.value as "short" | "long")}
                className="w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-zinc-100"
              >
                <option value="short">Short-Form (15-90s)</option>
                <option value="long">Long-Form (3-20m)</option>
              </select>
            </div>
            <div>
              <label className="block text-zinc-400 mb-1">Target Duration (sec)</label>
              <input
                type="number"
                min={15}
                max={1200}
                value={duration}
                onChange={(e) => setDuration(Number(e.target.value))}
                className="w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-zinc-100"
              />
            </div>
            <div>
              <label className="block text-zinc-400 mb-1">Automation Mode</label>
              <select
                value={automation}
                onChange={(e) =>
                  setAutomation(e.target.value as "manual" | "semi_auto" | "autonomous")
                }
                className="w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-zinc-100"
              >
                <option value="manual">Manual Approvals</option>
                <option value="semi_auto">Semi-Automatic</option>
                <option value="autonomous">Autonomous (Publishing still gated)</option>
              </select>
            </div>
          </div>
          {savedMsg && <div className="text-xs text-emerald-400">{savedMsg}</div>}
          <button
            type="submit"
            className="inline-flex items-center gap-2 rounded-lg bg-sky-500 hover:bg-sky-400 px-4 py-2 text-xs font-semibold text-zinc-950"
          >
            <Save className="h-3.5 w-3.5" />
            Save Settings
          </button>
        </form>
      </div>

      <div className="rounded-xl border border-zinc-800/80 bg-zinc-900/50 p-5 space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-semibold text-zinc-200">Project Media Assets ({media.length})</h2>
          <Link href="/media" className="text-xs text-sky-400 hover:underline">
            Upload Media
          </Link>
        </div>
        {media.length === 0 ? (
          <div className="text-xs text-zinc-500 py-4">No media uploaded to this project yet.</div>
        ) : (
          <div className="divide-y divide-zinc-800/80 text-xs">
            {media.map((m) => (
              <div key={m.id} className="py-2.5 flex items-center justify-between">
                <div>
                  <div className="font-medium text-zinc-200">{m.name}</div>
                  <div className="text-zinc-500">
                    {m.media_type} · {(m.size_bytes / 1024 / 1024).toFixed(2)} MB · {m.status}
                  </div>
                </div>
                {m.download_url && (
                  <a
                    href={m.download_url}
                    target="_blank"
                    rel="noreferrer"
                    className="text-sky-400 hover:underline"
                  >
                    Signed URL
                  </a>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
