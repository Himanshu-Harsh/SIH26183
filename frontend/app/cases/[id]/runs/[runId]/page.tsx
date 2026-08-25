"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api, CONFIDENCE_COLORS, SEVERITY_COLORS } from "@/lib/api";
import GraphView from "@/components/GraphView";

export default function RunResultPage({ params }: { params: { id: string; runId: string } }) {
  const router = useRouter();
  const { id: caseId, runId } = params;
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [downloading, setDownloading] = useState(false);

  useEffect(() => {
    api.getAnalysis(caseId, runId).then(setData).catch((e) => setError(e.message));
  }, [caseId, runId]);

  async function downloadReport() {
    setDownloading(true);
    try {
      const blob = await api.downloadReport(caseId, runId);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `investigation_report_${runId.slice(0, 8)}.pdf`;
      a.click();
      window.URL.revokeObjectURL(url);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setDownloading(false);
    }
  }

  if (error) return <main className="max-w-5xl mx-auto px-4 py-8 text-red-400 text-sm">{error}</main>;
  if (!data) return <main className="max-w-5xl mx-auto px-4 py-8 text-slate-500 text-sm">Loading analysis…</main>;

  const { run, graph, candidates, evidence, risk, typologies } = data;
  const risk0 = risk[0];

  return (
    <main className="max-w-5xl mx-auto px-4 py-8">
      <button onClick={() => router.push(`/cases/${caseId}`)} className="text-xs text-slate-500 hover:text-accent mb-4">
        ← Back to case
      </button>

      <header className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-xl font-bold text-white font-mono">{run.root_wallet}</h1>
          <p className="text-xs text-slate-500">
            Run {run.id.slice(0, 8)} · algorithm v{run.algorithm_version} · {run.status}
          </p>
        </div>
        <button
          onClick={downloadReport}
          disabled={downloading}
          className="bg-accent hover:bg-blue-600 disabled:opacity-50 rounded-lg px-4 py-2 text-sm font-medium"
        >
          {downloading ? "Generating…" : "⬇ Investigation report (PDF)"}
        </button>
      </header>

      <section className="card p-5 mb-6">
        <h2 className="text-sm font-semibold text-white mb-3">Fund-flow graph</h2>
        <GraphView nodes={graph.nodes} edges={graph.edges} rootId={run.root_wallet} />
      </section>

      <div className="grid md:grid-cols-2 gap-6 mb-6">
        <section className="card p-5">
          <h2 className="text-sm font-semibold text-white mb-3">Attribution candidates</h2>
          {candidates.length === 0 ? (
            <p className="text-xs text-slate-500">
              No labeled exchange/VASP candidate was reached within the trace depth. Attribution remains <b>UNKNOWN</b> —
              the system does not overclaim.
            </p>
          ) : (
            <div className="space-y-3">
              {candidates.map((c: any) => (
                <div key={c.entity_id} className="bg-[#0a1224] rounded-lg p-3">
                  <div className="flex items-center justify-between mb-1">
                    <p className="text-sm font-medium text-white">
                      #{c.rank} {c.entity_name}
                      {c.direct_deposit_flag && <span className="ml-2 badge bg-red-500/20 text-red-300">DIRECT DEPOSIT</span>}
                    </p>
                    <span
                      className="badge"
                      style={{ backgroundColor: `${CONFIDENCE_COLORS[c.confidence_band]}30`, color: CONFIDENCE_COLORS[c.confidence_band] }}
                    >
                      {c.confidence_band} ({(c.confidence * 100).toFixed(0)}%)
                    </span>
                  </div>
                  <p className="text-xs text-slate-500">
                    {c.entity_type} · path distance {c.path_distance} hop(s) · evidence score {c.evidence_score.toFixed(2)}
                  </p>
                  <p className="text-xs text-slate-400 mt-1">{c.limitations}</p>
                </div>
              ))}
            </div>
          )}
        </section>

        <section className="card p-5">
          <h2 className="text-sm font-semibold text-white mb-3">Risk assessment</h2>
          {risk0 && (
            <>
              <div className="flex items-center gap-3 mb-3">
                <div className="text-3xl font-bold text-white">{risk0.score}</div>
                <span
                  className="badge"
                  style={{ backgroundColor: `${SEVERITY_COLORS[risk0.severity]}30`, color: SEVERITY_COLORS[risk0.severity] }}
                >
                  {risk0.severity}
                </span>
              </div>
              <div className="space-y-1">
                {Object.entries(risk0.factors)
                  .filter(([, v]) => (v as number) > 0)
                  .map(([k, v]) => (
                    <div key={k} className="flex items-center justify-between text-xs">
                      <span className="text-slate-400">{k.replace(/_/g, " ")}</span>
                      <span className="text-slate-300">+{v as number}</span>
                    </div>
                  ))}
              </div>
            </>
          )}
        </section>
      </div>

      <section className="card p-5 mb-6">
        <h2 className="text-sm font-semibold text-white mb-3">Detected typologies</h2>
        {typologies.length === 0 ? (
          <p className="text-xs text-slate-500">No laundering typologies detected.</p>
        ) : (
          <div className="grid md:grid-cols-2 gap-3">
            {typologies.map((t: any, i: number) => (
              <div key={i} className="bg-[#0a1224] rounded-lg p-3">
                <p className="text-sm font-medium text-white">{t.pattern_name}</p>
                <p className="text-xs text-slate-500 mb-1">{t.rule_id} · confidence {(t.confidence * 100).toFixed(0)}%</p>
                <p className="text-xs text-slate-400">{t.explanation}</p>
              </div>
            ))}
          </div>
        )}
      </section>

      <section className="card p-5">
        <h2 className="text-sm font-semibold text-white mb-3">Evidence log</h2>
        <div className="space-y-1 max-h-64 overflow-y-auto">
          {evidence.map((e: any) => (
            <div key={e.id} className="flex items-center justify-between text-xs bg-[#0a1224] rounded px-3 py-2">
              <div>
                <span className="text-slate-300">{e.description}</span>
                <span className="text-slate-600 ml-2">[{e.evidence_type} · {e.source_type}]</span>
              </div>
              <span className="text-slate-500">{(e.confidence * 100).toFixed(0)}%</span>
            </div>
          ))}
        </div>
      </section>
    </main>
  );
}
