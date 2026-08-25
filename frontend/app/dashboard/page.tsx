"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api, clearToken } from "@/lib/api";

interface CaseItem {
  id: string;
  case_number: string;
  title: string;
  status: string;
  priority: string;
  created_at: string;
}

export default function DashboardPage() {
  const router = useRouter();
  const [cases, setCases] = useState<CaseItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [complaintRef, setComplaintRef] = useState("");
  const [error, setError] = useState<string | null>(null);

  async function loadCases() {
    try {
      const data = await api.listCases();
      setCases(data);
    } catch (err: any) {
      if (err.message?.includes("credentials") || err.message?.includes("validate")) {
        router.push("/");
      }
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadCases();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      const c = await api.createCase({ title, description, complaint_reference: complaintRef });
      setShowForm(false);
      setTitle("");
      setDescription("");
      setComplaintRef("");
      router.push(`/cases/${c.id}`);
    } catch (err: any) {
      setError(err.message);
    }
  }

  function logout() {
    clearToken();
    router.push("/");
  }

  return (
    <main className="max-w-5xl mx-auto px-4 py-8">
      <header className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-xl font-bold text-white">Investigation Cases</h1>
          <p className="text-xs text-slate-500">SIH26183 — Crypto Fraud Attribution Platform</p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={() => setShowForm((s) => !s)}
            className="bg-accent hover:bg-blue-600 rounded-lg px-4 py-2 text-sm font-medium"
          >
            + New Case
          </button>
          <button
            onClick={logout}
            className="border border-[#1f2c4d] hover:border-accent rounded-lg px-4 py-2 text-sm"
          >
            Log out
          </button>
        </div>
      </header>

      {showForm && (
        <form onSubmit={handleCreate} className="card p-5 mb-6 space-y-3">
          <div>
            <label className="text-xs text-slate-400 block mb-1">Title</label>
            <input
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="w-full bg-[#0a1224] border border-[#1f2c4d] rounded-lg px-3 py-2 text-sm outline-none focus:border-accent"
              placeholder="e.g. Complaint #4521 — UPI-to-crypto fraud"
            />
          </div>
          <div>
            <label className="text-xs text-slate-400 block mb-1">Complaint reference</label>
            <input
              value={complaintRef}
              onChange={(e) => setComplaintRef(e.target.value)}
              className="w-full bg-[#0a1224] border border-[#1f2c4d] rounded-lg px-3 py-2 text-sm outline-none focus:border-accent"
            />
          </div>
          <div>
            <label className="text-xs text-slate-400 block mb-1">Description</label>
            <textarea
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              className="w-full bg-[#0a1224] border border-[#1f2c4d] rounded-lg px-3 py-2 text-sm outline-none focus:border-accent"
              rows={2}
            />
          </div>
          {error && <p className="text-sm text-red-400">{error}</p>}
          <button type="submit" className="bg-accent hover:bg-blue-600 rounded-lg px-4 py-2 text-sm font-medium">
            Create case
          </button>
        </form>
      )}

      {loading ? (
        <p className="text-slate-500 text-sm">Loading…</p>
      ) : cases.length === 0 ? (
        <p className="text-slate-500 text-sm">No cases yet. Create one to begin an investigation.</p>
      ) : (
        <div className="space-y-2">
          {cases.map((c) => (
            <button
              key={c.id}
              onClick={() => router.push(`/cases/${c.id}`)}
              className="w-full text-left card p-4 hover:border-accent transition-colors flex items-center justify-between"
            >
              <div>
                <p className="text-sm font-medium text-white">{c.title}</p>
                <p className="text-xs text-slate-500">{c.case_number}</p>
              </div>
              <div className="flex items-center gap-3">
                <span className="badge bg-blue-500/20 text-blue-300">{c.priority}</span>
                <span className="badge bg-emerald-500/20 text-emerald-300">{c.status}</span>
              </div>
            </button>
          ))}
        </div>
      )}
    </main>
  );
}
