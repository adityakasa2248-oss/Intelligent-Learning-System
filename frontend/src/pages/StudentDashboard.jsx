import {
  AlertTriangle,
  ArrowRight,
  BookOpen,
  Calculator,
  CheckCircle2,
  Code2,
  FlaskConical,
  Globe2,
  Play,
  Target,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import ErrorAlert from "../components/ErrorAlert";
import Spinner from "../components/Spinner";
import StatCard from "../components/StatCard";
import { extractErrorMessage, studentAPI } from "../services/api";

const SUBJECT_ICONS = {
  MATH: Calculator,
  SCI: FlaskConical,
  ENG: BookOpen,
  SOC: Globe2,
  CS: Code2,
};

const ACCENT_CLASSES = {
  blue: {
    border: "hover:border-blue-400",
    icon: "bg-blue-50 text-blue-600 border-blue-100",
    bar: "bg-blue-600",
    badge: "bg-blue-50 text-blue-700",
  },
  emerald: {
    border: "hover:border-emerald-400",
    icon: "bg-emerald-50 text-emerald-600 border-emerald-100",
    bar: "bg-emerald-600",
    badge: "bg-emerald-50 text-emerald-700",
  },
  violet: {
    border: "hover:border-violet-400",
    icon: "bg-violet-50 text-violet-600 border-violet-100",
    bar: "bg-violet-600",
    badge: "bg-violet-50 text-violet-700",
  },
  amber: {
    border: "hover:border-amber-400",
    icon: "bg-amber-50 text-amber-600 border-amber-100",
    bar: "bg-amber-500",
    badge: "bg-amber-50 text-amber-800",
  },
  indigo: {
    border: "hover:border-indigo-400",
    icon: "bg-indigo-50 text-indigo-600 border-indigo-100",
    bar: "bg-indigo-600",
    badge: "bg-indigo-50 text-indigo-700",
  },
};

export default function StudentDashboard() {
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [startingSubjectId, setStartingSubjectId] = useState(null);
  const [error, setError] = useState("");

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const res = await studentAPI.dashboard();
      setData(res);
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to load student dashboard."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  const handleStartSubject = async (subject) => {
    setStartingSubjectId(subject.subject_id);
    setError("");
    try {
      const maxQ = Math.min(12, Math.max(6, subject.questions_count));
      const session = await studentAPI.startAssessment({
        subject_id: subject.subject_id,
        mode: "adaptive",
        max_questions: maxQ,
      });
      navigate(`/student/assessment/${session.id}`);
    } catch (err) {
      setError(extractErrorMessage(err, `Could not start ${subject.subject_name} assessment.`));
    } finally {
      setStartingSubjectId(null);
    }
  };

  if (loading) return <Spinner label="Loading your subjects and mastery profile..." />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">
          Welcome back, {data?.full_name || "Student"}
        </h1>
        <p className="mt-1 text-sm text-slate-500">
          Student ID: {data?.student_code} · {data?.grade_level}
          {data?.learning_goal ? ` · Goal: ${data.learning_goal}` : ""}
        </p>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError("")} />

      {data && (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard
              label="Overall Avg Mastery"
              value={`${Math.round(data.average_mastery * 100)}%`}
              subtitle={`Across ${data.subjects.length} subjects`}
              accent="blue"
              icon={Target}
            />
            <StatCard
              label="Subjects Attempted"
              value={`${data.subjects_attempted} / ${data.subjects.length}`}
              subtitle="Independent BKT per subject"
              accent="purple"
              icon={BookOpen}
            />
            <StatCard
              label="Completed Assessments"
              value={data.completed_assessments}
              subtitle={`${data.total_responses} total questions answered`}
              accent="emerald"
              icon={CheckCircle2}
            />
            <StatCard
              label="Weak Concepts"
              value={data.weak_concepts.length}
              subtitle="Concepts below 60% mastery"
              accent="amber"
              icon={AlertTriangle}
            />
          </div>

          {/* Multi-Subject Selection Grid */}
          <div className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h2 className="text-lg font-bold text-slate-900">Choose a Subject</h2>
                <p className="text-xs text-slate-500">
                  Every subject maintains its own independent BKT mastery estimates, EIG selection
                  pool, and assessment history.
                </p>
              </div>
            </div>

            <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
              {data.subjects.map((subj) => {
                const Icon = SUBJECT_ICONS[subj.subject_code] || BookOpen;
                const theme = ACCENT_CLASSES[subj.accent_color] || ACCENT_CLASSES.blue;
                const masteryPct = Math.round(subj.average_mastery * 100);
                const isStarting = startingSubjectId === subj.subject_id;

                return (
                  <div
                    key={subj.subject_id}
                    className={`card p-5 flex flex-col justify-between gap-4 transition ${theme.border}`}
                  >
                    <div className="space-y-3">
                      <div className="flex items-start justify-between gap-3">
                        <div className={`rounded-xl border p-2.5 ${theme.icon}`}>
                          <Icon className="h-6 w-6" />
                        </div>
                        <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${theme.badge}`}>
                          {subj.topics_count} topics · {subj.questions_count} Qs
                        </span>
                      </div>

                      <div>
                        <h3 className="text-base font-bold text-slate-900">{subj.subject_name}</h3>
                        <p className="mt-1 text-xs leading-relaxed text-slate-500">
                          {subj.description}
                        </p>
                      </div>

                      <div className="space-y-1.5">
                        <div className="flex justify-between text-xs font-medium text-slate-600">
                          <span>Estimated Mastery</span>
                          <span className="font-bold text-slate-900">{masteryPct}%</span>
                        </div>
                        <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100">
                          <div
                            className={`h-full rounded-full transition-all duration-300 ${theme.bar}`}
                            style={{ width: `${masteryPct}%` }}
                          />
                        </div>
                        <div className="flex justify-between text-[11px] text-slate-500">
                          <span>{subj.completed_assessments} completed</span>
                          <span>
                            {subj.attempts_count > 0
                              ? `${subj.accuracy_percent}% acc (${subj.attempts_count} Q)`
                              : "Not attempted yet"}
                          </span>
                        </div>
                        <div className="flex items-center justify-between rounded-md bg-slate-50 border border-slate-200 px-2.5 py-1 text-[11px] text-slate-600">
                          <span className="font-semibold text-blue-700">
                            Cycle #{subj.current_cycle || 1}
                          </span>
                          <span>
                            {subj.attempted_in_cycle || 0}/{subj.approved_pool_size ?? subj.questions_count}{" "}
                            unique attempted
                          </span>
                        </div>
                      </div>
                    </div>

                    <div className="space-y-2 pt-1">
                      <div className="flex gap-2">
                        {subj.active_session_id && (
                          <Link
                            to={`/student/assessment/${subj.active_session_id}`}
                            className="btn-secondary flex-1 py-2 text-xs"
                          >
                            Continue ({subj.active_session_progress})
                          </Link>
                        )}
                        <button
                          type="button"
                          onClick={() => handleStartSubject(subj)}
                          disabled={isStarting}
                          className="btn-primary flex-1 py-2 text-xs"
                        >
                          <Play className="h-3.5 w-3.5" />
                          {isStarting ? "Starting..." : "Start New"}
                        </button>
                      </div>
                      <Link
                        to={`/student/subjects/${subj.subject_id}`}
                        className="flex items-center justify-center gap-1 rounded-lg py-1.5 text-xs font-semibold text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                      >
                        View mastery &amp; history
                        <ArrowRight className="h-3.5 w-3.5" />
                      </Link>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Recent Assessment History across all subjects */}
          <div className="card p-6 space-y-4">
            <h2 className="text-base font-bold text-slate-900">
              Recent Assessments Across All Subjects
            </h2>
            {data.recent_sessions.length === 0 ? (
              <p className="text-sm text-slate-500">
                No assessments yet. Select any subject card above and click &ldquo;Start New&rdquo;
                to begin!
              </p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead>
                    <tr className="border-b border-slate-200 text-xs uppercase text-slate-500">
                      <th className="py-2.5 pr-4">Session</th>
                      <th className="py-2.5 pr-4">Subject</th>
                      <th className="py-2.5 pr-4">Mode</th>
                      <th className="py-2.5 pr-4">Status</th>
                      <th className="py-2.5 pr-4">Progress</th>
                      <th className="py-2.5 pr-4">Score</th>
                      <th className="py-2.5">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {data.recent_sessions.map((s) => (
                      <tr key={s.id}>
                        <td className="py-3 pr-4 font-semibold text-slate-900">#{s.id}</td>
                        <td className="py-3 pr-4">
                          <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-semibold text-slate-700">
                            {s.subject_name}
                          </span>
                        </td>
                        <td className="py-3 pr-4 capitalize text-slate-600">{s.mode}</td>
                        <td className="py-3 pr-4">
                          <span
                            className={`rounded-full px-2.5 py-0.5 text-xs font-medium capitalize ${
                              s.status === "completed"
                                ? "bg-emerald-50 text-emerald-700"
                                : s.status === "in_progress"
                                ? "bg-blue-50 text-blue-700"
                                : "bg-slate-100 text-slate-600"
                            }`}
                          >
                            {s.status.replace("_", " ")}
                          </span>
                        </td>
                        <td className="py-3 pr-4 text-slate-600">
                          {s.total_questions} / {s.max_questions}
                        </td>
                        <td className="py-3 pr-4 font-medium text-slate-800">{s.score_percent}%</td>
                        <td className="py-3">
                          {s.status === "in_progress" ? (
                            <Link
                              to={`/student/assessment/${s.id}`}
                              className="font-semibold text-blue-600 hover:underline"
                            >
                              Continue
                            </Link>
                          ) : (
                            <Link
                              to={`/student/assessments/${s.id}/summary`}
                              className="font-semibold text-violet-600 hover:underline"
                            >
                              View summary
                            </Link>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
}
