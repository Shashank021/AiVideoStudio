"use client";

import React, { useEffect, useState } from "react";
import { Bot, CheckCircle2, RefreshCw, Sparkles } from "lucide-react";
import { api } from "@/lib/api";

export default function MasterAgentPage() {
  const [data, setData] = useState<Awaited<ReturnType<typeof api.wizard.masterAgent>> | null>(null);
  const [training, setTraining] = useState(false);

  const load = () => {
    api.wizard.masterAgent().then(setData).catch(() => {});
  };

  useEffect(() => {
    load();
  }, []);

  const handleTrainNow = async () => {
    setTraining(true);
    try {
      await api.wizard.trainNow();
      load();
    } finally {
      setTraining(false);
    }
  };

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      <div className="rounded-2xl border border-emerald-500/30 bg-emerald-500/5 p-6 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div className="space-y-1">
          <h1 className="text-xl font-bold text-white flex items-center gap-2">
            <Bot className="h-6 w-6 text-emerald-400" />
            Master Supervisor Agent (24×7 Active)
          </h1>
          <p className="text-xs text-zinc-300">
            {data?.last_summary || "Monitoring all agents and learning from live internet trends."}
          </p>
        </div>
        <button
          onClick={handleTrainNow}
          disabled={training}
          className="inline-flex items-center gap-2 rounded-xl bg-emerald-500 hover:bg-emerald-400 disabled:opacity-50 px-4 py-2.5 text-xs font-semibold text-zinc-950 self-start"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${training ? "animate-spin" : ""}`} />
          {training ? "Learning..." : "Learn & Train Now"}
        </button>
      </div>

      {data?.learned_profile && Object.keys(data.learned_profile).length > 0 && (
        <div className="rounded-2xl border border-zinc-800 bg-zinc-900/60 p-5 space-y-2 text-xs">
          <div className="font-semibold text-sky-400 flex items-center gap-1.5">
            <Sparkles className="h-4 w-4" />
            Daily Learned Knowledge (Cycles Completed: {data.cycles_completed})
          </div>
          <div className="text-zinc-300">
            Best Format: <strong>{String(data.learned_profile.preferred_format || "short")}</strong> ·
            Best Orientation:{" "}
            <strong>{String(data.learned_profile.preferred_orientation || "landscape")}</strong> ·
            Optimal Duration:{" "}
            <strong>{String(data.learned_profile.optimal_duration_sec || 45)}s</strong>
          </div>
          {Array.isArray(data.learned_profile.internet_topics_learned) &&
            data.learned_profile.internet_topics_learned.length > 0 && (
              <div className="text-zinc-400 pt-1">
                Recent Internet Topics Learned:{" "}
                {(data.learned_profile.internet_topics_learned as string[]).join(" · ")}
              </div>
            )}
        </div>
      )}

      <div className="space-y-3">
        <h2 className="text-sm font-semibold text-zinc-200">
          Monitored Sub-Agents ({data?.monitored_agents.length ?? 0})
        </h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          {(data?.monitored_agents || []).map((ag) => (
            <div
              key={ag.id}
              className="rounded-xl border border-zinc-800 bg-zinc-900/60 p-4 flex items-start justify-between gap-3"
            >
              <div>
                <div className="text-sm font-semibold text-zinc-100">{ag.name}</div>
                <div className="text-xs text-zinc-400 mt-0.5">{ag.role}</div>
              </div>
              <span className="inline-flex items-center gap-1 text-[11px] px-2.5 py-0.5 rounded-full bg-emerald-500/10 text-emerald-300 border border-emerald-500/30 shrink-0">
                <CheckCircle2 className="h-3 w-3" />
                {ag.status}
              </span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
