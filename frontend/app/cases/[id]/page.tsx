"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api, CHAINS } from "@/lib/api";

interface Wallet {
  id: string;
  chain: string;
  address: string;
  attribution_status: string;
  risk_score: number;
}
interface Run {
  id: string;
  root_wallet: string;
  status: string;
  started_at: string;
  result_summary: any;
}

const DEMO_ADDRESSES = [
  { label: "Demo 1 · Direct attribution", chain: "ETH", address: "0xSUSPECT0001" },
  { label: "Demo 2 · Complex layering + mixer", chain: "ETH", address: "0xSUSPECT0002" },
  { label: "Demo 3 · Cross-chain via bridge", chain: "ETH", address: "0xSUSPECT0003" },
  { label: "Demo 4 · Uncertainty (weak signal)", chain: "BTC", address: "1SUSPECT0004" },
];

export default function CaseDetailPage({ params }: { params: { id: string } }) {
  const router = useRouter();
  const caseId = params.id;
  const [caseInfo, setCaseInfo] = useState<any>(null);
  const [wallets, setWallets] = useState<Wallet[]>([]);
  const [runs, setRuns] = useState<Run[]>([]);
  const [chain, setChain] = useState("ETH");
  const [address, setAddress] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [starting, setStarting] = useState<string | null>(null);

  async function loadAll() {
    const [c, w, r] = await Promise.all([
      api.getCase(caseId),
      api.listCaseWallets(caseId),
      api.listCaseRuns(caseId),
    ]);
    setCaseInfo(c);
    setWallets(w);
    setRuns(r);
  }

  useEffect(() => {
    loadAll().catch((e) => setError(e.message));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [caseId]);

  async function submitWallet(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await api.submitWallet(caseId, { chain, address });
      setAddress("");
      await loadAll();
    } catch (err: any) {
      setError(err.message);
    }
  }

  async function runAnalysis(walletId: string) {
    setStarting(walletId);
    setError(null);
    try {
      const run = await api.startAnalysis(caseId, walletId);
      router.push(`/cases/${caseId}/runs/${run.id}`);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setStarting(null);
    }
  }

  function useDemo(d: (typeof DEMO_ADDRESSES)[number]) {
    setChain(d.chain);
    setAddress(d.address);
  }

  return (
    <main className="max-w-5xl mx-auto px-4 py-8">
      <button onClick={() => router.push("/dashboard")} className="text-xs text-slate-500 hover:text-accent mb-4">
        ← All cases
      </button>

      {caseInfo && (
        <header className="mb-6">
          <h1 className="text-xl font-bold text-white">{caseInfo.title}</h1>
          <p className="text-xs text-slate-500">{caseInfo.case_number} · {caseInfo.status}</p>
        </header>
      )}

      <div className="grid md:grid-cols-2 gap-6">
        <section className="card p-5">
          <h2 className="text-sm font-semibold text-white mb-3">Submit suspect wallet</h2>
          <form onSubmit={submitWallet} className="space-y-3">
            <div className="flex gap-2">
              <select
                value={chain}
                onChange={(e) => setChain(e.target.value)}
                className="bg-[#0a1224] border border-[#1f2c4d] rounded-lg px-3 py-2 text-sm outline-none"
              >
                {CHAINS.map((c) => (
                  <option key={c} value={c}>{c}</option>
                ))}
              </select>
              <input
                required
                value={address}
                onChange={(e) => setAddress(e.target.value)}
                placeholder="Wallet address"
                className="flex-1 bg-[#0a1224] border border-[#1f2c4d] rounded-lg px-3 py-2 text-sm outline-none focus:border-accent"
              />
            </div>
            {error && <p className="text-sm text-red-400">{error}</p>}
            <button type="submit" className="bg-accent hover:bg-blue-600 rounded-lg px-4 py-2 text-sm font-medium">
              Submit wallet
            </button>
          </form>

          <div className="mt-4 pt-4 border-t border-[#1f2c4d]">
            <p className="text-xs text-slate-500 mb-2">Offline demo fixtures (jury script §55):</p>
            <div className="space-y-1">
              {DEMO_ADDRESSES.map((d) => (
                <button
                  key={d.address}
                  onClick={() => useDemo(d)}
                  className="w-full text-left text-xs text-slate-300 hover:text-accent px-2 py-1 rounded hover:bg-white/5"
                >
                  {d.label}
                </button>
              ))}
            </div>
          </div>
        </section>

        <section className="card p-5">
          <h2 className="text-sm font-semibold text-white mb-3">Case wallets</h2>
          {wallets.length === 0 ? (
            <p className="text-xs text-slate-500">No wallets submitted yet.</p>
          ) : (
            <div className="space-y-2">
              {wallets.map((w) => (
                <div key={w.id} className="flex items-center justify-between bg-[#0a1224] rounded-lg px-3 py-2">
                  <div>
                    <p className="text-sm text-white font-mono">{w.address}</p>
                    <p className="text-xs text-slate-500">{w.chain} · {w.attribution_status}</p>
                  </div>
                  <button
                    onClick={() => runAnalysis(w.id)}
                    disabled={starting === w.id}
                    className="bg-accent hover:bg-blue-600 disabled:opacity-50 rounded-lg px-3 py-1.5 text-xs font-medium"
                  >
                    {starting === w.id ? "Analyzing…" : "Run analysis"}
                  </button>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>

      <section className="card p-5 mt-6">
        <h2 className="text-sm font-semibold text-white mb-3">Analysis runs</h2>
        {runs.length === 0 ? (
          <p className="text-xs text-slate-500">No analysis runs yet.</p>
        ) : (
          <div className="space-y-2">
            {runs.map((r) => (
              <button
                key={r.id}
                onClick={() => router.push(`/cases/${caseId}/runs/${r.id}`)}
                className="w-full text-left flex items-center justify-between bg-[#0a1224] hover:bg-[#152245] rounded-lg px-3 py-2 transition-colors"
              >
                <div>
                  <p className="text-sm text-white font-mono">{r.root_wallet}</p>
                  <p className="text-xs text-slate-500">
                    {r.result_summary?.top_candidate
                      ? `Top candidate: ${r.result_summary.top_candidate}`
                      : "No labeled candidate reached"}
                  </p>
                </div>
                <span className="badge bg-slate-500/20 text-slate-300">{r.status}</span>
              </button>
            ))}
          </div>
        )}
      </section>
    </main>
  );
}
