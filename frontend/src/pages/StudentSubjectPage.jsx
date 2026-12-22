import { AlertTriangle, ArrowLeft, CheckCircle2, Play, Target } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import ErrorAlert from "../components/ErrorAlert";
import MasteryBar from "../components/MasteryBar";
import Spinner from "../components/Spinner";
import StatCard from "../components/StatCard";
import { extractErrorMessage, studentAPI } from "../services/api";

export default function StudentSubjectPage() {
  const { subjectId } = useParams();
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [starting, setStarting] = useState(false);
  const [maxQuestions, setMaxQuestions] = useState(12);
  const [error, setError] = useState("");

  const loadSubject = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const res = await studentAPI.subjectDetail(subjectId);
      setData(res);
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to load subject details."));
    } finally {
      setLoading(false);
    }
  }, [subjectId]);

  useEffect(() => {
    loadSubject();
  }, [loadSubject]);

  const handleStart = async () => {
    setStarting(true);
    setError("");
    try {
      const session = await studentAPI.startAssessment({
        subject_id: Number(subjectId),
        mode: "adaptive",
        max_questions: Number(maxQuestions),
      });
      navigate(`/student/assessment/${session.id}`);
    } catch (err) {
      setError(extractErrorMessage(err, "Could not start subject assessment."));
    } finally {
      setStarting(false);
    }
  };

  if (loading) return <Spinner label="Loading subject mastery & history..." />;
  if (error && !data) return <ErrorAlert message={error} />;
  if (!data) return null;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <Link
            to="/student"
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-blue-600 hover:underline mb-1"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to all subjects
          </Link>
          <h1 className="text-2xl font-bold text-slate-900">{data.subject_name}</h1>
          <p className="text-sm text-slate-500">{data.description}</p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Link to="/syllabus" className="btn-secondary py-2 text-xs">
            View Syllabus
          </Link>
          <select
            value={maxQuestions}
            onChange={(e) => setMaxQuestions(e.target.value)}
            className="input-field w-auto py-2"
            aria-label="Number of questions"
          >
            <option value={6}>6 questions</option>
            <option value={12}>12 questions</option>
            <option value={18}>18 questions</option>
          </select>
          {data.active_session_id && (
            <Link to={`/student/assessment/${data.active_session_id}`} className="btn-secondary">
              Continue Unfinished
            </Link>
          )}
          <button type="button" onClick={handleStart} disabled={starting} className="btn-primary">
            <Play className="h-4 w-4" />
            {starting ? "Starting..." : "Start Adaptive Assessment"}
          </button>
        </div>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError("")} />

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          label="Subject Mastery"
          value={`${Math.round(data.average_mastery * 100)}%`}
          accent="blue"
          icon={Target}
        />
        <StatCard
          label="Completed Assessments"
          value={data.completed_assessments}
          subtitle={`${data.total_responses} responses (${data.overall_accuracy_percent}% acc)`}
          accent="emerald"
          icon={CheckCircle2}
        />
        <StatCard
          label="Strengths"
          value={data.strengths.length}
          subtitle="Concepts ≥ 70% mastery"
          accent="purple"
          icon={CheckCircle2}
        />
        <StatCard
          label="Weak Concepts"
          value={data.weak_concepts.length}
          subtitle="Concepts < 60% mastery"
          accent="amber"
          icon={AlertTriangle}
        />
      </div>

      {/* Topic-by-Topic Breakdown */}
      <div className="grid gap-5 lg:grid-cols-2">
        {data.topics.map((topic) => (
          <div key={topic.topic_id} className="card p-5 space-y-4">
            <div className="flex items-start justify-between gap-2">
              <div>
                <h2 className="text-base font-bold text-slate-900">{topic.topic_name}</h2>
                <p className="text-xs text-slate-500">{topic.description}</p>
              </div>
              <span className="rounded-full bg-blue-50 px-2.5 py-0.5 text-xs font-bold text-blue-700">
                {Math.round(topic.average_mastery * 100)}%
              </span>
            </div>
            <div className="space-y-3">
              {topic.concepts.map((m) => (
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
        ))}
      </div>

      {/* Misconceptions in this subject */}
      <div className="card p-6 space-y-4">
        <h2 className="text-base font-bold text-slate-900">
          Possible Misconceptions in {data.subject_name}
        </h2>
        {data.misconceptions.length === 0 ? (
          <p className="text-sm text-slate-500">
            No misconception indicators recorded yet for {data.subject_name}.
          </p>
        ) : (
          <div className="grid gap-3 sm:grid-cols-2">
            {data.misconceptions.map((m) => (
              <div
                key={m.code}
                className="rounded-lg border border-violet-200 bg-violet-50/50 p-4 space-y-1"
              >
                <div className="flex items-start justify-between gap-2">
                  <p className="text-sm font-bold text-slate-900">{m.name}</p>
                  <span className="rounded bg-white px-2 py-0.5 text-[10px] font-semibold uppercase text-violet-700 border border-violet-200">
                    {m.status.replace("_", " ")}
                  </span>
                </div>
                <p className="text-xs text-slate-600">
                  {m.concept_name} · {m.occurrence_count}/{m.opportunity_count} errors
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

      {/* Subject-specific Assessment History */}
      <div className="card p-6 space-y-4">
        <h2 className="text-base font-bold text-slate-900">
          {data.subject_name} Assessment History
        </h2>
        {data.sessions.length === 0 ? (
          <p className="text-sm text-slate-500">
            You haven&apos;t taken a {data.subject_name} assessment yet.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-slate-200 text-xs uppercase text-slate-500">
                  <th className="py-2.5 pr-4">Session</th>
                  <th className="py-2.5 pr-4">Date</th>
                  <th className="py-2.5 pr-4">Status</th>
                  <th className="py-2.5 pr-4">Progress</th>
                  <th className="py-2.5 pr-4">Score</th>
                  <th className="py-2.5">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.sessions.map((s) => (
                  <tr key={s.id}>
                    <td className="py-3 pr-4 font-semibold text-slate-900">#{s.id}</td>
                    <td className="py-3 pr-4 text-xs text-slate-500">
                      {new Date(s.started_at).toLocaleString()}
                    </td>
                    <td className="py-3 pr-4 capitalize text-slate-700">
                      {s.status.replace("_", " ")}
                    </td>
                    <td className="py-3 pr-4 text-slate-600">
                      {s.total_questions} / {s.max_questions}
                    </td>
                    <td className="py-3 pr-4 font-medium">{s.score_percent}%</td>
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
    </div>
  );
}
