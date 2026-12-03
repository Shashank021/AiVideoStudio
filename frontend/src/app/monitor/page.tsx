"use client";

import React, { useEffect, useState } from "react";
import { Activity, Database, HardDrive, Server } from "lucide-react";
import { api } from "@/lib/api";
import type { ProviderInfo, SystemHealth } from "@/lib/types";

export default function SystemMonitorPage() {
  const [health, setHealth] = useState<SystemHealth | null>(null);
  const [providers, setProviders] = useState<ProviderInfo[]>([]);
  const [events, setEvents] = useState<
    Array<{ id: string; event_type: string; severity: string; source: string; message: string; created_at: string }>
  >([]);

  useEffect(() => {
    Promise.all([api.system.health(), api.system.providers(), api.system.events()])
      .then(([h, p, e]) => {
        setHealth(h);
        setProviders(p.providers);
        setEvents(e);
      })
      .catch(() => {});
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">System Monitor</h1>
        <p className="text-sm text-zinc-400">
          Live cloud backend health, database connectivity, remote worker availability, and audit events.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="rounded-xl border border-zinc-800/80 bg-zinc-900/50 p-4 space-y-2">
          <div className="flex items-center gap-2 text-xs text-zinc-400">
            <Database className="h-4 w-4 text-sky-400" />
            Database Connection
          </div>
          <div className="text-sm font-semibold">
            {health?.database.connected ? "Connected" : "Disconnected"}
          </div>
          <div className="text-xs text-zinc-500">{health?.database.mode || "Checking..."}</div>
        </div>

        <div className="rounded-xl border border-zinc-800/80 bg-zinc-900/50 p-4 space-y-2">
          <div className="flex items-center gap-2 text-xs text-zinc-400">
            <HardDrive className="h-4 w-4 text-emerald-400" />
            Object Storage
          </div>
          <div className="text-sm font-semibold">
            {health?.storage.configured ? "Supabase Storage Ready" : "Not Configured"}
          </div>
          <div className="text-xs text-zinc-500">Bucket: {health?.storage.bucket || "-"}</div>
        </div>

        <div className="rounded-xl border border-zinc-800/80 bg-zinc-900/50 p-4 space-y-2">
          <div className="flex items-center gap-2 text-xs text-zinc-400">
            <Server className="h-4 w-4 text-violet-400" />
            Remote Providers Online
          </div>
          <div className="text-sm font-semibold">
            {health?.providers.online ?? 0} / {health?.providers.total ?? 0}
          </div>
          <div className="text-xs text-zinc-500">Free-first, no silent paid fallback</div>
        </div>
      </div>

      <div className="rounded-xl border border-zinc-800/80 bg-zinc-900/50 p-5 space-y-3">
        <h2 className="text-sm font-semibold text-zinc-200 flex items-center gap-2">
          <Activity className="h-4 w-4 text-sky-400" />
          Remote Provider & Worker Status
        </h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="text-zinc-500 border-b border-zinc-800">
              <tr>
                <th className="py-2 pr-4">Provider</th>
                <th className="py-2 pr-4">Category</th>
                <th className="py-2 pr-4">Tier</th>
                <th className="py-2 pr-4">Status</th>
                <th className="py-2">Limits / Notes</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-zinc-800/60">
              {providers.map((p) => (
                <tr key={p.provider_id}>
                  <td className="py-2.5 pr-4 font-medium text-zinc-200">{p.name}</td>
                  <td className="py-2.5 pr-4 text-zinc-400 uppercase">{p.category}</td>
                  <td className="py-2.5 pr-4 text-zinc-300">{p.tier}</td>
                  <td className="py-2.5 pr-4">
                    <span
                      className={`px-2 py-0.5 rounded-full border text-[11px] ${
                        p.operational_status === "online"
                          ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-300"
                          : "border-zinc-700 bg-zinc-800 text-zinc-400"
                      }`}
                    >
                      {p.operational_status}
                    </span>
                  </td>
                  <td className="py-2.5 text-zinc-500">{p.notes || p.cost_info}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="rounded-xl border border-zinc-800/80 bg-zinc-900/50 p-5 space-y-3">
        <h2 className="text-sm font-semibold text-zinc-200">Recent System Events</h2>
        {events.length === 0 ? (
          <div className="text-xs text-zinc-500">No system events recorded yet.</div>
        ) : (
          <div className="divide-y divide-zinc-800/80 text-xs">
            {events.map((ev) => (
              <div key={ev.id} className="py-2 flex items-center justify-between gap-4">
                <div>
                  <span className="font-mono text-zinc-400 mr-2">[{ev.source}]</span>
                  <span className="text-zinc-200">{ev.message}</span>
                </div>
                <span className="text-zinc-500 shrink-0">
                  {new Date(ev.created_at).toLocaleString()}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
