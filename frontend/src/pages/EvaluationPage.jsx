import { AlertCircle, ArrowLeft, Play } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import ErrorAlert from "../components/ErrorAlert";
import Spinner from "../components/Spinner";
import { extractErrorMessage, teacherAPI } from "../services/api";

export default function EvaluationPage() {
  const [params, setParams] = useState({
    num_students: 80,
    max_questions: 18,
    seed: 42,
    convergence_entropy_threshold: 0.55,
  });
  const [report, setReport] = useState(null);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState("");

  const handleRun = async (e) => {
    e.preventDefault();
    setRunning(true);
    setError("");
    try {
      const res = await teacherAPI.runSimulation({
        num_students: Number(params.num_students),
        max_questions: Number(params.max_questions),
        seed: Number(params.seed),
        convergence_entropy_threshold: Number(params.convergence_entropy_threshold),
        use_database_bank: true,
      });
      setReport(res);
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to run simulation."));
    } finally {
      setRunning(false);
    }
  };

  // Merge step-wise MAE curves across strategies
  const curveData = [];
  if (report?.results?.length) {
    const byStep = {};
    for (const strat of report.results) {
      for (const pt of strat.mae_curve) {
        if (!byStep[pt.step]) byStep[pt.step] = { step: pt.step };
        byStep[pt.step][strat.strategy] = Number(pt.mae.toFixed(4));
      }
    }
    curveData.push(...Object.values(byStep).sort((a, b) => a.step - b.step));
  }

  const barData = (report?.results || []).map((r) => ({
    strategy: r.strategy.charAt(0).toUpperCase() + r.strategy.slice(1),
    MAE: Number(r.mastery_mae.toFixed(4)),
    Accuracy: Number((r.prediction_accuracy * 100).toFixed(1)),
    Precision: Number((r.misconception_precision * 100).toFixed(1)),
    Recall: Number((r.misconception_recall * 100).toFixed(1)),
  }));

  return (
    <div className="space-y-6">
      <div>
        <Link
          to="/teacher"
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-blue-600 hover:underline mb-1"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Back to Teacher Dashboard
        </Link>
        <h1 className="text-2xl font-bold text-slate-900">
          Simulation &amp; Strategy Evaluation
        </h1>
        <p className="mt-1 text-sm text-slate-500">
          Compare Random, Fixed (easy-to-hard), and Adaptive (Expected Information Gain) selection.
        </p>
      </div>

      {/* Mandatory simulation label banner */}
      <div className="flex items-start gap-3 rounded-xl border border-amber-300 bg-amber-50 p-4 text-sm text-amber-900">
        <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-amber-600" />
        <div>
          <strong className="font-bold">Simulation Results Only:</strong> This module generates
          synthetic simulated students with predefined hidden mastery states. Results are strictly
          simulation benchmarks and must never be presented as empirical studies of real students.
        </div>
      </div>

      <form onSubmit={handleRun} className="card p-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-5 items-end">
        <div>
          <label className="mb-1 block text-xs font-semibold text-slate-700">
            Simulated students
          </label>
          <input
            type="number"
            min={10}
            max={300}
            value={params.num_students}
            onChange={(e) => setParams((p) => ({ ...p, num_students: e.target.value }))}
            className="input-field"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs font-semibold text-slate-700">
            Questions per student
          </label>
          <input
            type="number"
            min={6}
            max={36}
            value={params.max_questions}
            onChange={(e) => setParams((p) => ({ ...p, max_questions: e.target.value }))}
            className="input-field"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs font-semibold text-slate-700">Random seed</label>
          <input
            type="number"
            min={1}
            max={999999}
            value={params.seed}
            onChange={(e) => setParams((p) => ({ ...p, seed: e.target.value }))}
            className="input-field"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs font-semibold text-slate-700">
            Entropy threshold
          </label>
          <input
            type="number"
            step="0.05"
            min={0.1}
            max={0.95}
            value={params.convergence_entropy_threshold}
            onChange={(e) =>
              setParams((p) => ({ ...p, convergence_entropy_threshold: e.target.value }))
            }
            className="input-field"
          />
        </div>
        <button type="submit" disabled={running} className="btn-primary h-10">
          <Play className="h-4 w-4" />
          {running ? "Running..." : "Run Simulation"}
        </button>
      </form>

      <ErrorAlert message={error} onDismiss={() => setError("")} />
      {running && <Spinner label="Running Monte Carlo simulation across 3 strategies..." />}

      {report && !running && (
        <>
          <div className="card p-6 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-base font-bold text-slate-900">
                Comparison Table (Synthetic Simulation)
              </h2>
              <span className="rounded-full bg-amber-100 px-3 py-1 text-xs font-semibold text-amber-800">
                Simulated · {report.num_students} students · Seed {report.seed}
              </span>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b border-slate-200 text-xs uppercase text-slate-500">
                    <th className="py-2.5 pr-4">Strategy</th>
                    <th className="py-2.5 pr-4">Mastery MAE ↓</th>
                    <th className="py-2.5 pr-4">Mastery RMSE ↓</th>
                    <th className="py-2.5 pr-4">Avg Questions ↓</th>
                    <th className="py-2.5 pr-4">Pred. Accuracy ↑</th>
                    <th className="py-2.5 pr-4">Brier Score ↓</th>
                    <th className="py-2.5 pr-4">Misc. Precision ↑</th>
                    <th className="py-2.5">Misc. Recall ↑</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {report.results.map((r) => (
                    <tr
                      key={r.strategy}
                      className={r.strategy === "adaptive" ? "bg-blue-50/50 font-semibold" : ""}
                    >
                      <td className="py-3 pr-4 capitalize text-slate-900">{r.strategy}</td>
                      <td className="py-3 pr-4 font-mono">{r.mastery_mae.toFixed(4)}</td>
                      <td className="py-3 pr-4 font-mono">{r.mastery_rmse.toFixed(4)}</td>
                      <td className="py-3 pr-4">{r.avg_questions_needed.toFixed(2)}</td>
                      <td className="py-3 pr-4">{(r.prediction_accuracy * 100).toFixed(1)}%</td>
                      <td className="py-3 pr-4 font-mono">{r.brier_score.toFixed(4)}</td>
                      <td className="py-3 pr-4">{(r.misconception_precision * 100).toFixed(1)}%</td>
                      <td className="py-3">{(r.misconception_recall * 100).toFixed(1)}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <div className="card p-6 space-y-4">
              <h2 className="text-base font-bold text-slate-900">
                Mastery Estimation Error (MAE) by Question Step
              </h2>
              <div className="h-72 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={curveData} margin={{ top: 10, right: 16, left: -10, bottom: 5 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="step" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Legend />
                    <Line type="monotone" dataKey="random" stroke="#94a3b8" strokeWidth={2} dot={false} />
                    <Line type="monotone" dataKey="fixed" stroke="#7c3aed" strokeWidth={2} dot={false} />
                    <Line type="monotone" dataKey="adaptive" stroke="#2563eb" strokeWidth={2.5} dot={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="card p-6 space-y-4">
              <h2 className="text-base font-bold text-slate-900">
                Prediction Accuracy &amp; Misconception Detection (%)
              </h2>
              <div className="h-72 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={barData} margin={{ top: 10, right: 16, left: -10, bottom: 5 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="strategy" tick={{ fontSize: 12 }} />
                    <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="Accuracy" fill="#2563eb" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="Precision" fill="#7c3aed" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="Recall" fill="#10b981" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
