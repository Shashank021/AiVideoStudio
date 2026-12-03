"use client";

import React, { useEffect, useState } from "react";
import { CheckCircle2, Send } from "lucide-react";
import { api } from "@/lib/api";
import type { Project } from "@/lib/types";

export default function PublishingPage() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [projectId, setProjectId] = useState("");
  const [platform, setPlatform] = useState<"youtube" | "instagram">("youtube");
  const [title, setTitle] = useState("");
  const [data, setData] = useState<Awaited<ReturnType<typeof api.publishing.forProject>> | null>(null);
  const [msg, setMsg] = useState<string | null>(null);

  useEffect(() => {
    api.projects.list().then((list) => {
      setProjects(list);
      if (list.length > 0) setProjectId(list[0].id);
    });
  }, []);

  useEffect(() => {
    if (!projectId) return;
    api.publishing.forProject(projectId).then(setData).catch(() => {});
  }, [projectId]);

  const handlePrepare = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!projectId || !title.trim()) return;
    setMsg(null);
    try {
      await api.publishing.prepare({ project_id: projectId, platform, title });
      setData(await api.publishing.forProject(projectId));
    } catch (err) {
      setMsg(err instanceof Error ? err.message : "Failed to prepare metadata");
    }
  };

  const generateCodeThumbnail = (thumbTitle: string) => {
    const canvas = document.createElement("canvas");
    canvas.width = 1280;
    canvas.height = 720;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    const grad = ctx.createLinearGradient(0, 0, 1280, 720);
    grad.addColorStop(0, "#09090b");
    grad.addColorStop(0.6, "#0c192c");
    grad.addColorStop(1, "#09090b");
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, 1280, 720);
    ctx.fillStyle = "rgba(56, 189, 248, 0.18)";
    ctx.beginPath();
    ctx.arc(960, 240, 260, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = "#f4f4f5";
    ctx.font = "bold 64px sans-serif";
    const words = thumbTitle.split(" ");
    let line = "";
    let y = 290;
    for (const w of words) {
      const test = line ? `${line} ${w}` : w;
      if (ctx.measureText(test).width > 1080 && line) {
        ctx.fillText(line, 96, y);
        line = w;
        y += 80;
      } else {
        line = test;
      }
    }
    if (line) ctx.fillText(line, 96, y);
    const link = document.createElement("a");
    link.download = `${thumbTitle.toLowerCase().replace(/[^a-z0-9]+/g, "-") || "thumbnail"}.png`;
    link.href = canvas.toDataURL("image/png");
    link.click();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight flex items-center gap-2">
            <Send className="h-6 w-6 text-sky-400" />
            Publishing
          </h1>
          <p className="text-sm text-zinc-400">
            Publishing is strictly gated behind explicit user approval and official OAuth credentials.
          </p>
        </div>
        <select
          value={projectId}
          onChange={(e) => setProjectId(e.target.value)}
          className="rounded-lg border border-zinc-800 bg-zinc-900 px-3 py-2 text-xs text-zinc-100"
        >
          {projects.map((p) => (
            <option key={p.id} value={p.id}>
              {p.name}
            </option>
          ))}
        </select>
      </div>

      <form
        onSubmit={handlePrepare}
        className="rounded-xl border border-zinc-800/80 bg-zinc-900/50 p-4 flex flex-wrap gap-3 items-center text-xs"
      >
        <select
          value={platform}
          onChange={(e) => setPlatform(e.target.value as "youtube" | "instagram")}
          className="rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-zinc-100"
        >
          <option value="youtube">YouTube</option>
          <option value="instagram">Instagram</option>
        </select>
        <input
          required
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="Video title for metadata & thumbnails..."
          className="flex-1 min-w-[200px] rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-zinc-100"
        />
        <button
          disabled={!projectId}
          className="rounded-lg bg-sky-500 hover:bg-sky-400 disabled:opacity-50 px-4 py-2 font-semibold text-zinc-950"
        >
          Generate Metadata Package
        </button>
      </form>

      {msg && (
        <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-200">
          {msg}
        </div>
      )}

      <div className="rounded-xl border border-zinc-800/80 bg-zinc-900/50 p-5 space-y-3">
        <h2 className="text-sm font-semibold text-zinc-200">
          Publishing Packages ({data?.records.length ?? 0})
        </h2>
        {!data?.records.length ? (
          <div className="text-xs text-zinc-500">No publishing packages prepared yet.</div>
        ) : (
          <div className="space-y-3 text-xs">
            {data.records.map((r) => (
              <div key={r.id} className="rounded-lg border border-zinc-800 bg-zinc-950/60 p-4 space-y-2">
                <div className="flex items-center justify-between">
                  <div className="font-semibold text-zinc-100">
                    [{r.platform.toUpperCase()}] {r.title}
                  </div>
                  <span className="px-2 py-0.5 rounded-full border border-zinc-700 bg-zinc-800 text-zinc-300">
                    {r.status}
                  </span>
                </div>
                {r.error_message && <div className="text-red-400">{r.error_message}</div>}
                <div className="flex gap-2 pt-1">
                  {!r.is_approved && (
                    <button
                      onClick={async () => {
                        await api.publishing.approve(r.id);
                        setData(await api.publishing.forProject(projectId));
                      }}
                      className="inline-flex items-center gap-1 rounded-lg bg-emerald-500 hover:bg-emerald-400 px-3 py-1.5 font-semibold text-zinc-950"
                    >
                      <CheckCircle2 className="h-3.5 w-3.5" /> Approve Package
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={() => generateCodeThumbnail(r.title)}
                    className="inline-flex items-center gap-1 rounded-lg bg-sky-500/20 hover:bg-sky-500/30 border border-sky-500/30 px-3 py-1.5 font-medium text-sky-300"
                  >
                    Download Watermark-Free Thumbnail (.png)
                  </button>
                  <button
                    disabled={!r.is_approved}
                    onClick={async () => {
                      try {
                        await api.publishing.publish(r.id);
                        setData(await api.publishing.forProject(projectId));
                      } catch (err) {
                        setMsg(err instanceof Error ? err.message : "Publish blocked");
                      }
                    }}
                    className="inline-flex items-center gap-1 rounded-lg bg-zinc-800 hover:bg-zinc-700 disabled:opacity-40 px-3 py-1.5 font-medium text-zinc-100"
                  >
                    <Send className="h-3.5 w-3.5" /> Publish Now
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
