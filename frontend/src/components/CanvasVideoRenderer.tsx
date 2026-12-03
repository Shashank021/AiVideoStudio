"use client";

import React, { useEffect, useRef, useState } from "react";
import { Download, Film, ImagePlus, Music, Play, UploadCloud, Volume2 } from "lucide-react";
import { api } from "@/lib/api";

export type VideoVisualStyle =
  | "motion_infographic"
  | "whiteboard_sketch"
  | "kinetic_typography"
  | "cinematic_story"
  | "neon_cyber";

export const VIDEO_STYLES: Array<{
  id: VideoVisualStyle;
  label: string;
  desc: string;
}> = [
  {
    id: "motion_infographic",
    label: "Animated Motion Graphics",
    desc: "HD backgrounds, glowing rings & sleek glass cards",
  },
  {
    id: "whiteboard_sketch",
    label: "Whiteboard Sketch",
    desc: "Paper grid with progressive hand-drawn ink strokes",
  },
  {
    id: "kinetic_typography",
    label: "Kinetic Typography",
    desc: "Punchy word-by-word pop-in text & bold accents",
  },
  {
    id: "cinematic_story",
    label: "Cinematic Story",
    desc: "Film letterbox, Ken Burns HD visuals & bokeh rays",
  },
  {
    id: "neon_cyber",
    label: "High-Energy Neon",
    desc: "Vibrant grid, animated equalizer bars & fast captions",
  },
];

interface SceneInput {
  scene_number: number;
  narration: string;
  visual_prompt: string;
  duration_sec?: number;
  on_screen_text?: string;
}

interface Props {
  projectId: string;
  title: string;
  orientation: "landscape" | "portrait";
  visualStyle: VideoVisualStyle;
  scenes: SceneInput[];
}

