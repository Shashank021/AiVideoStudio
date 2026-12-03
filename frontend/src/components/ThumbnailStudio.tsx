"use client";

import React, { useEffect, useState } from "react";
import { Download, Image as ImageIcon } from "lucide-react";

interface ThumbnailItem {
  id: number;
  headline: string;
  badge: string;
  accent: string;
  bg_image: string | null;
}

export function ThumbnailStudio({ items }: { items: ThumbnailItem[] }) {
  const [previews, setPreviews] = useState<Record<number, string>>({});

  useEffect(() => {
    let cancelled = false;

    const renderThumb = async (item: ThumbnailItem) => {
      const canvas = document.createElement("canvas");
      canvas.width = 1280;
      canvas.height = 720;
      const ctx = canvas.getContext("2d");
      if (!ctx) return "";

      // Dark gradient base
      const grad = ctx.createLinearGradient(0, 0, 1280, 720);
      grad.addColorStop(0, "#09090b");
      grad.addColorStop(0.55, "#0f172a");
      grad.addColorStop(1, "#09090b");
      ctx.fillStyle = grad;
      ctx.fillRect(0, 0, 1280, 720);

      // Optional HD photo background
      if (item.bg_image) {
        try {
          const img = new Image();
          img.crossOrigin = "anonymous";
          await new Promise<void>((resolve, reject) => {
            img.onload = () => resolve();
            img.onerror = () => reject();
            img.src = item.bg_image!;
          });
          ctx.drawImage(img, 0, 0, 1280, 720);
          const overlay = ctx.createLinearGradient(0, 0, 1280, 0);
          overlay.addColorStop(0, "rgba(9, 9, 11, 0.92)");
          overlay.addColorStop(0.65, "rgba(9, 9, 11, 0.65)");
          overlay.addColorStop(1, "rgba(9, 9, 11, 0.35)");
          ctx.fillStyle = overlay;
          ctx.fillRect(0, 0, 1280, 720);
        } catch {
          // fallback to gradient
        }
      }

      // Accent glow orb
      ctx.fillStyle = item.accent;
      ctx.globalAlpha = 0.16;
      ctx.beginPath();
      ctx.arc(1050, 180, 260, 0, Math.PI * 2);
      ctx.fill();
      ctx.globalAlpha = 1;

      // Badge pill
      ctx.fillStyle = item.accent;
      ctx.fillRect(88, 130, 260, 46);
      ctx.fillStyle = "#09090b";
      ctx.font = "bold 22px sans-serif";
      ctx.fillText(item.badge, 110, 161);

      // Bold headline
      ctx.fillStyle = "#ffffff";
      ctx.font = "900 72px sans-serif";
      const words = item.headline.split(" ");
      let line = "";
      let y = 270;
      for (const w of words) {
        const test = line ? `${line} ${w}` : w;
        if (ctx.measureText(test).width > 980 && line) {
          ctx.fillText(line, 88, y);
          line = w;
          y += 88;
        } else {
          line = test;
        }
      }
      if (line) ctx.fillText(line, 88, y);

      return canvas.toDataURL("image/png");
    };

    Promise.all(items.map(async (it) => [it.id, await renderThumb(it)] as const)).then(
      (entries) => {
        if (!cancelled) {
          setPreviews(Object.fromEntries(entries));
        }
      }
    );

    return () => {
      cancelled = true;
    };
  }, [items]);

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2 text-sm font-semibold text-zinc-100">
        <ImageIcon className="h-4 w-4 text-sky-400" />
        Step 5: Your High-Quality Watermark-Free Thumbnails (1280×720 PNG)
      </div>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {items.map((item) => {
          const src = previews[item.id];
          return (
            <div
              key={item.id}
              className="rounded-2xl border border-zinc-800 bg-zinc-900/70 p-3 space-y-3"
            >
              {src ? (
                <img
                  src={src}
                  alt={item.headline}
                  className="w-full aspect-video rounded-xl object-cover border border-zinc-800"
                />
              ) : (
                <div className="w-full aspect-video rounded-xl bg-zinc-950 flex items-center justify-center text-xs text-zinc-500">
                  Rendering thumbnail...
                </div>
              )}
              {src && (
                <a
                  href={src}
                  download={`thumbnail-${item.id}.png`}
                  className="w-full inline-flex items-center justify-center gap-2 rounded-xl bg-sky-500 hover:bg-sky-400 py-2 text-xs font-semibold text-zinc-950 transition"
                >
                  <Download className="h-3.5 w-3.5" />
                  Download Thumbnail #{item.id}
                </a>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
