import { AlertTriangle, ArrowLeft, CheckCircle2, Target } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import ErrorAlert from "../components/ErrorAlert";
import MasteryBar from "../components/MasteryBar";
import Spinner from "../components/Spinner";
import StatCard from "../components/StatCard";
import { useAuth } from "../hooks/useAuth";
import { extractErrorMessage, studentAPI } from "../services/api";

export default function AssessmentSummaryPage() {
  const { sessionId } = useParams();
  const { user } = useAuth();
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const res = await studentAPI.getSummary(sessionId);
        if (active) setSummary(res);
      } catch (err) {
        if (active) setError(extractErrorMessage(err, "Failed to load assessment summary."));
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [sessionId]);

  if (loading) return <Spinner label="Generating diagnostic report..." />;
  if (error) return <ErrorAlert message={error} />;
  if (!summary) return null;

  const chartData = summary.mastery.map((m) => ({
    concept: m.concept_name.replace("Fractions of Quantities", "Frac of Qty"),
    mastery: Math.round(m.mastery_probability * 100),
  }));

  const backPath = user?.role === "teacher" ? "/teacher" : "/student";

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <Link
            to={backPath}
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-blue-600 hover:underline mb-1"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to dashboard
          </Link>
          <h1 className="text-2xl font-bold text-slate-900">
            {summary.subject_name} Summary · Session #{summary.id}
          </h1>
          <p className="text-sm text-slate-500 capitalize">
            Strategy: {summary.mode} · Status: {summary.status.replace("_", " ")}
          </p>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          label="Score"
          value={`${summary.score_percent}%`}
          subtitle={`${summary.correct_count} of ${summary.total_questions} correct`}
          accent="blue"
          icon={CheckCircle2}
        />
        <StatCard
          label="Weak Concepts"
          value={summary.weak_concepts.length}
          subtitle="Mastery below 60%"
          accent="purple"
          icon={AlertTriangle}
        />
        <StatCard
          label="Strong Concepts"
          value={summary.strong_concepts.length}
          subtitle="Mastery 75% or above"
          accent="emerald"
          icon={Target}
        />
        <StatCard
          label="Misconception Signals"
          value={summary.misconceptions.length}
          subtitle="Evidence-calibrated findings"
          accent="amber"
          icon={AlertTriangle}
        />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="card p-6 space-y-4">
          <h2 className="text-base font-bold text-slate-900">Final Concept Mastery (%)</h2>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData} margin={{ top: 10, right: 16, left: -10, bottom: 25 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis
                  dataKey="concept"
                  tick={{ fontSize: 11, fill: "#475569" }}
                  angle={-18}
                  textAnchor="end"
                  interval={0}
                />
                <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: "#475569" }} />
                <Tooltip />
                <Bar dataKey="mastery" fill="#2563eb" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card p-6 space-y-4">
          <h2 className="text-base font-bold text-slate-900">Detailed Mastery Breakdown</h2>
          <div className="space-y-3.5">
            {summary.mastery.map((m) => (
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
        </div>
      </div>

      <div className="card p-6 space-y-4">
        <h2 className="text-base font-bold text-slate-900">Detected Misconception Hypotheses</h2>
        {summary.misconceptions.length === 0 ? (
          <p className="text-sm text-slate-500">
            No recurring misconception patterns were triggered in this session.
          </p>
        ) : (
          <div className="grid gap-3 sm:grid-cols-2">
            {summary.misconceptions.map((m) => (
              <div
                key={m.code}
                className="rounded-lg border border-violet-200 bg-violet-50/50 p-4 space-y-1.5"
              >
                <div className="flex items-start justify-between gap-2">
                  <p className="text-sm font-bold text-slate-900">{m.name}</p>
                  <span className="rounded bg-white px-2 py-0.5 text-[10px] font-semibold uppercase text-violet-700 border border-violet-200">
                    {m.status.replace("_", " ")}
                  </span>
                </div>
                <p className="text-xs text-slate-600">
                  {m.concept_name} · {m.occurrence_count}/{m.opportunity_count} occurrences
                </p>
                <p className="text-xs text-slate-700">{m.interpretation}</p>
                <p className="text-xs text-blue-700">
                  <strong>Next step:</strong> {m.remediation_hint}
                </p>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="card p-6 space-y-4">
        <h2 className="text-base font-bold text-slate-900">Adaptive Question Selection Trace</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500 uppercase">
                <th className="py-2 pr-3">#</th>
                <th className="py-2 pr-3">Question</th>
                <th className="py-2 pr-3">Concept</th>
                <th className="py-2 pr-3">EIG (bits)</th>
                <th className="py-2 pr-3">Pred. P(corr)</th>
                <th className="py-2 pr-3">Result</th>
                <th className="py-2">Mastery Shift</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {summary.selection_history.map((row) => (
                <tr key={row.step_number}>
                  <td className="py-2.5 pr-3 font-semibold">{row.step_number}</td>
                  <td className="py-2.5 pr-3 text-slate-800">{row.question_prompt}</td>
                  <td className="py-2.5 pr-3 text-slate-600">{row.concept_name}</td>
                  <td className="py-2.5 pr-3 font-mono text-violet-700">{row.eig.toFixed(4)}</td>
                  <td className="py-2.5 pr-3">{Math.round(row.predicted_p_correct * 100)}%</td>
                  <td className="py-2.5 pr-3">
                    {row.is_correct === true ? (
                      <span className="font-semibold text-emerald-700">Correct</span>
                    ) : row.is_correct === false ? (
                      <span className="font-semibold text-red-600">Incorrect</span>
                    ) : (
                      <span className="text-slate-400">Pending</span>
                    )}
                  </td>
                  <td className="py-2.5 text-slate-700">
                    {Math.round(row.mastery_at_selection * 100)}%
                    {row.mastery_after !== null ? ` → ${Math.round(row.mastery_after * 100)}%` : ""}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
