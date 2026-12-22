import { AlertTriangle, Brain, CheckCircle2, Target, TrendingUp, XCircle } from "lucide-react";
import MasteryBar from "./MasteryBar";

export default function StudentFullReportCard({ report, showHeader = true }) {
  const pred = report.prediction_summary || {};
  const ig = report.information_gain_summary || {};
  const bktParams = report.bkt_parameters || [];
  const trace = report.full_response_trace || [];
  const misconceptions = report.misconceptions || [];

  return (
    <section className="card p-6 space-y-6 break-inside-avoid print:shadow-none print:border-slate-300">
      {showHeader && (
        <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-200 pb-4">
          <div>
            <h2 className="text-xl font-bold text-slate-900">{report.full_name}</h2>
            <p className="text-xs text-slate-500">
              {report.student_code} · {report.email ? `${report.email} · ` : ""}
              {report.grade_level} · {report.completed_assessments}{" "}
              completed assessment(s) · {report.total_responses} response(s)
            </p>
          </div>
          <div className="flex flex-wrap gap-2 text-xs">
            <span className="rounded-full bg-blue-50 border border-blue-200 px-3 py-1 font-semibold text-blue-700">
              Avg Mastery: {Math.round(report.average_mastery * 100)}%
            </span>
            <span className="rounded-full bg-emerald-50 border border-emerald-200 px-3 py-1 font-semibold text-emerald-700">
              Accuracy: {report.overall_accuracy_percent}%
            </span>
            <span className="rounded-full bg-violet-50 border border-violet-200 px-3 py-1 font-semibold text-violet-700">
              Total EIG: {(ig.total_eig_bits ?? 0).toFixed(4)} bits
            </span>
          </div>
        </div>
      )}

      {/* Summary metrics across the 4 intelligence pillars */}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-lg border border-blue-100 bg-blue-50/50 p-3.5 space-y-1">
          <div className="flex items-center gap-1.5 text-xs font-bold text-blue-700 uppercase">
            <Target className="h-3.5 w-3.5" />
            BKT Mastery
          </div>
          <p className="text-xl font-bold text-slate-900">
            {Math.round(report.average_mastery * 100)}%
          </p>
          <p className="text-[11px] text-slate-600">
            {report.weak_concepts.length} concept(s) below 60%
          </p>
        </div>

        <div className="rounded-lg border border-emerald-100 bg-emerald-50/50 p-3.5 space-y-1">
          <div className="flex items-center gap-1.5 text-xs font-bold text-emerald-700 uppercase">
            <TrendingUp className="h-3.5 w-3.5" />
            Response Prediction
          </div>
          <p className="text-xl font-bold text-slate-900">
            {pred.prediction_accuracy_percent ?? 0}%
          </p>
          <p className="text-[11px] text-slate-600">
            Avg P(corr): {Math.round((pred.avg_predicted_p_correct ?? 0) * 100)}% · Brier:{" "}
            {(pred.brier_score ?? 0).toFixed(4)}
          </p>
        </div>

        <div className="rounded-lg border border-violet-100 bg-violet-50/50 p-3.5 space-y-1">
          <div className="flex items-center gap-1.5 text-xs font-bold text-violet-700 uppercase">
            <Brain className="h-3.5 w-3.5" />
            Information Gain (EIG)
          </div>
          <p className="text-xl font-bold text-slate-900">
            {(ig.avg_eig_bits ?? 0).toFixed(4)} bits
          </p>
          <p className="text-[11px] text-slate-600">
            Total: {(ig.total_eig_bits ?? 0).toFixed(4)} · Max: {(ig.max_eig_bits ?? 0).toFixed(4)}
          </p>
        </div>

        <div className="rounded-lg border border-amber-100 bg-amber-50/50 p-3.5 space-y-1">
          <div className="flex items-center gap-1.5 text-xs font-bold text-amber-800 uppercase">
            <AlertTriangle className="h-3.5 w-3.5" />
            Misconception Check
          </div>
          <p className="text-xl font-bold text-slate-900">{misconceptions.length}</p>
          <p className="text-[11px] text-slate-600">
            {misconceptions.filter((m) => m.status === "repeated_pattern").length} repeated
            pattern(s)
          </p>
        </div>
      </div>

      {/* 1. BKT Concept Parameters & Current Mastery */}
      <div className="space-y-3">
        <h3 className="text-sm font-bold text-slate-900">
          1. Bayesian Knowledge Tracing (BKT) — Concept Mastery &amp; Parameters
        </h3>
        <div className="grid gap-4 lg:grid-cols-2">
          <div className="space-y-3">
            {report.mastery.map((m) => (
              <MasteryBar
                key={m.concept_id}
                name={m.concept_name}
                probability={m.mastery_probability}
                level={m.level}
                attempts={m.attempts_count}
                accuracyPercent={m.accuracy_percent}
              />
            ))}
          </div>

          <div className="overflow-x-auto rounded-lg border border-slate-200">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 text-slate-500 uppercase border-b border-slate-200">
                <tr>
                  <th className="py-2 px-3">Concept</th>
                  <th className="py-2 px-2">P(L0)</th>
                  <th className="py-2 px-2">P(T)</th>
                  <th className="py-2 px-2">P(G)</th>
                  <th className="py-2 px-2">P(S)</th>
                  <th className="py-2 px-3">Current P(L)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {bktParams.map((p) => (
                  <tr key={p.concept_id}>
                    <td className="py-2 px-3 font-medium text-slate-800">{p.concept_name}</td>
                    <td className="py-2 px-2 font-mono text-slate-600">{p.p_l0.toFixed(2)}</td>
                    <td className="py-2 px-2 font-mono text-slate-600">{p.p_t.toFixed(2)}</td>
                    <td className="py-2 px-2 font-mono text-slate-600">{p.p_g.toFixed(2)}</td>
                    <td className="py-2 px-2 font-mono text-slate-600">{p.p_s.toFixed(2)}</td>
                    <td className="py-2 px-3 font-mono font-bold text-blue-700">
                      {(p.current_mastery * 100).toFixed(1)}%
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* 2. Misconception Check */}
      <div className="space-y-3">
        <h3 className="text-sm font-bold text-slate-900">
          2. Misconception Check (Evidence-Calibrated Hypotheses)
        </h3>
        {misconceptions.length === 0 ? (
          <div className="rounded-lg border border-slate-200 bg-slate-50 px-4 py-3 text-xs text-slate-600">
            No misconception indicators detected from this student&apos;s responses.
          </div>
        ) : (
          <div className="grid gap-3 sm:grid-cols-2">
            {misconceptions.map((m) => (
              <div
                key={m.code}
                className="rounded-lg border border-violet-200 bg-violet-50/40 p-3.5 space-y-1.5"
              >
                <div className="flex items-start justify-between gap-2">
                  <p className="text-xs font-bold text-slate-900">{m.name}</p>
                  <span className="shrink-0 rounded border border-violet-200 bg-white px-2 py-0.5 text-[10px] font-semibold uppercase text-violet-700">
                    {m.status.replace("_", " ")}
                  </span>
                </div>
                <p className="text-[11px] text-slate-600">
                  {m.concept_name} · {m.occurrence_count}/{m.opportunity_count} errors (
                  {Math.round(m.error_rate * 100)}% rate) · Evidence score:{" "}
                  {m.evidence_score.toFixed(2)}
                </p>
                <p className="text-[11px] text-slate-700">{m.interpretation}</p>
                {m.remediation_hint && (
                  <p className="text-[11px] text-blue-700">
                    <strong>Remediation:</strong> {m.remediation_hint}
                  </p>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* 3. Full Step-by-Step Trace: BKT + Response Prediction + EIG + Misconception */}
      <div className="space-y-3">
        <h3 className="text-sm font-bold text-slate-900">
          3. Full Step-by-Step Trace (BKT · Response Prediction · Information Gain · Misconception)
        </h3>
        {trace.length === 0 ? (
          <div className="rounded-lg border border-slate-200 bg-slate-50 px-4 py-3 text-xs text-slate-600">
            This student has not answered any questions yet.
          </div>
        ) : (
          <div className="overflow-x-auto rounded-lg border border-slate-200">
            <table className="w-full text-left text-[11px]">
              <thead className="bg-slate-50 text-slate-500 uppercase border-b border-slate-200">
                <tr>
                  <th className="py-2 px-2">#</th>
                  <th className="py-2 px-2">Question / Concept</th>
                  <th className="py-2 px-2">Answer</th>
                  <th className="py-2 px-2">Pred P(corr)</th>
                  <th className="py-2 px-2">BKT: Prior → Post → Next</th>
                  <th className="py-2 px-2">Entropy H → Exp Post H</th>
                  <th className="py-2 px-2">EIG (bits)</th>
                  <th className="py-2 px-2">Misconception Check</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {trace.map((row) => (
                  <tr key={`${row.session_id}-${row.step}`} className="align-top">
                    <td className="py-2 px-2 font-semibold text-slate-700">
                      {row.step}
                      <span className="block text-[10px] font-normal text-slate-400">
                        S#{row.session_id}
                      </span>
                    </td>
                    <td className="py-2 px-2 max-w-[200px]">
                      <p className="font-medium text-slate-800">{row.question_prompt}</p>
                      <p className="text-[10px] text-slate-500">
                        {row.question_code} · {row.concept_name} · D{row.difficulty}
                      </p>
                    </td>
                    <td className="py-2 px-2 whitespace-nowrap">
                      <span
                        className={`inline-flex items-center gap-1 font-semibold ${
                          row.is_correct ? "text-emerald-700" : "text-red-600"
                        }`}
                      >
                        {row.is_correct ? (
                          <CheckCircle2 className="h-3.5 w-3.5" />
                        ) : (
                          <XCircle className="h-3.5 w-3.5" />
                        )}
                        {row.selected_option_label}: {row.selected_option_text}
                      </span>
                    </td>
                    <td className="py-2 px-2 whitespace-nowrap font-mono">
                      <span className="font-semibold text-blue-700">
                        {(row.predicted_p_correct * 100).toFixed(1)}%
                      </span>
                      <span
                        className={`block text-[10px] font-sans ${
                          row.prediction_hit ? "text-emerald-600" : "text-slate-400"
                        }`}
                      >
                        {row.prediction_hit ? "Hit" : "Miss"}
                      </span>
                    </td>
                    <td className="py-2 px-2 whitespace-nowrap font-mono text-slate-700">
                      {(row.bkt_prior * 100).toFixed(1)}% →{" "}
                      {(row.bkt_posterior * 100).toFixed(1)}% →{" "}
                      <strong className="text-blue-700">{(row.bkt_next * 100).toFixed(1)}%</strong>
                      <span className="block text-[10px] text-slate-400">
                        Δ {row.bkt_delta >= 0 ? "+" : ""}
                        {(row.bkt_delta * 100).toFixed(1)}%
                      </span>
                    </td>
                    <td className="py-2 px-2 whitespace-nowrap font-mono text-slate-600">
                      {row.current_entropy !== null ? row.current_entropy.toFixed(4) : "—"} →{" "}
                      {row.expected_posterior_entropy !== null
                        ? row.expected_posterior_entropy.toFixed(4)
                        : "—"}
                    </td>
                    <td className="py-2 px-2 whitespace-nowrap font-mono font-bold text-violet-700">
                      {row.eig !== null ? row.eig.toFixed(4) : "—"}
                      {row.candidate_count !== null && (
                        <span className="block text-[10px] font-sans font-normal text-slate-400">
                          of {row.candidate_count} items
                        </span>
                      )}
                    </td>
                    <td className="py-2 px-2 max-w-[160px]">
                      {row.misconception_name ? (
                        <span className="text-violet-800 font-medium">{row.misconception_name}</span>
                      ) : (
                        <span className="text-slate-400">None triggered</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </section>
  );
}
