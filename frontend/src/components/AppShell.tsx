"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Activity,
  Bot,
  Film,
  FolderKanban,
  Menu,
  Sparkles,
  X,
} from "lucide-react";
import { api } from "@/lib/api";

const NAV_ITEMS = [
  { href: "/", label: "Create Video", icon: Sparkles },
  { href: "/agents", label: "Master Agent 24×7", icon: Bot },
  { href: "/media", label: "Saved Videos", icon: Film },
  { href: "/projects", label: "Workspaces", icon: FolderKanban },
  { href: "/monitor", label: "System Health", icon: Activity },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [botActive, setBotActive] = useState<boolean>(true);

  useEffect(() => {
    api.wizard
      .masterAgent()
      .then((res) => setBotActive(res.enabled))
      .catch(() => {});
  }, [pathname]);

  const sidebarContent = (
    <div className="flex h-full flex-col justify-between bg-zinc-950 border-r border-zinc-800/80 p-4">
      <div>
        <div className="flex items-center gap-2.5 px-2 py-2 mb-6">
          <div className="h-9 w-9 rounded-xl bg-gradient-to-br from-sky-400 to-indigo-500 flex items-center justify-center text-zinc-950 shadow-lg shadow-sky-500/20">
            <Sparkles className="h-5 w-5" />
          </div>
          <div>
            <div className="text-sm font-bold text-zinc-100 leading-tight">AI Video Studio</div>
            <div className="text-[11px] text-emerald-400">Free · Watermark-Free</div>
          </div>
        </div>

        <nav className="space-y-1.5">
          {NAV_ITEMS.map((item) => {
            const active =
              item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setMobileOpen(false)}
                className={`flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition ${
                  active
                    ? "bg-sky-500/15 text-sky-300 border border-sky-500/30"
                    : "text-zinc-400 hover:bg-zinc-900 hover:text-zinc-100 border border-transparent"
                }`}
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>
      </div>

      <div className="rounded-xl border border-emerald-500/20 bg-emerald-500/5 p-3 text-xs space-y-1">
        <div className="flex items-center gap-2 font-semibold text-emerald-300">
          <span className={`h-2 w-2 rounded-full ${botActive ? "bg-emerald-400 animate-pulse" : "bg-zinc-500"}`} />
          Master Agent {botActive ? "24×7 Active" : "Paused"}
        </div>
        <div className="text-[11px] text-zinc-400">
          Monitoring all agents &amp; learning daily trends.
        </div>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-zinc-950 text-zinc-100 flex">
      <aside className="hidden lg:block w-64 shrink-0 sticky top-0 h-screen">
        {sidebarContent}
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="w-64 h-full">{sidebarContent}</div>
          <div className="flex-1 bg-black/60" onClick={() => setMobileOpen(false)} />
        </div>
      )}

      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-14 border-b border-zinc-800/80 bg-zinc-950/90 backdrop-blur px-4 lg:px-8 flex items-center justify-between sticky top-0 z-30">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(!mobileOpen)}
              className="lg:hidden p-1.5 rounded-lg border border-zinc-800 text-zinc-400 hover:text-white"
              aria-label="Toggle Menu"
            >
              {mobileOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
            </button>
            <span className="text-xs text-zinc-400">
              No Login · No API Keys · No Watermark
            </span>
          </div>
          <Link
            href="/agents"
            className="text-xs text-emerald-300 hover:underline flex items-center gap-1.5"
          >
            <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
            7 Agents Online
          </Link>
        </header>

        <main className="flex-1 p-4 lg:p-8 max-w-6xl w-full mx-auto">{children}</main>
      </div>
    </div>
  );
}
