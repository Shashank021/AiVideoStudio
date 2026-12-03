"use client";

import React, { useEffect, useState } from "react";
import { FileText, FolderPlus, Sparkles, Video } from "lucide-react";
import { api } from "@/lib/api";
import type { Project } from "@/lib/types";
import {
  CanvasVideoRenderer,
  VIDEO_STYLES,
  type VideoVisualStyle,
} from "@/components/CanvasVideoRenderer";

export default function VideoStudioPage() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [projectId, setProjectId] = useState("");
  const [newProjectName, setNewProjectName] = useState("");

  const [inputMode, setInputMode] = useState<"script" | "topic">("script");
  const [title, setTitle] = useState("");
  const [scriptText, setScriptText] = useState("");
  const [topic, setTopic] = useState("");
  const [visualStyle, setVisualStyle] = useState<VideoVisualStyle>("motion_infographic");
  const [orientation, setOrientation] = useState<"landscape" | "portrait">("landscape");

  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<{
    title: string;
    orientation: "landscape" | "portrait";
    visualStyle: VideoVisualStyle;
    scenes: Array<{
      scene_number: number;
      duration_sec: number;
      narration: string;
      visual_prompt: string;
      on_screen_text: string;
    }>;
  } | null>(null);

  useEffect(() => {
    api.projects.list().then((list) => {
      setProjects(list);
      if (list.length > 0) setProjectId(list[0].id);
    });
  }, []);

  const handleQuickCreateProject = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newProjectName.trim()) return;
    const p = await api.projects.create({ name: newProjectName.trim() });
    setProjects([p, ...projects]);
    setProjectId(p.id);
    setNewProjectName("");
  };

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!projectId) return;
    setRunning(true);
    setError(null);
    setResult(null);

    try {
      if (inputMode === "script") {
        const res = await api.studio.fromScript({
          project_id: projectId,
          title: title.trim() || "My Custom Video",
          script_text: scriptText,
          orientation,
          visual_style: visualStyle,
        });
        setResult({
          title: res.title,
          orientation: res.orientation,
          visualStyle,
          scenes: res.scenes,
        });
      } else {
        const res = await api.studio.autoRun({
          project_id: projectId,
          topic: topic.trim(),
          orientation,
        });
        setResult({
          title: res.title,
          orientation: res.orientation,
          visualStyle,
          scenes: res.scenes,
        });
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not prepare video scenes");
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight flex items-center gap-2">
          <Video className="h-6 w-6 text-sky-400" />
          Easy Video Maker
        </h1>
        <p className="text-sm text-zinc-400">
          Paste your own script or enter a topic, pick any animation style, and create watermark-free videos with zero API keys.
        </p>
      </div>

      {projects.length === 0 ? (
        <form
          onSubmit={handleQuickCreateProject}
          className="rounded-2xl border border-zinc-800 bg-zinc-900/60 p-6 space-y-4"
        >
          <h2 className="text-base font-semibold text-zinc-100">
            First, Name Your Channel or Project
          </h2>
          <div className="flex gap-3">
            <input
              required
              value={newProjectName}
              onChange={(e) => setNewProjectName(e.target.value)}
              placeholder="e.g. My YouTube Channel"
              className="flex-1 rounded-xl border border-zinc-800 bg-zinc-950 px-4 py-2.5 text-sm text-zinc-100"
            />
            <button
              type="submit"
              className="inline-flex items-center gap-2 rounded-xl bg-sky-500 hover:bg-sky-400 px-5 py-2.5 text-sm font-semibold text-zinc-950"
            >
              <FolderPlus className="h-4 w-4" />
              Create &amp; Start
            </button>
          </div>
        </form>
      ) : (
        <form
          onSubmit={handleGenerate}
          className="rounded-2xl border border-zinc-800 bg-zinc-900/60 p-6 space-y-6"
        >
          {/* Mode Selector right at the start */}
          <div className="grid grid-cols-2 gap-2 rounded-xl bg-zinc-950 p-1.5 border border-zinc-800">
            <button
              type="button"
              onClick={() => setInputMode("script")}
              className={`flex items-center justify-center gap-2 rounded-lg py-2.5 text-xs sm:text-sm font-medium transition ${
                inputMode === "script"
                  ? "bg-sky-500 text-zinc-950 font-semibold"
                  : "text-zinc-400 hover:text-zinc-200"
              }`}
            >
              <FileText className="h-4 w-4" />
              Write / Paste My Script
            </button>
            <button
              type="button"
              onClick={() => setInputMode("topic")}
              className={`flex items-center justify-center gap-2 rounded-lg py-2.5 text-xs sm:text-sm font-medium transition ${
                inputMode === "topic"
                  ? "bg-sky-500 text-zinc-950 font-semibold"
                  : "text-zinc-400 hover:text-zinc-200"
              }`}
            >
              <Sparkles className="h-4 w-4" />
              Auto-Write from Topic
            </button>
          </div>

          {inputMode === "script" ? (
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-zinc-200 mb-1.5">
                  Video Title
                </label>
                <input
                  required
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="e.g. How Consistency Beats Talent"
                  className="w-full rounded-xl border border-zinc-800 bg-zinc-950 px-4 py-2.5 text-sm text-zinc-100 focus:border-sky-500 focus:outline-none"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-zinc-200 mb-1.5">
                  Paste Your Script (each line or paragraph becomes a scene)
                </label>
                <textarea
                  required
                  rows={5}
                  value={scriptText}
                  onChange={(e) => setScriptText(e.target.value)}
                  placeholder={`Most people quit too early.\n\nSmall daily progress compounds faster than you think.\n\nFocus on one habit for 30 days and watch everything change.`}
                  className="w-full rounded-xl border border-zinc-800 bg-zinc-950 px-4 py-3 text-sm text-zinc-100 focus:border-sky-500 focus:outline-none"
                />
              </div>
            </div>
          ) : (
            <div>
              <label className="block text-sm font-medium text-zinc-200 mb-1.5">
                What should your video be about?
              </label>
              <input
                required
                value={topic}
                onChange={(e) => setTopic(e.target.value)}
                placeholder="e.g. 5 Morning Habits for Better Focus"
                className="w-full rounded-xl border border-zinc-800 bg-zinc-950 px-4 py-3 text-sm text-zinc-100 focus:border-sky-500 focus:outline-none"
              />
            </div>
          )}

          {/* 5 Visual Styles */}
          <div className="space-y-2">
            <label className="block text-sm font-medium text-zinc-200">
              Choose Video Style
            </label>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5">
              {VIDEO_STYLES.map((st) => (
                <button
                  key={st.id}
                  type="button"
                  onClick={() => setVisualStyle(st.id)}
                  className={`rounded-xl border p-3 text-left transition ${
                    visualStyle === st.id
                      ? "border-sky-500 bg-sky-500/15 text-white"
                      : "border-zinc-800 bg-zinc-950/60 text-zinc-400 hover:border-zinc-700"
                  }`}
                >
                  <div className="text-xs font-semibold text-zinc-100">{st.label}</div>
                  <div className="text-[11px] text-zinc-400 mt-0.5">{st.desc}</div>
                </button>
              ))}
            </div>
          </div>

          {/* Format */}
          <div className="grid grid-cols-2 gap-3">
            <button
              type="button"
              onClick={() => setOrientation("landscape")}
              className={`rounded-xl border p-3 text-left transition ${
                orientation === "landscape"
                  ? "border-sky-500 bg-sky-500/10 text-white"
                  : "border-zinc-800 bg-zinc-950/60 text-zinc-400"
              }`}
            >
              <div className="text-xs font-semibold">YouTube / Wide (16:9)</div>
            </button>
            <button
              type="button"
              onClick={() => setOrientation("portrait")}
              className={`rounded-xl border p-3 text-left transition ${
                orientation === "portrait"
                  ? "border-sky-500 bg-sky-500/10 text-white"
                  : "border-zinc-800 bg-zinc-950/60 text-zinc-400"
              }`}
            >
              <div className="text-xs font-semibold">Reels / Shorts (9:16)</div>
            </button>
          </div>

          {error && (
            <div className="rounded-xl border border-red-500/30 bg-red-500/10 p-3 text-xs text-red-300">
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={running}
            className="w-full inline-flex items-center justify-center gap-2 rounded-xl bg-sky-500 hover:bg-sky-400 disabled:opacity-50 py-3.5 text-sm font-semibold text-zinc-950 transition"
          >
            <Sparkles className="h-4 w-4" />
            {running
              ? "Preparing Scenes..."
              : inputMode === "script"
              ? "Prepare Video from My Script"
              : "Auto-Write & Prepare Video"}
          </button>
        </form>
      )}

      {result && (
        <CanvasVideoRenderer
          projectId={projectId}
          title={result.title}
          orientation={result.orientation}
          visualStyle={result.visualStyle}
          scenes={result.scenes}
        />
      )}
    </div>
  );
}
