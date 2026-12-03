"use client";

import React, { useEffect, useState } from "react";
import { BookOpen, Search, Video } from "lucide-react";
import { api } from "@/lib/api";
import type { Project } from "@/lib/types";

export default function ResearchPage() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [projectId, setProjectId] = useState("");
  const [videoUrl, setVideoUrl] = useState("");
  const [topic, setTopic] = useState("");
  const [data, setData] = useState<Awaited<ReturnType<typeof api.research.forProject>> | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api.projects.list().then((list) => {
      setProjects(list);
      if (list.length > 0) setProjectId(list[0].id);
    });
  }, []);

  useEffect(() => {
    if (!projectId) return;
    api.research.forProject(projectId).then(setData).catch(() => {});
  }, [projectId]);

  const handleAnalyzeVideo = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!projectId || !videoUrl.trim()) return;
    setBusy(true);
    setMsg(null);
    try {
      const res = await api.research.analyzeVideo({ project_id: projectId, source_url: videoUrl });
      setMsg(
        `Analyzed "${res.title || videoUrl}". ${res.provider_warning ? `Note: ${res.provider_warning}` : ""}`
      );
      setData(await api.research.forProject(projectId));
    } catch (err) {
      setMsg(err instanceof Error ? err.message : "Analysis failed");
    } finally {
      setBusy(false);
    }
  };

  const handleStartResearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!projectId || !topic.trim()) return;
    setBusy(true);
    setMsg(null);
    try {
      const res = await api.research.start({ project_id: projectId, topic });
      setMsg(
        `Collected ${res.sources_count} public sources & ${res.verified_signals_count} trend signals.`
      );
      setData(await api.research.forProject(projectId));
    } catch (err) {
      setMsg(err instanceof Error ? err.message : "Research failed");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight flex items-center gap-2">
            <BookOpen className="h-6 w-6 text-sky-400" />
            Research Library
          </h1>
          <p className="text-sm text-zinc-400">
            Reference video analysis, verified public citations, and trend intelligence per project.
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

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <form
          onSubmit={handleAnalyzeVideo}
          className="rounded-xl border border-zinc-800/80 bg-zinc-900/50 p-4 space-y-3"
        >
          <div className="text-xs font-semibold text-zinc-200 flex items-center gap-2">
            <Video className="h-4 w-4 text-sky-400" />
            Analyze Reference Video URL
          </div>
          <div className="flex gap-2">
            <input
              type="url"
              required
              value={videoUrl}
              onChange={(e) => setVideoUrl(e.target.value)}
              placeholder="https://www.youtube.com/watch?v=..."
              className="flex-1 rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-xs text-zinc-100"
            />
            <button
              disabled={busy || !projectId}
              className="rounded-lg bg-sky-500 hover:bg-sky-400 disabled:opacity-50 px-4 py-2 text-xs font-semibold text-zinc-950"
            >
              Analyze
            </button>
          </div>
        </form>

        <form
          onSubmit={handleStartResearch}
          className="rounded-xl border border-zinc-800/80 bg-zinc-900/50 p-4 space-y-3"
        >
          <div className="text-xs font-semibold text-zinc-200 flex items-center gap-2">
            <Search className="h-4 w-4 text-emerald-400" />
            Research Subject &amp; Discover Trends
          </div>
          <div className="flex gap-2">
            <input
              type="text"
              required
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              placeholder="e.g. Quantum Computing 2026"
              className="flex-1 rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-xs text-zinc-100"
            />
            <button
              disabled={busy || !projectId}
              className="rounded-lg bg-emerald-500 hover:bg-emerald-400 disabled:opacity-50 px-4 py-2 text-xs font-semibold text-zinc-950"
            >
              Research
            </button>
          </div>
        </form>
      </div>

      {msg && (
        <div className="rounded-xl border border-sky-500/30 bg-sky-500/10 p-3 text-xs text-sky-200">
          {msg}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="rounded-xl border border-zinc-800/80 bg-zinc-900/50 p-5 space-y-3">
          <h2 className="text-sm font-semibold text-zinc-200">Research Reports &amp; Citations</h2>
          {!data?.research_reports.length ? (
            <div className="text-xs text-zinc-500">No research reports yet.</div>
          ) : (
            data.research_reports.map((r) => (
              <div key={r.id} className="rounded-lg border border-zinc-800 bg-zinc-950/60 p-3 space-y-2 text-xs">
                <div className="font-semibold text-zinc-100">{r.topic}</div>
                <p className="text-zinc-400 whitespace-pre-wrap">{r.summary}</p>
                <div className="space-y-1 pt-1">
                  {r.sources.map((s) => (
                    <a
                      key={s.id}
                      href={s.url}
                      target="_blank"
                      rel="noreferrer"
                      className="block text-sky-400 hover:underline truncate"
                    >
                      [{s.publisher}] {s.title}
                    </a>
                  ))}
                </div>
              </div>
            ))
          )}
        </div>

        <div className="rounded-xl border border-zinc-800/80 bg-zinc-900/50 p-5 space-y-3">
          <h2 className="text-sm font-semibold text-zinc-200">Trend Intelligence (Verified vs AI)</h2>
          {!data?.trend_reports.length ? (
            <div className="text-xs text-zinc-500">No trend reports yet.</div>
          ) : (
            data.trend_reports.map((t) => (
              <div key={t.id} className="rounded-lg border border-zinc-800 bg-zinc-950/60 p-3 space-y-2 text-xs">
                <div className="font-semibold text-zinc-100">{t.subject}</div>
                <div className="text-emerald-400 font-medium">
                  Verified Signals ({t.verified_signals.length}):
                </div>
                {t.verified_signals.slice(0, 4).map((sig, idx) => (
                  <a
                    key={idx}
                    href={sig.url}
                    target="_blank"
                    rel="noreferrer"
                    className="block text-zinc-300 hover:text-sky-300 truncate"
                  >
                    • {sig.title}
                  </a>
                ))}
                {t.ai_predictions.length > 0 && (
                  <>
                    <div className="text-amber-400 font-medium pt-1">AI Angle Predictions:</div>
                    {t.ai_predictions.map((p, i) => (
                      <div key={i} className="text-zinc-400">
                        • {p}
                      </div>
                    ))}
                  </>
                )}
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
