"use client";

import React, { useEffect, useState } from "react";
import { Film, Upload } from "lucide-react";
import { api } from "@/lib/api";
import type { MediaAsset, Project } from "@/lib/types";

export default function MediaLibraryPage() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [selectedProject, setSelectedProject] = useState("");
  const [assets, setAssets] = useState<MediaAsset[]>([]);
  const [mediaType, setMediaType] = useState<MediaAsset["media_type"]>("video");
  const [progress, setProgress] = useState<number | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.projects
      .list()
      .then((list) => {
        setProjects(list);
        if (list.length > 0) setSelectedProject(list[0].id);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load projects"));
  }, []);

  useEffect(() => {
    if (!selectedProject) return;
    api.media
      .listForProject(selectedProject)
      .then(setAssets)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load media"));
  }, [selectedProject]);

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file || !selectedProject) return;
    setError(null);
    setStatusMsg(null);
    setProgress(0);

    try {
      const res = await api.media.requestUploadUrl({
        project_id: selectedProject,
        filename: file.name,
        mime_type: file.type || "application/octet-stream",
        size_bytes: file.size,
        media_type: mediaType,
      });

      if (!res.storage_configured || !res.signed_url) {
        setStatusMsg(
          `Asset record created (${res.media_id}), but Supabase Storage is not configured yet: ${res.message}`
        );
        setProgress(null);
        const updated = await api.media.listForProject(selectedProject);
        setAssets(updated);
        return;
      }

      await new Promise<void>((resolve, reject) => {
        const xhr = new XMLHttpRequest();
        xhr.open("PUT", res.signed_url!);
        xhr.setRequestHeader("Content-Type", file.type || "application/octet-stream");
        xhr.upload.onprogress = (ev) => {
          if (ev.lengthComputable) {
            setProgress(Math.round((ev.loaded / ev.total) * 100));
          }
        };
        xhr.onload = () => {
          if (xhr.status >= 200 && xhr.status < 300) resolve();
          else reject(new Error(`Storage upload failed (${xhr.status})`));
        };
        xhr.onerror = () => reject(new Error("Network error uploading to object storage"));
        xhr.send(file);
      });

      await api.media.completeUpload(res.media_id);
      setStatusMsg(`Uploaded "${file.name}" directly to Supabase Storage.`);
      setProgress(null);
      setAssets(await api.media.listForProject(selectedProject));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
      setProgress(null);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Media Library</h1>
        <p className="text-sm text-zinc-400">
          Direct browser-to-cloud signed-URL uploads. Large media never passes through database queries.
        </p>
      </div>

      <div className="rounded-xl border border-zinc-800/80 bg-zinc-900/50 p-5 space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 items-end">
          <div>
            <label className="block text-xs text-zinc-400 mb-1">Target Project</label>
            <select
              value={selectedProject}
              onChange={(e) => setSelectedProject(e.target.value)}
              className="w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-sm text-zinc-100"
            >
              {projects.length === 0 && <option value="">No projects available</option>}
              {projects.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs text-zinc-400 mb-1">Asset Type</label>
            <select
              value={mediaType}
              onChange={(e) => setMediaType(e.target.value as MediaAsset["media_type"])}
              className="w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-sm text-zinc-100"
            >
              <option value="video">Reference / Source Video</option>
              <option value="image">Image Asset</option>
              <option value="audio">Audio Track</option>
              <option value="thumbnail">Thumbnail</option>
              <option value="brand">Brand Asset / Logo</option>
            </select>
          </div>
          <label className="inline-flex items-center justify-center gap-2 rounded-lg bg-sky-500 hover:bg-sky-400 px-4 py-2 text-sm font-semibold text-zinc-950 cursor-pointer transition">
            <Upload className="h-4 w-4" />
            Upload File
            <input type="file" onChange={handleFileChange} className="hidden" disabled={!selectedProject} />
          </label>
        </div>

        {progress !== null && (
          <div className="space-y-1">
            <div className="text-xs text-sky-300">Uploading to Cloud Storage: {progress}%</div>
            <div className="h-2 rounded-full bg-zinc-800 overflow-hidden">
              <div className="h-full bg-sky-500 transition-all" style={{ width: `${progress}%` }} />
            </div>
          </div>
        )}
        {statusMsg && (
          <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-200">
            {statusMsg}
          </div>
        )}
        {error && (
          <div className="rounded-lg border border-red-500/30 bg-red-500/10 p-3 text-xs text-red-300">
            {error}
          </div>
        )}
      </div>

      <div className="rounded-xl border border-zinc-800/80 bg-zinc-900/50 p-5">
        <h2 className="text-sm font-semibold text-zinc-200 mb-3 flex items-center gap-2">
          <Film className="h-4 w-4 text-sky-400" />
          Project Assets ({assets.length})
        </h2>
        {assets.length === 0 ? (
          <div className="text-xs text-zinc-500 py-6 text-center">
            No media assets registered for this project yet.
          </div>
        ) : (
          <div className="divide-y divide-zinc-800/80 text-xs">
            {assets.map((a) => (
              <div key={a.id} className="py-3 flex items-center justify-between gap-4">
                <div>
                  <div className="font-medium text-zinc-100">{a.name}</div>
                  <div className="text-zinc-500">
                    {a.media_type} · {a.mime_type} · {(a.size_bytes / 1024 / 1024).toFixed(2)} MB · v{a.version}
                  </div>
                </div>
                <span className="px-2 py-0.5 rounded-full border border-zinc-700 bg-zinc-800 text-zinc-300">
                  {a.status}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
