"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Archive, FolderPlus, Pencil, Search, Trash2, ExternalLink } from "lucide-react";
import { api } from "@/lib/api";
import type { Project } from "@/lib/types";

export default function ProjectsPage() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [search, setSearch] = useState("");
  const [includeArchived, setIncludeArchived] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [showModal, setShowModal] = useState(false);
  const [editing, setEditing] = useState<Project | null>(null);
  const [form, setForm] = useState({
    name: "",
    description: "",
    brand_name: "",
    industry: "",
    target_audience: "",
    preferred_language: "en",
    content_tone: "informative",
    social_platforms: "youtube, instagram",
    content_objectives: "",
  });

  const loadProjects = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const list = await api.projects.list(includeArchived, search);
      setProjects(list);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load projects");
    } finally {
      setLoading(false);
    }
  }, [includeArchived, search]);

  useEffect(() => {
    loadProjects();
  }, [loadProjects]);

  const openCreate = () => {
    setEditing(null);
    setForm({
      name: "",
      description: "",
      brand_name: "",
      industry: "",
      target_audience: "",
      preferred_language: "en",
      content_tone: "informative",
      social_platforms: "youtube, instagram",
      content_objectives: "",
    });
    setShowModal(true);
  };

  const openEdit = (p: Project) => {
    setEditing(p);
    setForm({
      name: p.name,
      description: p.description,
      brand_name: p.brand_name,
      industry: p.industry,
      target_audience: p.target_audience,
      preferred_language: p.preferred_language,
      content_tone: p.content_tone,
      social_platforms: p.social_platforms.join(", "),
      content_objectives: p.content_objectives,
    });
    setShowModal(true);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    const payload = {
      name: form.name,
      description: form.description,
      brand_name: form.brand_name,
      industry: form.industry,
      target_audience: form.target_audience,
      preferred_language: form.preferred_language,
      content_tone: form.content_tone,
      social_platforms: form.social_platforms
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean),
      content_objectives: form.content_objectives,
    };

    try {
      if (editing) {
        await api.projects.update(editing.id, payload);
      } else {
        await api.projects.create(payload);
      }
      setShowModal(false);
      await loadProjects();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save project");
    }
  };

  const handleArchiveToggle = async (p: Project) => {
    await api.projects.update(p.id, { is_archived: !p.is_archived });
    await loadProjects();
  };

  const handleDelete = async (p: Project) => {
    if (!window.confirm(`Delete project "${p.name}" and all its isolated records?`)) return;
    await api.projects.delete(p.id);
    await loadProjects();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Projects</h1>
          <p className="text-sm text-zinc-400">
            Each project maintains isolated brand guidelines, assets, scripts, and history.
          </p>
        </div>
        <button
          onClick={openCreate}
          className="inline-flex items-center gap-2 rounded-lg bg-sky-500 hover:bg-sky-400 px-4 py-2 text-sm font-semibold text-zinc-950 transition self-start"
        >
          <FolderPlus className="h-4 w-4" />
          New Project
        </button>
      </div>

      <div className="flex flex-col sm:flex-row gap-3 items-stretch sm:items-center">
        <div className="relative flex-1">
          <Search className="h-4 w-4 text-zinc-500 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search projects by name or brand..."
            className="w-full rounded-lg border border-zinc-800 bg-zinc-900/60 pl-9 pr-3 py-2 text-sm text-zinc-100 focus:border-sky-500 focus:outline-none"
          />
        </div>
        <label className="inline-flex items-center gap-2 text-xs text-zinc-400 cursor-pointer select-none">
          <input
            type="checkbox"
            checked={includeArchived}
            onChange={(e) => setIncludeArchived(e.target.checked)}
            className="rounded border-zinc-700 bg-zinc-900"
          />
          Show archived
        </label>
      </div>

      {error && (
        <div className="rounded-xl border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-300">
          {error}
        </div>
      )}

      {loading ? (
        <div className="text-sm text-zinc-400 py-8">Loading projects...</div>
      ) : projects.length === 0 ? (
        <div className="rounded-xl border border-dashed border-zinc-800 p-10 text-center space-y-3">
          <div className="text-sm text-zinc-300 font-medium">No projects found</div>
          <p className="text-xs text-zinc-500">Create your first isolated video production project.</p>
          <button
            onClick={openCreate}
            className="inline-flex items-center gap-2 rounded-lg bg-zinc-800 hover:bg-zinc-700 px-4 py-2 text-xs font-medium text-zinc-100"
          >
            <FolderPlus className="h-3.5 w-3.5" />
            Create Project
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {projects.map((p) => (
            <div
              key={p.id}
              className="rounded-xl border border-zinc-800/80 bg-zinc-900/50 p-5 flex flex-col justify-between space-y-4"
            >
              <div className="space-y-2">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <h3 className="font-semibold text-zinc-100">{p.name}</h3>
                    <div className="text-xs text-zinc-400">
                      {p.brand_name || "No brand"} · {p.industry || "General"}
                    </div>
                  </div>
                  {p.is_archived && (
                    <span className="text-[11px] px-2 py-0.5 rounded-full bg-zinc-800 text-zinc-400">
                      Archived
                    </span>
                  )}
                </div>
                <p className="text-xs text-zinc-400 line-clamp-2">
                  {p.description || "No description provided."}
                </p>
                <div className="flex flex-wrap gap-1.5 pt-1">
                  <span className="text-[11px] px-2 py-0.5 rounded bg-zinc-800 text-zinc-300">
                    {p.preferred_language}
                  </span>
                  <span className="text-[11px] px-2 py-0.5 rounded bg-zinc-800 text-zinc-300">
                    {p.content_tone}
                  </span>
                  {p.social_platforms.map((plat) => (
                    <span
                      key={plat}
                      className="text-[11px] px-2 py-0.5 rounded bg-sky-500/10 text-sky-300 border border-sky-500/20"
                    >
                      {plat}
                    </span>
                  ))}
                </div>
              </div>

              <div className="flex items-center justify-between pt-3 border-t border-zinc-800/80">
                <Link
                  href={`/projects/${p.id}`}
                  className="inline-flex items-center gap-1.5 text-xs font-medium text-sky-400 hover:text-sky-300"
                >
                  Open Workspace
                  <ExternalLink className="h-3.5 w-3.5" />
                </Link>
                <div className="flex items-center gap-1">
                  <button
                    onClick={() => openEdit(p)}
                    title="Edit"
                    className="p-1.5 rounded-lg text-zinc-400 hover:bg-zinc-800 hover:text-zinc-100"
                  >
                    <Pencil className="h-3.5 w-3.5" />
                  </button>
                  <button
                    onClick={() => handleArchiveToggle(p)}
                    title={p.is_archived ? "Unarchive" : "Archive"}
                    className="p-1.5 rounded-lg text-zinc-400 hover:bg-zinc-800 hover:text-amber-300"
                  >
                    <Archive className="h-3.5 w-3.5" />
                  </button>
                  <button
                    onClick={() => handleDelete(p)}
                    title="Delete"
                    className="p-1.5 rounded-lg text-zinc-400 hover:bg-zinc-800 hover:text-red-400"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {showModal && (
        <div className="fixed inset-0 z-50 bg-black/70 flex items-center justify-center p-4">
          <div className="w-full max-w-lg rounded-2xl border border-zinc-800 bg-zinc-900 p-6 space-y-4 max-h-[90vh] overflow-y-auto">
            <h2 className="text-lg font-semibold">
              {editing ? "Edit Project" : "Create New Project"}
            </h2>
            <form onSubmit={handleSave} className="space-y-3 text-sm">
              <div>
                <label className="block text-xs text-zinc-400 mb-1">Project Name *</label>
                <input
                  required
                  value={form.name}
                  onChange={(e) => setForm({ ...form, name: e.target.value })}
                  className="w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-zinc-100"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs text-zinc-400 mb-1">Brand Name</label>
                  <input
                    value={form.brand_name}
                    onChange={(e) => setForm({ ...form, brand_name: e.target.value })}
                    className="w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-zinc-100"
                  />
                </div>
                <div>
                  <label className="block text-xs text-zinc-400 mb-1">Industry</label>
                  <input
                    value={form.industry}
                    onChange={(e) => setForm({ ...form, industry: e.target.value })}
                    className="w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-zinc-100"
                  />
                </div>
              </div>
              <div>
                <label className="block text-xs text-zinc-400 mb-1">Description</label>
                <textarea
                  rows={2}
                  value={form.description}
                  onChange={(e) => setForm({ ...form, description: e.target.value })}
                  className="w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-zinc-100"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs text-zinc-400 mb-1">Language</label>
                  <input
                    value={form.preferred_language}
                    onChange={(e) => setForm({ ...form, preferred_language: e.target.value })}
                    className="w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-zinc-100"
                  />
                </div>
                <div>
                  <label className="block text-xs text-zinc-400 mb-1">Content Tone</label>
                  <input
                    value={form.content_tone}
                    onChange={(e) => setForm({ ...form, content_tone: e.target.value })}
                    className="w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-zinc-100"
                  />
                </div>
              </div>
              <div>
                <label className="block text-xs text-zinc-400 mb-1">Target Audience</label>
                <input
                  value={form.target_audience}
                  onChange={(e) => setForm({ ...form, target_audience: e.target.value })}
                  className="w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-zinc-100"
                />
              </div>
              <div>
                <label className="block text-xs text-zinc-400 mb-1">
                  Social Platforms (comma separated)
                </label>
                <input
                  value={form.social_platforms}
                  onChange={(e) => setForm({ ...form, social_platforms: e.target.value })}
                  className="w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-zinc-100"
                />
              </div>
              <div>
                <label className="block text-xs text-zinc-400 mb-1">Content Objectives</label>
                <textarea
                  rows={2}
                  value={form.content_objectives}
                  onChange={(e) => setForm({ ...form, content_objectives: e.target.value })}
                  className="w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-zinc-100"
                />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowModal(false)}
                  className="rounded-lg border border-zinc-700 px-4 py-2 text-xs text-zinc-300 hover:bg-zinc-800"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="rounded-lg bg-sky-500 hover:bg-sky-400 px-4 py-2 text-xs font-semibold text-zinc-950"
                >
                  {editing ? "Save Changes" : "Create Project"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
