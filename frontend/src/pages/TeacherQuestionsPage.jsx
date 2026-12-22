import {
  CheckCircle2,
  Clock,
  RefreshCw,
  Search,
  Sparkles,
  XCircle,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import ErrorAlert from "../components/ErrorAlert";
import Spinner from "../components/Spinner";
import StatCard from "../components/StatCard";
import { extractErrorMessage, subjectsAPI, teacherAPI } from "../services/api";

const STATUS_BADGE = {
  approved: "bg-emerald-50 text-emerald-700 border-emerald-200",
  pending: "bg-amber-50 text-amber-800 border-amber-200",
  rejected: "bg-red-50 text-red-700 border-red-200",
};

export default function TeacherQuestionsPage() {
  const [subjects, setSubjects] = useState([]);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const [subjectFilter, setSubjectFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [sourceFilter, setSourceFilter] = useState("");
  const [searchQuery, setSearchQuery] = useState("");
  const [busyId, setBusyId] = useState(null);

  const [genSubjectId, setGenSubjectId] = useState("");
  const [genCount, setGenCount] = useState(1);
  const [generating, setGenerating] = useState(false);

  const loadQuestions = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const params = { limit: 250 };
      if (subjectFilter) params.subject_id = Number(subjectFilter);
      if (statusFilter) params.approval_status = statusFilter;
      if (sourceFilter) params.source = sourceFilter;
      if (searchQuery.trim()) params.search = searchQuery.trim();
      const res = await teacherAPI.questions(params);
      setData(res);
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to load question bank."));
    } finally {
      setLoading(false);
    }
  }, [subjectFilter, statusFilter, sourceFilter, searchQuery]);

  useEffect(() => {
    subjectsAPI
      .list()
      .then((list) => {
        setSubjects(list);
        if (list.length > 0) setGenSubjectId(String(list[0].id));
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    loadQuestions();
  }, [loadQuestions]);

  const handleReview = async (questionId, approvalStatus) => {
    setBusyId(questionId);
    setError("");
    setNotice("");
    try {
      await teacherAPI.reviewQuestion(questionId, {
        approval_status: approvalStatus,
        review_note: `Marked ${approvalStatus} via Teacher Question Bank`,
      });
      setNotice(`Question #${questionId} marked as ${approvalStatus}.`);
      await loadQuestions();
    } catch (err) {
      setError(extractErrorMessage(err, "Could not update question approval status."));
    } finally {
      setBusyId(null);
    }
  };

  const handleGenerate = async (e) => {
    e.preventDefault();
    if (!genSubjectId) return;
    setGenerating(true);
    setError("");
    setNotice("");
    try {
      const res = await teacherAPI.generateQuestions({
        subject_id: Number(genSubjectId),
        count: Number(genCount),
      });
      setNotice(
        `Generated ${res.generated_count} of ${res.requested_count} new AI draft question(s) in Pending status. Review and approve before students see them.`
      );
      setStatusFilter("pending");
      await loadQuestions();
    } catch (err) {
      setError(extractErrorMessage(err, "AI draft generation failed."));
    } finally {
      setGenerating(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Question Bank &amp; Approval Queue</h1>
          <p className="mt-1 text-sm text-slate-500">
            Review reference-imported and AI-generated questions across all 5 subjects. Only{" "}
            <strong>approved</strong> questions are served to students in their adaptive cycle.
          </p>
        </div>
        <button type="button" onClick={loadQuestions} className="btn-secondary py-2">
          <RefreshCw className="h-4 w-4" />
          Refresh
        </button>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError("")} />
      {notice && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800 flex items-center justify-between gap-2">
          <span>{notice}</span>
          <button
            type="button"
            onClick={() => setNotice("")}
            className="text-xs font-semibold hover:underline"
          >
            Dismiss
          </button>
        </div>
      )}

      {data && (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard
              label="Approved (Student-Live)"
              value={data.counts.approved}
              accent="emerald"
              icon={CheckCircle2}
            />
            <StatCard
              label="Pending Review"
              value={data.counts.pending}
              subtitle="Hidden until approved"
              accent="amber"
              icon={Clock}
            />
            <StatCard
              label="Rejected"
              value={data.counts.rejected}
              subtitle="Excluded from assessments"
              accent="purple"
              icon={XCircle}
            />
            <StatCard
              label="Total Active Questions"
              value={data.counts.total}
              subtitle="Across all 5 subjects"
              accent="blue"
              icon={Sparkles}
            />
          </div>

          {/* Per-subject summary chips */}
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
            {data.by_subject.map((s) => (
              <button
                key={s.subject_id}
                type="button"
                onClick={() =>
                  setSubjectFilter((prev) =>
                    prev === String(s.subject_id) ? "" : String(s.subject_id)
                  )
                }
                className={`card p-3.5 text-left transition ${
                  subjectFilter === String(s.subject_id)
                    ? "border-blue-500 ring-2 ring-blue-500/20"
                    : "hover:border-slate-300"
                }`}
              >
                <p className="text-sm font-bold text-slate-900">{s.subject_name}</p>
                <p className="mt-1 text-xs text-slate-600">
                  <span className="font-semibold text-emerald-700">{s.approved}</span> approved ·{" "}
                  <span className="font-semibold text-amber-700">{s.pending}</span> pending ·{" "}
                  <span className="font-semibold text-red-600">{s.rejected}</span> rejected
                </p>
              </button>
            ))}
          </div>
        </>
      )}

      {/* Generate Pending AI Draft Questions Bar */}
      <form
        onSubmit={handleGenerate}
        className="card border-violet-200 bg-violet-50/40 p-4 flex flex-wrap items-end gap-3"
      >
        <div className="flex-1 min-w-[200px]">
          <p className="text-xs font-bold uppercase tracking-wide text-violet-700 flex items-center gap-1.5">
            <Sparkles className="h-3.5 w-3.5" />
            Generate New AI Questions (Pending Review)
          </p>
          <p className="text-[11px] text-slate-600 mt-0.5">
            Uses Gemini to draft unique questions aligned with the selected subject&apos;s concepts.
            Drafts enter as <strong>Pending</strong> so you approve them before students see them.
          </p>
        </div>
        <div>
          <label className="block text-[11px] font-semibold text-slate-600 mb-1">Subject</label>
          <select
            value={genSubjectId}
            onChange={(e) => setGenSubjectId(e.target.value)}
            className="input-field py-1.5 text-xs"
          >
            {subjects.map((s) => (
              <option key={s.id} value={s.id}>
                {s.name}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-[11px] font-semibold text-slate-600 mb-1">Count</label>
          <select
            value={genCount}
            onChange={(e) => setGenCount(Number(e.target.value))}
            className="input-field py-1.5 text-xs"
          >
            <option value={1}>1 question</option>
            <option value={2}>2 questions</option>
            <option value={3}>3 questions</option>
          </select>
        </div>
        <button type="submit" disabled={generating || !genSubjectId} className="btn-purple py-2 text-xs">
          {generating ? "Generating drafts..." : "Generate Pending Drafts"}
        </button>
      </form>

      {/* Filters */}
      <div className="card p-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div className="relative">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="search"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search question text or code..."
            className="input-field pl-9 py-2 text-xs"
          />
        </div>
        <select
          value={subjectFilter}
          onChange={(e) => setSubjectFilter(e.target.value)}
          className="input-field py-2 text-xs"
          aria-label="Filter by subject"
        >
          <option value="">All subjects</option>
          {subjects.map((s) => (
            <option key={s.id} value={s.id}>
              {s.name}
            </option>
          ))}
        </select>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="input-field py-2 text-xs"
          aria-label="Filter by approval status"
        >
          <option value="">All statuses</option>
          <option value="pending">Pending review</option>
          <option value="approved">Approved</option>
          <option value="rejected">Rejected</option>
        </select>
        <select
          value={sourceFilter}
          onChange={(e) => setSourceFilter(e.target.value)}
          className="input-field py-2 text-xs"
          aria-label="Filter by source"
        >
          <option value="">All sources</option>
          <option value="pdf_reference">PDF Reference Banks</option>
          <option value="ai">AI-Generated</option>
          <option value="seed">Core Seed</option>
        </select>
      </div>

      {/* Question List */}
      {loading ? (
        <Spinner label="Loading question bank..." />
      ) : data && data.questions.length === 0 ? (
        <div className="card p-8 text-center text-sm text-slate-500">
          No questions match the selected filters.
        </div>
      ) : (
        <div className="space-y-3">
          {data && (
            <p className="text-xs text-slate-500">
              Showing {data.returned_count} of {data.total_matching} matching question(s).
            </p>
          )}
          {data?.questions.map((q) => (
            <div key={q.id} className="card p-4 space-y-3">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="space-y-1 flex-1 min-w-[260px]">
                  <div className="flex flex-wrap items-center gap-2 text-[11px]">
                    <span className="font-mono font-semibold text-slate-600">{q.code}</span>
                    <span className="rounded-full bg-slate-100 px-2 py-0.5 font-semibold text-slate-700">
                      {q.subject_name}
                    </span>
                    <span className="rounded-full bg-blue-50 px-2 py-0.5 text-blue-700">
                      {q.topic_name} · {q.concept_name}
                    </span>
                    <span className="rounded-full bg-slate-100 px-2 py-0.5 text-slate-600">
                      D{q.difficulty}/3
                    </span>
                    <span
                      className={`rounded-full border px-2 py-0.5 font-semibold capitalize ${
                        STATUS_BADGE[q.approval_status] || STATUS_BADGE.approved
                      }`}
                    >
                      {q.approval_status}
                    </span>
                    {q.is_ai_generated && (
                      <span className="rounded-full bg-violet-50 border border-violet-200 px-2 py-0.5 text-violet-700 font-semibold">
                        AI ({q.generation_source})
                      </span>
                    )}
                  </div>
                  <p className="text-sm font-semibold text-slate-900">{q.prompt}</p>
                  <p className="text-[11px] text-slate-500">
                    Source: {q.source_reference || q.generation_source}
                  </p>
                </div>

                <div className="flex items-center gap-1.5 shrink-0">
                  <button
                    type="button"
                    disabled={busyId === q.id || q.approval_status === "approved"}
                    onClick={() => handleReview(q.id, "approved")}
                    className="rounded-lg border border-emerald-200 bg-emerald-50 px-2.5 py-1.5 text-xs font-semibold text-emerald-700 hover:bg-emerald-100 disabled:opacity-40"
                  >
                    Approve
                  </button>
                  <button
                    type="button"
                    disabled={busyId === q.id || q.approval_status === "pending"}
                    onClick={() => handleReview(q.id, "pending")}
                    className="rounded-lg border border-amber-200 bg-amber-50 px-2.5 py-1.5 text-xs font-semibold text-amber-800 hover:bg-amber-100 disabled:opacity-40"
                  >
                    Pending
                  </button>
                  <button
                    type="button"
                    disabled={busyId === q.id || q.approval_status === "rejected"}
                    onClick={() => handleReview(q.id, "rejected")}
                    className="rounded-lg border border-red-200 bg-red-50 px-2.5 py-1.5 text-xs font-semibold text-red-700 hover:bg-red-100 disabled:opacity-40"
                  >
                    Reject
                  </button>
                </div>
              </div>

              <div className="grid gap-1.5 sm:grid-cols-2 lg:grid-cols-4 text-xs">
                {q.options.map((opt) => (
                  <div
                    key={opt.id}
                    className={`rounded-lg border px-2.5 py-1.5 ${
                      opt.is_correct
                        ? "border-emerald-300 bg-emerald-50 font-semibold text-emerald-900"
                        : "border-slate-200 bg-slate-50 text-slate-700"
                    }`}
                  >
                    <span className="font-bold mr-1">{opt.label}.</span>
                    {opt.text}
                  </div>
                ))}
              </div>

              {q.explanation && (
                <p className="text-xs text-slate-600">
                  <strong>Explanation:</strong> {q.explanation}
                </p>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