export function CanvasVideoRenderer({
  projectId,
  title,
  orientation,
  visualStyle,
  scenes,
}: Props) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [rendering, setRendering] = useState(false);
  const [progress, setProgress] = useState(0);
  const [videoUrl, setVideoUrl] = useState<string | null>(null);
  const [videoBlob, setVideoBlob] = useState<Blob | null>(null);
  const [uploadMsg, setUploadMsg] = useState<string | null>(null);

  const [enableMusic, setEnableMusic] = useState(true);
  const [enableStockPhotos, setEnableStockPhotos] = useState(true);
  const [loadedImages, setLoadedImages] = useState<HTMLImageElement[]>([]);
  const [audioFile, setAudioFile] = useState<File | null>(null);

  const width = orientation === "landscape" ? 1280 : 720;
  const height = orientation === "landscape" ? 720 : 1280;

  useEffect(() => {
    if (!enableStockPhotos || !title.trim()) return;
    let cancelled = false;
    api.studio
      .stockImages(title)
      .then(async (items) => {
        const imgs: HTMLImageElement[] = [];
        for (const item of items.slice(0, 5)) {
          try {
            const img = new Image();
            img.crossOrigin = "anonymous";
            await new Promise<void>((resolve, reject) => {
              img.onload = () => resolve();
              img.onerror = () => reject();
              img.src = item.url;
            });
            imgs.push(img);
          } catch {
            // skip failed CORS image
          }
        }
        if (!cancelled && imgs.length > 0) setLoadedImages(imgs);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [title, enableStockPhotos]);

  const handleUserImages = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(e.target.files || []);
    if (files.length === 0) return;
    const imgs: HTMLImageElement[] = [];
    for (const f of files.slice(0, 6)) {
      const url = URL.createObjectURL(f);
      const img = new Image();
      await new Promise<void>((resolve) => {
        img.onload = () => resolve();
        img.onerror = () => resolve();
        img.src = url;
      });
      if (img.naturalWidth > 0) imgs.push(img);
    }
    if (imgs.length > 0) setLoadedImages(imgs);
  };

  const wrapText = (
    ctx: CanvasRenderingContext2D,
    text: string,
    maxWidth: number
  ): string[] => {
    const words = text.split(/\s+/).filter(Boolean);
    const lines: string[] = [];
    let current = "";
    for (const w of words) {
      const test = current ? `${current} ${w}` : w;
      if (ctx.measureText(test).width > maxWidth && current) {
        lines.push(current);
        current = w;
      } else {
        current = test;
      }
    }
    if (current) lines.push(current);
    return lines;
  };

  const easeOutCubic = (x: number) => 1 - Math.pow(1 - x, 3);

  const drawKenBurnsImage = (
    ctx: CanvasRenderingContext2D,
    img: HTMLImageElement,
    t: number,
    sIdx: number,
    dimAlpha = 0.55
  ) => {
    const zoom = 1.04 + 0.1 * (sIdx % 2 === 0 ? t : 1 - t);
    const imgRatio = img.naturalWidth / img.naturalHeight;
    const canvasRatio = width / height;
    let drawW = width * zoom;
    let drawH = height * zoom;
    if (imgRatio > canvasRatio) {
      drawH = height * zoom;
      drawW = drawH * imgRatio;
    } else {
      drawW = width * zoom;
      drawH = drawW / imgRatio;
    }
    const panX = (width - drawW) * (sIdx % 2 === 0 ? t * 0.6 : 0.4 + (1 - t) * 0.4);
    const panY = (height - drawH) * 0.5;
    ctx.drawImage(img, panX, panY, drawW, drawH);

    // Dark cinematic vignette for crisp text readability
    const vig = ctx.createLinearGradient(0, 0, 0, height);
    vig.addColorStop(0, `rgba(9, 9, 11, ${dimAlpha})`);
    vig.addColorStop(0.5, `rgba(9, 9, 11, ${dimAlpha * 0.75})`);
    vig.addColorStop(1, "rgba(9, 9, 11, 0.88)");
    ctx.fillStyle = vig;
    ctx.fillRect(0, 0, width, height);
  };

  const drawSceneFrame = (
    ctx: CanvasRenderingContext2D,
    scene: SceneInput,
    sIdx: number,
    t: number,
    globalT: number
  ) => {
    const enter = easeOutCubic(Math.min(1, t * 3.2));
    const fadeOut = t > 0.88 ? Math.max(0, (1 - t) / 0.12) : 1;
    const headline = scene.on_screen_text || title;
    const bgImg =
      enableStockPhotos && loadedImages.length > 0
        ? loadedImages[sIdx % loadedImages.length]
        : null;

    if (visualStyle === "whiteboard_sketch") {
      ctx.fillStyle = "#faf7f0";
      ctx.fillRect(0, 0, width, height);
      ctx.strokeStyle = "rgba(180, 175, 165, 0.25)";
      ctx.lineWidth = 1;
      for (let x = 0; x < width; x += 40) {
        ctx.beginPath();
        ctx.moveTo(x, 0);
        ctx.lineTo(x, height);
        ctx.stroke();
      }
      for (let y = 0; y < height; y += 40) {
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(width, y);
        ctx.stroke();
      }

      if (bgImg) {
        ctx.save();
        ctx.globalAlpha = 0.18;
        drawKenBurnsImage(ctx, bgImg, t, sIdx, 0.1);
        ctx.restore();
      }

      const drawPct = Math.min(1, t * 2.2);
      ctx.save();
      ctx.strokeStyle = "#1e293b";
      ctx.lineWidth = 4;
      ctx.setLineDash([width * 4]);
      ctx.lineDashOffset = width * 4 * (1 - drawPct);
      ctx.strokeRect(48, 48, width - 96, height - 240);

      ctx.strokeStyle = "#ea580c";
      ctx.beginPath();
      ctx.moveTo(64, height * 0.44);
      ctx.lineTo(64 + (width - 200) * drawPct, height * 0.44);
      ctx.stroke();
      ctx.restore();

      ctx.save();
      ctx.globalAlpha = enter * fadeOut;
      ctx.fillStyle = "#ea580c";
      ctx.font = "bold 22px sans-serif";
      ctx.fillText(`STEP ${scene.scene_number}`, 78, 102);

      ctx.fillStyle = "#0f172a";
      ctx.font = `bold ${orientation === "landscape" ? 48 : 40}px sans-serif`;
      wrapText(ctx, headline, width - 200)
        .slice(0, 3)
        .forEach((line, i) => ctx.fillText(line, 78, height * 0.28 + i * 56));

      ctx.fillStyle = "#334155";
      ctx.font = "26px sans-serif";
      wrapText(ctx, scene.narration, width - 160)
        .slice(0, 3)
        .forEach((line, i) => ctx.fillText(line, 78, height * 0.56 + i * 38));
      ctx.restore();
    } else if (visualStyle === "kinetic_typography") {
      if (bgImg) {
        drawKenBurnsImage(ctx, bgImg, t, sIdx, 0.72);
      } else {
        ctx.fillStyle = sIdx % 2 === 0 ? "#09090b" : "#0f172a";
        ctx.fillRect(0, 0, width, height);
      }

      ctx.fillStyle = "#f59e0b";
      ctx.fillRect(0, 0, width * enter, 10);

      const words = headline.split(/\s+/).filter(Boolean);
      const visibleCount = Math.max(1, Math.ceil(words.length * Math.min(1, t * 2.5)));
      const shownText = words.slice(0, visibleCount).join(" ");

      ctx.save();
      ctx.globalAlpha = fadeOut;
      const scale = 0.92 + 0.08 * enter;
      ctx.translate(width / 2, height * 0.4);
      ctx.scale(scale, scale);
      ctx.textAlign = "center";
      ctx.fillStyle = "#ffffff";
      ctx.font = `900 ${orientation === "landscape" ? 64 : 50}px sans-serif`;
      wrapText(ctx, shownText.toUpperCase(), width - 140)
        .slice(0, 3)
        .forEach((line, i) => ctx.fillText(line, 0, i * 74 - 40));
      ctx.restore();

      ctx.save();
      ctx.globalAlpha = enter * fadeOut;
      ctx.fillStyle = "#f59e0b";
      ctx.fillRect(64, height - 175, width - 128, 105);
      ctx.fillStyle = "#09090b";
      ctx.font = "bold 25px sans-serif";
      wrapText(ctx, scene.narration, width - 180)
        .slice(0, 2)
        .forEach((line, i) => ctx.fillText(line, 88, height - 130 + i * 36));
      ctx.restore();
    } else if (visualStyle === "cinematic_story") {
      if (bgImg) {
        drawKenBurnsImage(ctx, bgImg, t, sIdx, 0.58);
      } else {
        const grad = ctx.createRadialGradient(
          width * (0.3 + 0.3 * t),
          height * 0.4,
          40,
          width * 0.5,
          height * 0.5,
          width * 0.8
        );
        grad.addColorStop(0, "#1e293b");
        grad.addColorStop(0.6, "#09090b");
        grad.addColorStop(1, "#000000");
        ctx.fillStyle = grad;
        ctx.fillRect(0, 0, width, height);
      }

      for (let p = 0; p < 14; p++) {
        const px = (p * 137 + t * 90) % width;
        const py = (p * 89 + Math.sin(t * 4 + p) * 25) % height;
        ctx.fillStyle = "rgba(251, 191, 36, 0.14)";
        ctx.beginPath();
        ctx.arc(px, py, 10 + (p % 4) * 7, 0, Math.PI * 2);
        ctx.fill();
      }

      ctx.save();
      ctx.globalAlpha = enter * fadeOut;
      ctx.textAlign = "center";
      ctx.fillStyle = "#fde68a";
      ctx.font = "600 18px sans-serif";
      ctx.fillText(`CHAPTER ${scene.scene_number}`, width / 2, height * 0.3);

      ctx.fillStyle = "#f8fafc";
      ctx.font = `bold ${orientation === "landscape" ? 46 : 38}px Georgia, serif`;
      wrapText(ctx, headline, width - 180)
        .slice(0, 3)
        .forEach((line, i) => ctx.fillText(line, width / 2, height * 0.4 + i * 56));
      ctx.restore();

      const barH = orientation === "landscape" ? 64 : 90;
      ctx.fillStyle = "#000000";
      ctx.fillRect(0, 0, width, barH);
      ctx.fillRect(0, height - barH - 80, width, barH + 80);

      ctx.fillStyle = "#e2e8f0";
      ctx.textAlign = "center";
      ctx.font = "24px sans-serif";
      wrapText(ctx, scene.narration, width - 140)
        .slice(0, 2)
        .forEach((line, i) => ctx.fillText(line, width / 2, height - barH - 25 + i * 32));
      ctx.textAlign = "left";
    } else if (visualStyle === "neon_cyber") {
      if (bgImg) {
        drawKenBurnsImage(ctx, bgImg, t, sIdx, 0.72);
      } else {
        ctx.fillStyle = "#050510";
        ctx.fillRect(0, 0, width, height);
      }

      ctx.strokeStyle = "rgba(168, 85, 247, 0.25)";
      ctx.lineWidth = 1.5;
      const offset = (t * 80) % 50;
      for (let x = 0; x < width; x += 50) {
        ctx.beginPath();
        ctx.moveTo(x, 0);
        ctx.lineTo(x, height);
        ctx.stroke();
      }
      for (let y = offset; y < height; y += 50) {
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(width, y);
        ctx.stroke();
      }

      for (let b = 0; b < 24; b++) {
        const bh = 24 + Math.abs(Math.sin(t * 10 + b * 0.7)) * 75;
        ctx.fillStyle = b % 2 === 0 ? "#22d3ee" : "#a855f7";
        ctx.fillRect(64 + b * ((width - 128) / 24), height - 220 - bh, 14, bh);
      }

      ctx.save();
      ctx.globalAlpha = enter * fadeOut;
      ctx.fillStyle = "#22d3ee";
      ctx.font = "bold 20px monospace";
      ctx.fillText(`// SCENE 0${scene.scene_number}`, 64, 88);

      ctx.fillStyle = "#ffffff";
      ctx.font = `bold ${orientation === "landscape" ? 50 : 42}px sans-serif`;
      wrapText(ctx, headline, width - 128)
        .slice(0, 3)
        .forEach((line, i) => ctx.fillText(line, 64, height * 0.28 + i * 58));

      ctx.fillStyle = "rgba(15, 23, 42, 0.85)";
      ctx.fillRect(48, height - 180, width - 96, 110);
      ctx.strokeStyle = "#22d3ee";
      ctx.lineWidth = 2;
      ctx.strokeRect(48, height - 180, width - 96, 110);
      ctx.fillStyle = "#e0f2fe";
      ctx.font = "25px sans-serif";
      wrapText(ctx, scene.narration, width - 140)
        .slice(0, 2)
        .forEach((line, i) => ctx.fillText(line, 72, height - 132 + i * 34));
      ctx.restore();
    } else {
      if (bgImg) {
        drawKenBurnsImage(ctx, bgImg, t, sIdx, 0.62);
      } else {
        const grad = ctx.createLinearGradient(0, 0, width, height);
        grad.addColorStop(0, "#09090b");
        grad.addColorStop(0.5, sIdx % 2 === 0 ? "#0c192c" : "#111827");
        grad.addColorStop(1, "#09090b");
        ctx.fillStyle = grad;
        ctx.fillRect(0, 0, width, height);
      }

      for (let i = 0; i < 16; i++) {
        const x = (i * 113 + t * 70) % width;
        const y = (i * 79 + Math.cos(t * 3 + i) * 30) % height;
        ctx.fillStyle = "rgba(56, 189, 248, 0.2)";
        ctx.beginPath();
        ctx.arc(x, y, 4 + (i % 3) * 3, 0, Math.PI * 2);
        ctx.fill();
      }

      ctx.save();
      ctx.strokeStyle = "rgba(56, 189, 248, 0.25)";
      ctx.lineWidth = 8;
      ctx.beginPath();
      ctx.arc(width - 100, 100, 36, 0, Math.PI * 2);
      ctx.stroke();
      ctx.strokeStyle = "#38bdf8";
      ctx.beginPath();
      ctx.arc(width - 100, 100, 36, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * t);
      ctx.stroke();
      ctx.restore();

      const slideX = (1 - enter) * -60;
      ctx.save();
      ctx.globalAlpha = enter * fadeOut;
      ctx.fillStyle = "rgba(24, 24, 27, 0.72)";
      ctx.strokeStyle = "rgba(56, 189, 248, 0.35)";
      ctx.lineWidth = 2;
      ctx.fillRect(56 + slideX, height * 0.2, width - 112, height * 0.38);
      ctx.strokeRect(56 + slideX, height * 0.2, width - 112, height * 0.38);

      ctx.fillStyle = "#38bdf8";
      ctx.font = "bold 20px sans-serif";
      ctx.fillText(`SCENE ${scene.scene_number} OF ${scenes.length}`, 84 + slideX, height * 0.2 + 44);

      ctx.fillStyle = "#f4f4f5";
      ctx.font = `bold ${orientation === "landscape" ? 44 : 36}px sans-serif`;
      wrapText(ctx, headline, width - 180)
        .slice(0, 3)
        .forEach((line, idx) => ctx.fillText(line, 84 + slideX, height * 0.2 + 104 + idx * 52));
      ctx.restore();

      ctx.save();
      ctx.globalAlpha = fadeOut;
      ctx.fillStyle = "rgba(9, 9, 11, 0.82)";
      ctx.fillRect(48, height - 175, width - 96, 110);
      ctx.fillStyle = "#e4e4e7";
      ctx.font = "25px sans-serif";
      wrapText(ctx, scene.narration, width - 140)
        .slice(0, 2)
        .forEach((line, idx) => ctx.fillText(line, 72, height - 128 + idx * 36));
      ctx.restore();
    }

    ctx.fillStyle = "rgba(39, 39, 42, 0.7)";
    ctx.fillRect(0, height - 6, width, 6);
    ctx.fillStyle = visualStyle === "whiteboard_sketch" ? "#ea580c" : "#38bdf8";
    ctx.fillRect(0, height - 6, width * globalT, 6);
  };

  const renderVideoWithCode = async () => {
    const canvas = canvasRef.current;
    if (!canvas || scenes.length === 0) return;
    setRendering(true);
    setProgress(0);
    setUploadMsg(null);
    if (videoUrl) URL.revokeObjectURL(videoUrl);
    setVideoUrl(null);

    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const canvasStream = canvas.captureStream(30);
    const tracks: MediaStreamTrack[] = [...canvasStream.getVideoTracks()];

    // Mix real Web Audio API soundtrack + transition chimes (or user audio file)
    let audioCtx: AudioContext | null = null;
    let userAudioEl: HTMLAudioElement | null = null;
    if (enableMusic || audioFile) {
      audioCtx = new AudioContext();
      const dest = audioCtx.createMediaStreamDestination();

      if (audioFile) {
        userAudioEl = new Audio(URL.createObjectURL(audioFile));
        const srcNode = audioCtx.createMediaElementSource(userAudioEl);
        srcNode.connect(dest);
        userAudioEl.play().catch(() => {});
      } else {
        // Warm ambient chord pad (C-G-Am-F feel)
        const freqs = [130.81, 196.0, 261.63, 329.63];
        const master = audioCtx.createGain();
        master.gain.value = 0.07;
        master.connect(dest);

        freqs.forEach((f) => {
          if (!audioCtx) return;
          const osc = audioCtx.createOscillator();
          osc.type = "triangle";
          osc.frequency.value = f;
          osc.connect(master);
          osc.start();
        });
      }
      tracks.push(...dest.stream.getAudioTracks());
    }

    const combinedStream = new MediaStream(tracks);
    const mimeType = MediaRecorder.isTypeSupported("video/webm;codecs=vp9,opus")
      ? "video/webm;codecs=vp9,opus"
      : "video/webm";
    const recorder = new MediaRecorder(combinedStream, { mimeType });
    const chunks: BlobPart[] = [];
    recorder.ondataavailable = (e) => {
      if (e.data.size > 0) chunks.push(e.data);
    };

    const donePromise = new Promise<Blob>((resolve) => {
      recorder.onstop = () => resolve(new Blob(chunks, { type: "video/webm" }));
    });

    recorder.start();

    const fps = 30;
    const sceneDurations = scenes.map((s) => Math.min(5, Math.max(2.5, s.duration_sec || 3)));
    const totalFrames = sceneDurations.reduce((a, b) => a + Math.round(b * fps), 0);
    let currentFrame = 0;

    for (let sIdx = 0; sIdx < scenes.length; sIdx++) {
      // Soft chime on each scene transition
      if (audioCtx && !audioFile) {
        const chime = audioCtx.createOscillator();
        const chimeGain = audioCtx.createGain();
        chime.type = "sine";
        chime.frequency.value = 523.25 + sIdx * 65;
        chimeGain.gain.setValueAtTime(0.08, audioCtx.currentTime);
        chimeGain.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + 0.45);
        chime.connect(chimeGain);
        chimeGain.connect(audioCtx.destination);
        chime.start();
        chime.stop(audioCtx.currentTime + 0.45);
      }

      const scene = scenes[sIdx];
      const frames = Math.round(sceneDurations[sIdx] * fps);
      for (let f = 0; f < frames; f++) {
        drawSceneFrame(ctx, scene, sIdx, f / frames, currentFrame / totalFrames);
        currentFrame++;
        if (currentFrame % 6 === 0) {
          setProgress(Math.round((currentFrame / totalFrames) * 100));
        }
        await new Promise((r) => setTimeout(r, 1000 / fps));
      }
    }

    recorder.stop();
    if (userAudioEl) userAudioEl.pause();
    if (audioCtx) await audioCtx.close();

    const blob = await donePromise;
    setVideoBlob(blob);
    setVideoUrl(URL.createObjectURL(blob));
    setProgress(100);
    setRendering(false);
  };

  const handleUploadToSupabase = async () => {
    if (!videoBlob || !projectId) return;
    setUploadMsg("Saving to cloud storage...");
    try {
      const filename = `${title.toLowerCase().replace(/[^a-z0-9]+/g, "-") || "video"}-${visualStyle}.webm`;
      const res = await api.media.requestUploadUrl({
        project_id: projectId,
        filename,
        mime_type: "video/webm",
        size_bytes: videoBlob.size,
        media_type: "video",
      });
      if (!res.storage_configured || !res.signed_url) {
        setUploadMsg(`Registered (${res.media_id}): ${res.message}`);
        return;
      }
      const putRes = await fetch(res.signed_url, {
        method: "PUT",
        headers: { "Content-Type": "video/webm" },
        body: videoBlob,
      });
      if (!putRes.ok) throw new Error(`Upload failed (${putRes.status})`);
      await api.media.completeUpload(res.media_id);
      setUploadMsg("Saved to Supabase Storage! Check Media Library.");
    } catch (err) {
      setUploadMsg(err instanceof Error ? err.message : "Upload failed");
    }
  };

  return (
    <div className="rounded-2xl border border-sky-500/30 bg-zinc-900/70 p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-sm font-semibold text-zinc-100 flex items-center gap-2">
            <Film className="h-4 w-4 text-sky-400" />
            Watermark-Free Video Renderer ({VIDEO_STYLES.find((s) => s.id === visualStyle)?.label})
          </h3>
          <p className="text-xs text-zinc-400">
            {width}×{height} · {loadedImages.length} HD background image(s) loaded · Audio track{" "}
            {enableMusic || audioFile ? "ON" : "OFF"}
          </p>
        </div>
        <button
          type="button"
          onClick={renderVideoWithCode}
          disabled={rendering || scenes.length === 0}
          className="inline-flex items-center gap-2 rounded-xl bg-sky-500 hover:bg-sky-400 disabled:opacity-50 px-5 py-2.5 text-xs font-semibold text-zinc-950"
        >
          <Play className="h-3.5 w-3.5" />
          {rendering ? `Rendering (${progress}%)...` : "Render Watermark-Free Video"}
        </button>
      </div>

      {/* Audio & Visual Controls */}
      <div className="flex flex-wrap items-center gap-3 text-xs bg-zinc-950/60 border border-zinc-800 rounded-xl p-3">
        <label className="inline-flex items-center gap-2 text-zinc-300 cursor-pointer">
          <input
            type="checkbox"
            checked={enableMusic}
            onChange={(e) => setEnableMusic(e.target.checked)}
          />
          <Volume2 className="h-3.5 w-3.5 text-sky-400" />
          Include Built-In Music &amp; SFX
        </label>

        <label className="inline-flex items-center gap-2 text-zinc-300 cursor-pointer">
          <input
            type="checkbox"
            checked={enableStockPhotos}
            onChange={(e) => setEnableStockPhotos(e.target.checked)}
          />
          Auto HD Background Photos
        </label>

        <label className="inline-flex items-center gap-1.5 rounded-lg border border-zinc-700 bg-zinc-900 hover:bg-zinc-800 px-2.5 py-1 text-zinc-200 cursor-pointer">
          <ImagePlus className="h-3.5 w-3.5 text-emerald-400" />
          Use My Images
          <input type="file" accept="image/*" multiple onChange={handleUserImages} className="hidden" />
        </label>

        <label className="inline-flex items-center gap-1.5 rounded-lg border border-zinc-700 bg-zinc-900 hover:bg-zinc-800 px-2.5 py-1 text-zinc-200 cursor-pointer">
          <Music className="h-3.5 w-3.5 text-amber-400" />
          {audioFile ? audioFile.name : "Add Voiceover / MP3"}
          <input
            type="file"
            accept="audio/*"
            onChange={(e) => setAudioFile(e.target.files?.[0] || null)}
            className="hidden"
          />
        </label>
      </div>

      <canvas
        ref={canvasRef}
        width={width}
        height={height}
        className={`rounded-xl border border-zinc-800 bg-black ${
          orientation === "landscape" ? "w-full max-w-xl aspect-video" : "w-64 aspect-[9/16]"
        } ${videoUrl ? "hidden" : "block"}`}
      />

      {videoUrl && (
        <div className="space-y-3">
          <video
            src={videoUrl}
            controls
            className={`rounded-xl border border-zinc-800 bg-black ${
              orientation === "landscape" ? "w-full max-w-xl aspect-video" : "w-64 aspect-[9/16]"
            }`}
          />
          <div className="flex flex-wrap gap-3">
            <a
              href={videoUrl}
              download={`${title.toLowerCase().replace(/[^a-z0-9]+/g, "-") || "video"}.webm`}
              className="inline-flex items-center gap-1.5 rounded-xl bg-zinc-800 hover:bg-zinc-700 px-4 py-2 text-xs font-medium text-zinc-100"
            >
              <Download className="h-3.5 w-3.5" />
              Download Video (.webm)
            </a>
            <button
              type="button"
              onClick={handleUploadToSupabase}
              className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 px-4 py-2 text-xs font-semibold text-zinc-950"
            >
              <UploadCloud className="h-3.5 w-3.5" />
              Save to Cloud Library
            </button>
          </div>
          {uploadMsg && <div className="text-xs text-emerald-300">{uploadMsg}</div>}
        </div>
      )}
    </div>
  );
}
