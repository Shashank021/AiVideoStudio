"use client";

import React, { useState } from "react";
import {
  ArrowRight,
  CheckCircle2,
  FileText,
  Link2,
  RefreshCw,
  Sparkles,
  TrendingUp,
} from "lucide-react";
import { api } from "@/lib/api";
import {
  CanvasVideoRenderer,
  VIDEO_STYLES,
  type VideoVisualStyle,
} from "@/components/CanvasVideoRenderer";
import { ThumbnailStudio } from "@/components/ThumbnailStudio";

export default function HomeWizardPage() {
  const [step, setStep] = useState<1 | 2 | 3 | 4>(1);
  const [mode, setMode] = useState<"link" | "script">("link");
  const [videoUrl, setVideoUrl] = useState("");
  const [title, setTitle] = useState("");
  const [scriptText, setScriptText] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [analysisData, setAnalysisData] = useState<Awaited<
    ReturnType<typeof api.wizard.analyze>
  > | null>(null);
  const [chosenAngle, setChosenAngle] = useState("");
  const [userInstruction, setUserInstruction] = useState("");
  const [visualStyle, setVisualStyle] = useState<VideoVisualStyle>("motion_infographic");
  const [orientation, setOrientation] = useState<"landscape" | "portrait">("landscape");

  const [videoSession, setVideoSession] = useState<{
    job_id: string;
    project_id: string;
    title: string;
    visual_style: VideoVisualStyle;
    orientation: "landscape" | "portrait";
    scenes: Array<{
      scene_number: number;
      duration_sec: number;
      narration: string;
      visual_prompt: string;
      on_screen_text: string;
    }>;
  } | null>(null);

  const [feedback, setFeedback] = useState("");
  const [thumbnails, setThumbnails] = useState<
    Array<{
      id: number;
      headline: string;
      badge: string;
      accent: string;
      bg_image: string | null;
    }>
  >([]);

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await api.wizard.analyze({
        mode,
        video_url: videoUrl,
        title,
        script_text: scriptText,
      });
      setAnalysisData(res);
      if (res.suggestions.length > 0) setChosenAngle(res.suggestions[0].title);
      setStep(2);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not analyze input");
    } finally {
      setLoading(false);
    }
  };

  const handlePrepareVideo = async () => {
    if (!analysisData) return;
    setLoading(true);
    setError(null);
    try {
      const res = await api.wizard.prepareVideo({
        job_id: analysisData.job_id,
        chosen_angle: chosenAngle,
        user_instruction: userInstruction,
        visual_style: visualStyle,
        orientation,
      });
      setVideoSession({
        ...res,
        visual_style: res.visual_style as VideoVisualStyle,
      });
      setStep(3);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to prepare video");
    } finally {
      setLoading(false);
    }
  };

  const handleRevise = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!videoSession || !feedback.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const res = await api.wizard.revise({
        job_id: videoSession.job_id,
        feedback: feedback.trim(),
      });
      setVideoSession({
        ...res,
        visual_style: res.visual_style as VideoVisualStyle,
      });
      setFeedback("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Revision failed");
    } finally {
      setLoading(false);
    }
  };

  const handleGenerateThumbnails = async () => {
    if (!videoSession) return;
    setLoading(true);
    setError(null);
    try {
      const res = await api.wizard.thumbnails(videoSession.job_id);
      setThumbnails(res.thumbnails);
      setStep(4);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create thumbnails");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      {/* Hero Header */}
      <div className="rounded-2xl border border-zinc-800/80 bg-gradient-to-br from-zinc-900 via-zinc-950 to-sky-950/30 p-6 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white">
            Create Your Video in Minutes
          </h1>
          <p className="text-sm text-zinc-400 mt-1">
            Free · Zero API Keys · Zero Watermarks · 24×7 Self-Improving Agents
          </p>
        </div>
        <div className="flex items-center gap-2 text-xs">
          {[1, 2, 3, 4].map((s) => (
            <span
              key={s}
              className={`px-3 py-1 rounded-full font-semibold border ${
                step === s
                  ? "bg-sky-500 text-zinc-950 border-sky-400"
                  : step > s
                  ? "bg-emerald-500/15 text-emerald-300 border-emerald-500/30"
                  : "bg-zinc-900 text-zinc-500 border-zinc-800"
              }`}
            >
              Step {s}
            </span>
          ))}
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-red-500/30 bg-red-500/10 p-4 text-xs text-red-300">
          {error}
        </div>
      )}

      {/* STEP 1: Video Link OR Script */}
      {step === 1 && (
        <form
          onSubmit={handleAnalyze}
          className="rounded-2xl border border-zinc-800 bg-zinc-900/60 p-6 space-y-6"
        >
          <div className="text-sm font-semibold text-zinc-200">
            Step 1: How do you want to start?
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <button
              type="button"
              onClick={() => setMode("link")}
              className={`rounded-2xl border p-5 text-left transition ${
                mode === "link"
                  ? "border-sky-500 bg-sky-500/15 text-white"
                  : "border-zinc-800 bg-zinc-950/60 text-zinc-400 hover:border-zinc-700"
              }`}
            >
              <Link2 className="h-6 w-6 text-sky-400 mb-2" />
              <div className="text-base font-semibold">1. Paste a Video Link</div>
              <div className="text-xs text-zinc-400 mt-1">
                We analyze the video &amp; find trending ideas around it.
              </div>
            </button>

            <button
              type="button"
              onClick={() => setMode("script")}
              className={`rounded-2xl border p-5 text-left transition ${
                mode === "script"
                  ? "border-sky-500 bg-sky-500/15 text-white"
                  : "border-zinc-800 bg-zinc-950/60 text-zinc-400 hover:border-zinc-700"
              }`}
            >
              <FileText className="h-6 w-6 text-emerald-400 mb-2" />
              <div className="text-base font-semibold">2. Write / Paste a Script</div>
              <div className="text-xs text-zinc-400 mt-1">
                Turn your own script directly into an animated video.
              </div>
            </button>
          </div>

          {mode === "link" ? (
            <div className="space-y-3">
              <label className="block text-xs font-medium text-zinc-300">
                Video URL (YouTube or any public link)
              </label>
              <input
                type="url"
                required
                value={videoUrl}
                onChange={(e) => setVideoUrl(e.target.value)}
                placeholder="https://www.youtube.com/watch?v=..."
                className="w-full rounded-xl border border-zinc-800 bg-zinc-950 px-4 py-3 text-sm text-zinc-100 focus:border-sky-500 focus:outline-none"
              />
            </div>
          ) : (
            <div className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-zinc-300 mb-1.5">
                  Video Title (optional)
                </label>
                <input
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="e.g. 5 Habits That Changed My Life"
                  className="w-full rounded-xl border border-zinc-800 bg-zinc-950 px-4 py-2.5 text-sm text-zinc-100"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-zinc-300 mb-1.5">
                  Your Script (each paragraph or line becomes a scene)
                </label>
                <textarea
                  required
                  rows={5}
                  value={scriptText}
                  onChange={(e) => setScriptText(e.target.value)}
                  placeholder={`Most people wait for motivation.\n\nWinners build simple daily systems.\n\nStart with 10 minutes today.`}
                  className="w-full rounded-xl border border-zinc-800 bg-zinc-950 px-4 py-3 text-sm text-zinc-100 focus:border-sky-500 focus:outline-none"
                />
              </div>
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full inline-flex items-center justify-center gap-2 rounded-xl bg-sky-500 hover:bg-sky-400 disabled:opacity-50 py-3.5 text-sm font-semibold text-zinc-950 transition"
          >
            <Sparkles className="h-4 w-4" />
            {loading ? "Analyzing & Checking Internet Trends..." : "Next: Analyze & Show Trends"}
            <ArrowRight className="h-4 w-4" />
          </button>
        </form>
      )}

      {/* STEP 2: Analysis + Trending + Suggestions + What to do */}
      {step === 2 && analysisData && (
        <div className="space-y-5">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="rounded-2xl border border-zinc-800 bg-zinc-900/60 p-5 space-y-2">
              <div className="text-xs font-semibold text-sky-400">AGENT ANALYSIS</div>
              <div className="text-base font-bold text-white">{analysisData.title}</div>
              <p className="text-xs text-zinc-400">{analysisData.analysis.summary}</p>
            </div>

            <div className="rounded-2xl border border-zinc-800 bg-zinc-900/60 p-5 space-y-2">
              <div className="text-xs font-semibold text-emerald-400 flex items-center gap-1.5">
                <TrendingUp className="h-3.5 w-3.5" />
                TRENDING RIGHT NOW ON THE INTERNET
              </div>
              {analysisData.trending.length === 0 ? (
                <div className="text-xs text-zinc-500">No live hits found for this exact phrase.</div>
              ) : (
                <ul className="space-y-1.5 text-xs">
                  {analysisData.trending.map((t, i) => (
                    <li key={i} className="truncate">
                      <a
                        href={t.url}
                        target="_blank"
                        rel="noreferrer"
                        className="text-zinc-200 hover:text-sky-300"
                      >
                        • {t.title} <span className="text-zinc-500">({t.publisher})</span>
                      </a>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>

          <div className="rounded-2xl border border-zinc-800 bg-zinc-900/60 p-6 space-y-5">
            <div>
              <div className="text-sm font-semibold text-zinc-100 mb-2">
                What can we make? Pick an idea or tell us what you want:
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                {analysisData.suggestions.slice(0, 4).map((s, idx) => (
                  <button
                    key={idx}
                    type="button"
                    onClick={() => setChosenAngle(s.title)}
                    className={`rounded-xl border p-3 text-left text-xs transition ${
                      chosenAngle === s.title
                        ? "border-sky-500 bg-sky-500/15 text-white"
                        : "border-zinc-800 bg-zinc-950/60 text-zinc-400"
                    }`}
                  >
                    <div className="font-semibold text-zinc-100">{s.title}</div>
                    <div className="text-zinc-400 mt-0.5">{s.angle}</div>
                  </button>
                ))}
              </div>
            </div>

            <div>
              <label className="block text-xs font-medium text-zinc-300 mb-1.5">
                Your Instructions (Optional — tell the agent what to do):
              </label>
              <input
                value={userInstruction}
                onChange={(e) => setUserInstruction(e.target.value)}
                placeholder="e.g. Make it beginner friendly, fast paced, focus on practical tips..."
                className="w-full rounded-xl border border-zinc-800 bg-zinc-950 px-4 py-2.5 text-sm text-zinc-100"
              />
            </div>

            <div>
              <div className="text-xs font-medium text-zinc-300 mb-2">Choose Video Style</div>
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
                {VIDEO_STYLES.map((st) => (
                  <button
                    key={st.id}
                    type="button"
                    onClick={() => setVisualStyle(st.id)}
                    className={`rounded-xl border p-3 text-left transition ${
                      visualStyle === st.id
                        ? "border-sky-500 bg-sky-500/15 text-white"
                        : "border-zinc-800 bg-zinc-950/60 text-zinc-400"
                    }`}
                  >
                    <div className="text-xs font-semibold">{st.label}</div>
                    <div className="text-[11px] text-zinc-400 mt-0.5">{st.desc}</div>
                  </button>
                ))}
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <button
                type="button"
                onClick={() => setOrientation("landscape")}
                className={`rounded-xl border p-3 text-xs font-semibold ${
                  orientation === "landscape"
                    ? "border-sky-500 bg-sky-500/15 text-white"
                    : "border-zinc-800 bg-zinc-950/60 text-zinc-400"
                }`}
              >
                YouTube / Wide (16:9)
              </button>
              <button
                type="button"
                onClick={() => setOrientation("portrait")}
                className={`rounded-xl border p-3 text-xs font-semibold ${
                  orientation === "portrait"
                    ? "border-sky-500 bg-sky-500/15 text-white"
                    : "border-zinc-800 bg-zinc-950/60 text-zinc-400"
                }`}
              >
                Reels / Shorts (9:16)
              </button>
            </div>

            <div className="flex gap-3">
              <button
                type="button"
                onClick={() => setStep(1)}
                className="rounded-xl border border-zinc-700 px-4 py-3 text-xs text-zinc-300"
              >
                Back
              </button>
              <button
                type="button"
                onClick={handlePrepareVideo}
                disabled={loading}
                className="flex-1 inline-flex items-center justify-center gap-2 rounded-xl bg-sky-500 hover:bg-sky-400 py-3 text-sm font-semibold text-zinc-950"
              >
                {loading ? "Preparing High-Quality Scenes..." : "Next: Generate Video"}
                <ArrowRight className="h-4 w-4" />
              </button>
            </div>
          </div>
        </div>
      )}

      {/* STEP 3: Video Generation + Review & Revision */}
      {step === 3 && videoSession && (
        <div className="space-y-5">
          <CanvasVideoRenderer
            projectId={videoSession.project_id}
            title={videoSession.title}
            orientation={videoSession.orientation}
            visualStyle={videoSession.visual_style}
            scenes={videoSession.scenes}
          />

          <div className="rounded-2xl border border-zinc-800 bg-zinc-900/60 p-5 space-y-4">
            <div className="text-sm font-semibold text-zinc-100">
              Step 4: Want any changes, or ready for Thumbnails?
            </div>

            <form onSubmit={handleRevise} className="flex flex-col sm:flex-row gap-2.5">
              <input
                value={feedback}
                onChange={(e) => setFeedback(e.target.value)}
                placeholder="Type changes (e.g. 'Switch to whiteboard sketch', 'make it vertical 9:16', 'faster')..."
                className="flex-1 rounded-xl border border-zinc-800 bg-zinc-950 px-4 py-2.5 text-xs text-zinc-100"
              />
              <button
                type="submit"
                disabled={loading || !feedback.trim()}
                className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-zinc-800 hover:bg-zinc-700 disabled:opacity-40 px-4 py-2.5 text-xs font-medium text-zinc-100"
              >
                <RefreshCw className="h-3.5 w-3.5" />
                Apply Changes
              </button>
            </form>

            <div className="flex justify-end pt-2 border-t border-zinc-800">
              <button
                type="button"
                onClick={handleGenerateThumbnails}
                disabled={loading}
                className="inline-flex items-center gap-2 rounded-xl bg-emerald-500 hover:bg-emerald-400 px-5 py-2.5 text-sm font-semibold text-zinc-950"
              >
                <CheckCircle2 className="h-4 w-4" />
                No Changes Needed → Generate Thumbnails
              </button>
            </div>
          </div>
        </div>
      )}

      {/* STEP 4/5: High-Quality Related Thumbnails */}
      {step === 4 && (
        <div className="space-y-5">
          <ThumbnailStudio items={thumbnails} />
          <div className="flex justify-between">
            <button
              type="button"
              onClick={() => setStep(3)}
              className="rounded-xl border border-zinc-700 px-4 py-2 text-xs text-zinc-300"
            >
              Back to Video
            </button>
            <button
              type="button"
              onClick={() => {
                setStep(1);
                setAnalysisData(null);
                setVideoSession(null);
                setThumbnails([]);
              }}
              className="rounded-xl bg-sky-500 hover:bg-sky-400 px-5 py-2 text-xs font-semibold text-zinc-950"
            >
              Create Another Video
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
