import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  Download,
  Printer,
  Sparkles,
  XCircle,
} from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import ErrorAlert from "../components/ErrorAlert";
import MasteryBar from "../components/MasteryBar";
import Spinner from "../components/Spinner";
import StudentFullReportCard from "../components/StudentFullReportCard";
import { extractErrorMessage, teacherAPI } from "../services/api";

export default function StudentDetailPage() {
  const { studentId } = useParams();
  const [data, setData] = useState(null);
  const [selectedSubjectId, setSelectedSubjectId] = useState(null);
  const [showAllTrace, setShowAllTrace] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const res = await teacherAPI.studentDetail(studentId);
        if (active) {
          setData(res);
          const firstAttempted =
            res.subject_reports?.find((s) => s.attempted) || res.subject_reports?.[0];
          if (firstAttempted) setSelectedSubjectId(firstAttempted.subject_id);
        }
      } catch (err) {
        if (active) setError(extractErrorMessage(err, "Unable to load student report."));
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [studentId]);

  const handleExportJSON = () => {
    if (!data) return;
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `ps4_profile_${data.student_code}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  if (loading) return <Spinner label="Loading complete multi-subject student profile..." />;
  if (error) return <ErrorAlert message={error} />;
  if (!data) return null;

  const subjectReports = data.subject_reports || [];
  const activeSubject =
    subjectReports.find((s) => s.subject_id === selectedSubjectId) || subjectReports[0];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4 print:hidden">
        <div>
          <Link
            to="/teacher"
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-blue-600 hover:underline mb-1"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Teacher Portal
          </Link>
          <h1 className="text-2xl font-bold text-slate-900">{data.full_name}</h1>
          <p className="text-sm text-slate-500">
            {data.student_code} · {data.email ? `${data.email} · ` : ""}
            {data.grade_level} · {data.subjects_attempted_count} subject(s) attempted ·{" "}
            {data.completed_assessments} assessment(s) completed
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <button type="button" onClick={handleExportJSON} className="btn-secondary py-2">
            <Download className="h-4 w-4" />
            Export JSON
          </button>
          <button type="button" onClick={() => window.print()} className="btn-primary py-2">
            <Printer className="h-4 w-4" />
            Print / Save PDF
          </button>
        </div>
      </div>

      {/* Performance Charts: Correct vs Incorrect + Concept-wise Mastery */}
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="card p-6 space-y-4">
          <h2 className="text-base font-bold text-slate-900">
            Correct vs Incorrect Answers ({data.total_responses} total)
          </h2>
          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={[
                  { outcome: "Correct", count: data.correct_count || 0 },
                  { outcome: "Incorrect", count: data.incorrect_count || 0 },
                ]}
                margin={{ top: 10, right: 16, left: -10, bottom: 5 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="outcome" tick={{ fontSize: 12 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="count" name="Questions" radius={[6, 6, 0, 0]}>
                  <Cell fill="#10b981" />
                  <Cell fill="#ef4444" />
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card p-6 space-y-4">
          <h2 className="text-base font-bold text-slate-900">
            Topic-wise Performance Summary
          </h2>
          <div className="overflow-x-auto max-h-56 overflow-y-auto">
            <table className="w-full text-left text-xs">
              <thead className="sticky top-0 bg-slate-50 text-slate-500 uppercase border-b border-slate-200">
                <tr>
                  <th className="py-2 pr-3">Topic</th>
                  <th className="py-2 pr-3">Subject</th>
                  <th className="py-2 pr-3 text-right">Attempts</th>
                  <th className="py-2 pr-3 text-right">Acc</th>
                  <th className="py-2 text-right">Mastery</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {(data.topic_performance || []).map((t) => (
                  <tr key={t.topic_id}>
                    <td className="py-2 pr-3 font-medium text-slate-800">{t.topic_name}</td>
                    <td className="py-2 pr-3 text-slate-500">{t.subject_name}</td>
                    <td className="py-2 pr-3 text-right text-slate-600">{t.attempts_count}</td>
                    <td className="py-2 pr-3 text-right text-slate-600">{t.accuracy_percent}%</td>
                    <td className="py-2 text-right font-bold text-blue-700">
                      {Math.round(t.average_mastery * 100)}%
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* AI-Generated Questions Performance Section */}
      {data.ai_generated_summary && (
        <div className="card p-6 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
                <Sparkles className="h-4 w-4 text-violet-600" />
                AI-Generated Question Performance &amp; Improvement
              </h2>
              <p className="text-xs text-slate-500">
                Dynamic concept-targeted questions generated specifically for {data.full_name}
                &apos;s weak concepts.
              </p>
            </div>
            <span className="rounded-full border border-violet-200 bg-violet-50 px-3 py-1 text-xs font-semibold text-violet-700">
              {data.ai_generated_summary.total_generated} generated
            </span>
          </div>

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
              <p className="text-[11px] font-semibold uppercase text-slate-500">AI Generated</p>
              <p className="mt-1 text-xl font-bold text-violet-700">
                {data.ai_generated_summary.total_generated}
              </p>
              <p className="text-[10px] text-slate-500">
                {data.ai_generated_summary.attempted_count} attempted
              </p>
            </div>
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
              <p className="text-[11px] font-semibold uppercase text-slate-500">AI Accuracy</p>
              <p className="mt-1 text-xl font-bold text-emerald-700">
                {data.ai_generated_summary.accuracy_percent}%
              </p>
              <p className="text-[10px] text-slate-500">
                vs {data.ai_generated_summary.predefined_accuracy_percent}% predefined
              </p>
            </div>
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
              <p className="text-[11px] font-semibold uppercase text-slate-500">
                Avg Mastery Shift
              </p>
              <p className="mt-1 text-xl font-bold text-blue-700">
                {data.ai_generated_summary.avg_mastery_improvement >= 0 ? "+" : ""}
                {(data.ai_generated_summary.avg_mastery_improvement * 100).toFixed(1)}%
              </p>
              <p className="text-[10px] text-slate-500">Per attempted AI question</p>
            </div>
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
              <p className="text-[11px] font-semibold uppercase text-slate-500">
                Targeted Concepts
              </p>
              <p className="mt-1 text-xl font-bold text-slate-900">
                {(data.ai_generated_summary.targeted_concepts || []).length}
              </p>
              <p className="text-[10px] text-slate-500 truncate">
                {(data.ai_generated_summary.targeted_concepts || [])
                  .slice(0, 2)
                  .map((c) => c.concept_name)
                  .join(", ") || "None yet"}
              </p>
            </div>
          </div>

          {(data.ai_generated_questions || []).length > 0 && (
            <div className="overflow-x-auto rounded-lg border border-slate-200">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 text-slate-500 uppercase border-b border-slate-200">
                  <tr>
                    <th className="py-2 px-3">Question</th>
                    <th className="py-2 px-3">Subject / Concept</th>
                    <th className="py-2 px-3">Diff</th>
                    <th className="py-2 px-3">Outcome</th>
                    <th className="py-2 px-3">Mastery Change</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {data.ai_generated_questions.map((q) => (
                    <tr key={q.question_id}>
                      <td className="py-2 px-3 max-w-sm text-slate-800">{q.prompt}</td>
                      <td className="py-2 px-3 text-slate-600">
                        <span className="font-semibold text-slate-800">{q.subject_name}</span> ·{" "}
                        {q.concept_name}
                      </td>
                      <td className="py-2 px-3">D{q.difficulty}</td>
                      <td className="py-2 px-3">
                        {!q.attempted ? (
                          <span className="text-slate-400">In pool</span>
                        ) : q.is_correct ? (
                          <span className="font-semibold text-emerald-700">Correct</span>
                        ) : (
                          <span className="font-semibold text-red-600">Incorrect</span>
                        )}
                      </td>
                      <td className="py-2 px-3 font-mono text-slate-700">
                        {q.mastery_delta !== null
                          ? `${Math.round(q.mastery_before * 100)}% → ${Math.round(
                              q.mastery_after * 100
                            )}%`
                          : "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* Subject-wise Estimated Mastery Summary Table (computed live from PostgreSQL) */}
      <div className="card p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-base font-bold text-slate-900">
              Subject-wise Estimated Mastery Summary
            </h2>
            <p className="text-xs text-slate-500">
              Calculated directly from stored BKT mastery records in PostgreSQL. Click any row to
              inspect that subject below.
            </p>
          </div>
          <span className="rounded-full bg-blue-50 border border-blue-200 px-3 py-1 text-xs font-bold text-blue-700">
            Overall Avg: {Math.round(data.average_mastery * 100)}%
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-slate-200 text-xs uppercase text-slate-500">
                <th className="py-2.5 pr-4">Subject</th>
                <th className="py-2.5 pr-4 text-right">Estimated Mastery</th>
                <th className="py-2.5 pr-4 text-right">Questions</th>
                <th className="py-2.5 pr-4 text-right">Cycle Progress</th>
                <th className="py-2.5 pr-4 text-right">Correct / Wrong</th>
                <th className="py-2.5 pr-4 text-right">Accuracy</th>
                <th className="py-2.5 pr-4">Mastered / Weak Concepts</th>
                <th className="py-2.5">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {subjectReports.map((s) => {
                const isSelected = activeSubject?.subject_id === s.subject_id;
                return (
                  <tr
                    key={s.subject_id}
                    onClick={() => setSelectedSubjectId(s.subject_id)}
                    className={`cursor-pointer transition ${
                      isSelected ? "bg-blue-50/70" : "hover:bg-slate-50"
                    }`}
                  >
                    <td className="py-3 pr-4 font-semibold text-slate-900">{s.subject_name}</td>
                    <td className="py-3 pr-4 text-right font-bold text-blue-700">
                      {Math.round(s.estimated_mastery * 100)}%
                    </td>
                    <td className="py-3 pr-4 text-right text-slate-700">{s.questions_attempted}</td>
                    <td className="py-3 pr-4 text-right text-xs whitespace-nowrap">
                      <span className="font-semibold text-blue-700">
                        Cycle #{s.current_cycle || 1}
                      </span>
                      <span className="text-slate-500">
                        {" "}
                        · {s.attempted_in_cycle || 0}/{s.approved_pool_size || 0}
                      </span>
                    </td>
                    <td className="py-3 pr-4 text-right text-xs">
                      <span className="font-semibold text-emerald-700">{s.correct_count}</span>
                      {" / "}
                      <span className="font-semibold text-red-600">{s.incorrect_count}</span>
                    </td>
                    <td className="py-3 pr-4 text-right text-slate-700">{s.accuracy_percent}%</td>
                    <td className="py-3 pr-4 text-xs text-slate-600">
                      {s.concepts_mastered.length} mastered · {s.weak_concepts.length} weak
                    </td>
                    <td className="py-3">
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-[11px] font-medium ${
                          s.attempted
                            ? "bg-emerald-50 text-emerald-700"
                            : "bg-slate-100 text-slate-500"
                        }`}
                      >
                        {s.attempted ? "Attempted" : "Not started"}
                      </span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Interactive Subject Tabs */}
      {activeSubject && (
        <div className="space-y-5">
          <div className="flex flex-wrap gap-2 print:hidden">
            {subjectReports.map((s) => (
              <button
                key={s.subject_id}
                type="button"
                onClick={() => setSelectedSubjectId(s.subject_id)}
                className={`rounded-lg border px-4 py-2 text-sm font-semibold transition ${
                  activeSubject.subject_id === s.subject_id
                    ? "border-blue-600 bg-blue-600 text-white"
                    : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                }`}
              >
                {s.subject_name} ({Math.round(s.estimated_mastery * 100)}%)
              </button>
            ))}
          </div>

          <div className="card p-6 space-y-6">
            <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-200 pb-4">
              <div>
                <h2 className="text-xl font-bold text-slate-900">
                  {activeSubject.subject_name} — Deep Diagnostic View
                </h2>
                <p className="text-xs text-slate-500">
                  {activeSubject.completed_assessments} completed assessment(s) ·{" "}
                  Cycle #{activeSubject.current_cycle || 1} (
                  {activeSubject.attempted_in_cycle || 0}/{activeSubject.approved_pool_size || 0}{" "}
                  unique in cycle, {activeSubject.total_historical_attempts || 0} total historical)
                  · {activeSubject.questions_attempted} questions ({activeSubject.correct_count}{" "}
                  correct, {activeSubject.incorrect_count} incorrect)
                  {activeSubject.assessment_dates.length > 0 && (
                    <>
                      {" "}
                      · Latest:{" "}
                      {new Date(activeSubject.assessment_dates[0]).toLocaleDateString()}
                    </>
                  )}
                </p>
              </div>
              <span className="rounded-full bg-violet-50 border border-violet-200 px-3 py-1 text-xs font-bold text-violet-700">
                Estimated Mastery: {Math.round(activeSubject.estimated_mastery * 100)}%
              </span>
            </div>

            {/* Topics Attempted & Concepts Mastered / Weak */}
            <div className="grid gap-5 lg:grid-cols-2">
              <div className="space-y-3">
                <h3 className="text-sm font-bold text-slate-900">Topics Attempted</h3>
                <div className="space-y-2">
                  {activeSubject.topics_attempted.map((t) => (
                    <div
                      key={t.topic_id}
                      className="flex items-center justify-between rounded-lg border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-xs"
                    >
                      <div>
                        <span className="font-semibold text-slate-900">{t.topic_name}</span>
                        <span className="ml-2 text-slate-500">
                          {t.attempts_count} Q ({t.correct_count} correct)
                        </span>
                      </div>
                      <span className="font-bold text-blue-700">
                        {Math.round(t.average_mastery * 100)}%
                      </span>
                    </div>
                  ))}
                </div>

                <h3 className="text-sm font-bold text-slate-900 pt-2">All Concepts</h3>
                <div className="space-y-3">
                  {activeSubject.all_concepts.map((m) => (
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

              <div className="space-y-4">
                <h3 className="text-sm font-bold text-slate-900">
                  Mastery Progression Over Time
                </h3>
                {activeSubject.mastery_progression.length === 0 ? (
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-6 text-center text-xs text-slate-500">
                    No {activeSubject.subject_name} responses recorded yet.
                  </div>
                ) : (
                  <div className="h-64 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart
                        data={activeSubject.mastery_progression}
                        margin={{ top: 10, right: 16, left: -10, bottom: 5 }}
                      >
                        <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                        <XAxis dataKey="step" tick={{ fontSize: 11 }} />
                        <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                        <Tooltip />
                        <Line
                          type="monotone"
                          dataKey="mastery"
                          name="Mastery %"
                          stroke="#7c3aed"
                          strokeWidth={2.5}
                          dot={{ r: 3 }}
                        />
                        <Line
                          type="monotone"
                          dataKey="predicted"
                          name="Predicted P(correct) %"
                          stroke="#2563eb"
                          strokeWidth={2}
                          strokeDasharray="4 4"
                          dot={{ r: 2 }}
                        />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                )}

                {activeSubject.assessment_dates.length > 0 && (
                  <div className="space-y-1.5">
                    <h4 className="text-xs font-bold uppercase tracking-wide text-slate-500">
                      Assessment Dates
                    </h4>
                    <div className="flex flex-wrap gap-1.5">
                      {activeSubject.assessment_dates.map((iso, i) => (
                        <span
                          key={`${iso}-${i}`}
                          className="rounded border border-slate-200 bg-slate-50 px-2 py-0.5 text-[11px] text-slate-600"
                        >
                          {new Date(iso).toLocaleString()}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>

            {/* Possible Misconceptions in this Subject */}
            <div className="space-y-2.5">
              <h3 className="text-sm font-bold text-slate-900 flex items-center gap-1.5">
                <AlertTriangle className="h-4 w-4 text-violet-600" />
                Possible Misconceptions — {activeSubject.subject_name}
              </h3>
              {activeSubject.misconceptions.length === 0 ? (
                <p className="text-xs text-slate-500">
                  No misconception indicators flagged for {activeSubject.subject_name}.
                </p>
              ) : (
                <div className="grid gap-3 sm:grid-cols-2">
                  {activeSubject.misconceptions.map((m) => (
                    <div
                      key={m.code}
                      className="rounded-lg border border-violet-200 bg-violet-50/40 p-3.5 space-y-1"
                    >
                      <div className="flex items-start justify-between gap-2">
                        <p className="text-xs font-bold text-slate-900">{m.name}</p>
                        <span className="rounded border border-violet-200 bg-white px-1.5 py-0.5 text-[10px] font-semibold uppercase text-violet-700">
                          {m.status.replace("_", " ")}
                        </span>
                      </div>
                      <p className="text-[11px] text-slate-600">
                        {m.concept_name} · {m.occurrence_count}/{m.opportunity_count} errors
                      </p>
                      <p className="text-[11px] text-slate-700">{m.interpretation}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Adaptive Question History for this Subject */}
            <div className="space-y-2.5">
              <h3 className="text-sm font-bold text-slate-900">
                Adaptive Question History — {activeSubject.subject_name}
              </h3>
              {activeSubject.adaptive_question_history.length === 0 ? (
                <p className="text-xs text-slate-500">No questions answered in this subject yet.</p>
              ) : (
                <div className="overflow-x-auto rounded-lg border border-slate-200">
                  <table className="w-full text-left text-[11px]">
                    <thead className="bg-slate-50 text-slate-500 uppercase border-b border-slate-200">
                      <tr>
                        <th className="py-2 px-2">#</th>
                        <th className="py-2 px-2">Question / Topic</th>
                        <th className="py-2 px-2">Result</th>
                        <th className="py-2 px-2">Pred P(corr)</th>
                        <th className="py-2 px-2">BKT Prior → Post → Next</th>
                        <th className="py-2 px-2">EIG (bits)</th>
                        <th className="py-2 px-2">Misconception</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {activeSubject.adaptive_question_history.map((row) => (
                        <tr key={`${row.session_id}-${row.step}`} className="align-top">
                          <td className="py-2 px-2 font-semibold">{row.step}</td>
                          <td className="py-2 px-2 max-w-[230px]">
                            <p className="font-medium text-slate-800">{row.question_prompt}</p>
                            <p className="text-[10px] text-slate-500">
                              {row.topic_name} · {row.concept_name}
                            </p>
                          </td>
                          <td className="py-2 px-2 whitespace-nowrap">
                            {row.is_correct ? (
                              <span className="inline-flex items-center gap-1 font-semibold text-emerald-700">
                                <CheckCircle2 className="h-3.5 w-3.5" />
                                Correct
                              </span>
                            ) : (
                              <span className="inline-flex items-center gap-1 font-semibold text-red-600">
                                <XCircle className="h-3.5 w-3.5" />
                                Incorrect
                              </span>
                            )}
                          </td>
                          <td className="py-2 px-2 font-mono text-blue-700">
                            {(row.predicted_p_correct * 100).toFixed(1)}%
                          </td>
                          <td className="py-2 px-2 font-mono whitespace-nowrap">
                            {(row.bkt_prior * 100).toFixed(1)}% →{" "}
                            {(row.bkt_posterior * 100).toFixed(1)}% →{" "}
                            <strong>{(row.bkt_next * 100).toFixed(1)}%</strong>
                          </td>
                          <td className="py-2 px-2 font-mono font-bold text-violet-700">
                            {row.eig !== null ? row.eig.toFixed(4) : "—"}
                          </td>
                          <td className="py-2 px-2 max-w-[160px]">
                            {row.misconception_name || (
                              <span className="text-slate-400">None</span>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Toggleable Cross-Subject Full Technical Report (BKT params + full trace) */}
      <div className="print:hidden">
        <button
          type="button"
          onClick={() => setShowAllTrace((v) => !v)}
          className="btn-secondary"
        >
          {showAllTrace
            ? "Hide Cross-Subject Full Technical Trace"
            : "Show Cross-Subject Full Technical Trace (All BKT Parameters & EIG)"}
        </button>
      </div>
      {showAllTrace && <StudentFullReportCard report={data} showHeader={false} />}
    </div>
  );
}
