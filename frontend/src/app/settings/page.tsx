"use client";

import React, { useEffect, useState } from "react";
import { ShieldCheck } from "lucide-react";
import { api } from "@/lib/api";
import type { ProviderInfo } from "@/lib/types";

export default function SettingsPage() {
  const [providers, setProviders] = useState<ProviderInfo[]>([]);

  useEffect(() => {
    api.system
      .providers()
      .then((res) => setProviders(res.providers))
      .catch(() => {});
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Settings & Provider Registry</h1>
        <p className="text-sm text-zinc-400">
          Cloud-first provider governance. Free-tier keys are configured in{" "}
          <code className="text-zinc-200">backend/.env</code> (never exposed to browser code).
        </p>
      </div>

      <div className="rounded-xl border border-emerald-500/20 bg-emerald-500/5 p-4 flex items-start gap-3 text-xs text-emerald-200">
        <ShieldCheck className="h-4 w-4 text-emerald-400 shrink-0 mt-0.5" />
        <div>
          <strong>Cost Protection Active:</strong> Paid providers are never auto-enabled. When a free
          provider reaches its quota, jobs pause or offer another explicitly configured free provider.
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {providers.map((p) => (
          <div
            key={p.provider_id}
            className="rounded-xl border border-zinc-800/80 bg-zinc-900/50 p-4 space-y-2 text-xs"
          >
            <div className="flex items-center justify-between">
              <div className="font-semibold text-sm text-zinc-100">{p.name}</div>
              <span
                className={`px-2 py-0.5 rounded-full border text-[11px] ${
                  p.auth_configured
                    ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-300"
                    : "border-zinc-700 bg-zinc-800 text-zinc-400"
                }`}
              >
                {p.operational_status}
              </span>
            </div>
            <div className="text-zinc-400">{p.cost_info}</div>
            <div className="text-zinc-500">
              Max Input: {p.max_input_size} · Max Output: {p.max_output_size}
            </div>
            <div className="flex flex-wrap gap-1.5 pt-1">
              {p.capabilities.map((cap) => (
                <span key={cap} className="px-2 py-0.5 rounded bg-zinc-800 text-zinc-300">
                  {cap}
                </span>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
