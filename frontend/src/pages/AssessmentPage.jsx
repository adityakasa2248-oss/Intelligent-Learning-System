import { ArrowRight, Brain, CheckCircle2, Info, Sparkles, XCircle } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import ErrorAlert from "../components/ErrorAlert";
import MasteryBar from "../components/MasteryBar";
import Spinner from "../components/Spinner";
import { extractErrorMessage, studentAPI } from "../services/api";

export default function AssessmentPage() {
  const { sessionId } = useParams();
  const navigate = useNavigate();

  const [session, setSession] = useState(null);
  const [currentQuestion, setCurrentQuestion] = useState(null);
  const [selectedOptionId, setSelectedOptionId] = useState(null);
  const [mastery, setMastery] = useState([]);
  const [feedback, setFeedback] = useState(null);
  const [pendingNextQuestion, setPendingNextQuestion] = useState(null);
  const [sessionCompleted, setSessionCompleted] = useState(false);
  const [cycleAdvancedBanner, setCycleAdvancedBanner] = useState(false);

  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const questionStartRef = useRef(Date.now());

  const loadSession = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await studentAPI.getAssessment(sessionId);
      setSession(data);
      setMastery(data.mastery || []);
      if (data.status === "completed") {
        navigate(`/student/assessments/${sessionId}/summary`, { replace: true });
        return;
      }
      setCurrentQuestion(data.current_question);
      questionStartRef.current = Date.now();
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to load assessment session."));
    } finally {
      setLoading(false);
    }
  }, [sessionId, navigate]);

  useEffect(() => {
    loadSession();
  }, [loadSession]);

  const handleSubmit = async () => {
    if (!selectedOptionId || !currentQuestion) return;
    setSubmitting(true);
    setError("");
    try {
      const elapsed = Math.max(0, Date.now() - questionStartRef.current);
      const res = await studentAPI.submitAnswer(sessionId, {
        question_id: currentQuestion.id,
        selected_option_id: selectedOptionId,
        response_time_ms: elapsed,
      });
      setSession((prev) => ({
        ...prev,
        total_questions: res.questions_answered,
        correct_count: res.correct_count,
        status: res.session_status,
        current_cycle: res.current_cycle ?? prev?.current_cycle,
        attempted_in_cycle: res.attempted_in_cycle ?? prev?.attempted_in_cycle,
        approved_pool_size: res.approved_pool_size ?? prev?.approved_pool_size,
        remaining_in_cycle: res.remaining_in_cycle ?? prev?.remaining_in_cycle,
      }));
      if (res.cycle_advanced) setCycleAdvancedBanner(true);
      setMastery(res.mastery);
      setFeedback(res.feedback);
      setPendingNextQuestion(res.next_question);
      setSessionCompleted(res.session_status === "completed" || !res.next_question);
    } catch (err) {
      setError(extractErrorMessage(err, "Could not submit your answer."));
    } finally {
      setSubmitting(false);
    }
  };

  const handleContinue = () => {
    if (sessionCompleted || !pendingNextQuestion) {
      navigate(`/student/assessments/${sessionId}/summary`);
      return;
    }
    setCurrentQuestion(pendingNextQuestion);
    setPendingNextQuestion(null);
    setFeedback(null);
    setSelectedOptionId(null);
    questionStartRef.current = Date.now();
  };

  if (loading) return <Spinner label="Loading adaptive question..." />;

  const answered = session?.total_questions || 0;
  const total = session?.max_questions || 1;
  const progressPct = Math.min(100, Math.round((answered / total) * 100));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wide text-blue-600">
            {session?.subject_name || "Subject"} · Adaptive Assessment · Session #{sessionId}
          </p>
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="text-xl font-bold text-slate-900">
              Question {Math.min(answered + (feedback ? 0 : 1), total)} of {total}
            </h1>
            {session?.approved_pool_size > 0 && (
              <span className="inline-flex items-center rounded-full border border-blue-200 bg-blue-50 px-2.5 py-0.5 text-xs font-semibold text-blue-700">
                Cycle #{session.current_cycle || 1} · {session.attempted_in_cycle || 0}/
                {session.approved_pool_size} attempted
              </span>
            )}
          </div>
        </div>
        <Link to="/student" className="btn-secondary py-2">
          Save & exit
        </Link>
      </div>

      {/* Progress bar */}
      <div className="space-y-1.5">
        <div className="flex justify-between text-xs font-medium text-slate-600">
          <span>
            Progress: {answered} of {total} answered
          </span>
          <span>{session?.correct_count || 0} correct</span>
        </div>
        <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-200">
          <div
            className="h-full rounded-full bg-gradient-to-r from-blue-600 to-violet-600 transition-all duration-300"
            style={{ width: `${progressPct}%` }}
          />
        </div>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError("")} />

      {cycleAdvancedBanner && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-900 flex items-center justify-between gap-3">
          <span>
            You completed every unique approved question in the previous cycle for{" "}
            <strong>{session?.subject_name}</strong>! Started{" "}
            <strong>Cycle #{session?.current_cycle}</strong> while preserving all previous history.
          </span>
          <button
            type="button"
            onClick={() => setCycleAdvancedBanner(false)}
            className="text-xs font-semibold text-emerald-700 hover:underline"
          >
            Dismiss
          </button>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2 space-y-5">
          {currentQuestion && (
            <div className="card p-6 sm:p-8 space-y-6">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="inline-flex items-center rounded-full bg-indigo-50 px-3 py-1 text-xs font-semibold text-indigo-700">
                    {currentQuestion.subject_name} · {currentQuestion.topic_name}
                  </span>
                  <span className="inline-flex items-center rounded-full bg-blue-50 px-3 py-1 text-xs font-semibold text-blue-700">
                    {currentQuestion.concept_name}
                  </span>
                  {currentQuestion.is_ai_generated && (
                    <span className="inline-flex items-center gap-1 rounded-full border border-violet-200 bg-violet-50 px-2.5 py-1 text-xs font-semibold text-violet-700">
                      <Sparkles className="h-3 w-3" />
                      AI-Generated · Validated
                    </span>
                  )}
                </div>
                <span className="inline-flex items-center rounded-full bg-slate-100 px-2.5 py-1 text-xs font-medium text-slate-600">
                  Difficulty {currentQuestion.difficulty}/3
                </span>
              </div>

              <h2 className="text-xl font-semibold leading-snug text-slate-900">
                {currentQuestion.prompt}
              </h2>

              <div className="space-y-3">
                {currentQuestion.options.map((opt) => {
                  const isSelected = selectedOptionId === opt.id;
                  const isCorrectOpt = feedback && feedback.correct_option_id === opt.id;
                  const isWrongSelected = feedback && isSelected && !feedback.is_correct;

                  let style =
                    "border-slate-200 bg-white hover:border-blue-300 hover:bg-blue-50/40";
                  if (isCorrectOpt) style = "border-emerald-500 bg-emerald-50 text-emerald-900";
                  else if (isWrongSelected) style = "border-red-400 bg-red-50 text-red-900";
                  else if (isSelected) style = "border-blue-600 bg-blue-50 ring-2 ring-blue-500/20";

                  return (
                    <button
                      key={opt.id}
                      type="button"
                      disabled={Boolean(feedback) || submitting}
                      onClick={() => setSelectedOptionId(opt.id)}
                      className={`flex w-full items-center gap-3.5 rounded-xl border p-4 text-left transition ${style}`}
                    >
                      <span
                        className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg text-sm font-bold ${
                          isSelected && !feedback
                            ? "bg-blue-600 text-white"
                            : isCorrectOpt
                            ? "bg-emerald-600 text-white"
                            : isWrongSelected
                            ? "bg-red-500 text-white"
                            : "bg-slate-100 text-slate-700"
                        }`}
                      >
                        {opt.label}
                      </span>
                      <span className="text-sm font-medium">{opt.text}</span>
                    </button>
                  );
                })}
              </div>

              {!feedback ? (
                <div className="flex justify-end">
                  <button
                    type="button"
                    disabled={!selectedOptionId || submitting}
                    onClick={handleSubmit}
                    className="btn-primary px-6 py-2.5"
                  >
                    {submitting ? "Evaluating response & updating BKT..." : "Submit Answer"}
                  </button>
                </div>
              ) : (
                <div className="space-y-4">
                  <div
                    className={`rounded-xl border p-4 space-y-2 ${
                      feedback.is_correct
                        ? "border-emerald-200 bg-emerald-50"
                        : "border-amber-200 bg-amber-50"
                    }`}
                  >
                    <div className="flex items-center gap-2 font-bold text-sm">
                      {feedback.is_correct ? (
                        <>
                          <CheckCircle2 className="h-5 w-5 text-emerald-600" />
                          <span className="text-emerald-800">Correct Answer!</span>
                        </>
                      ) : (
                        <>
                          <XCircle className="h-5 w-5 text-amber-600" />
                          <span className="text-amber-900">
                            Not quite — Correct answer is {feedback.correct_option_label} (
                            {feedback.correct_option_text})
                          </span>
                        </>
                      )}
                    </div>
                    <p className="text-sm text-slate-700">{feedback.selected_option_feedback}</p>
                    <p className="text-xs text-slate-600">
                      <strong>Explanation:</strong> {feedback.explanation}
                    </p>
                    {feedback.possible_misconception_name && (
                      <p className="text-xs text-violet-800 bg-white/70 border border-violet-200 rounded-lg p-2.5">
                        <strong>Possible indicator:</strong> {feedback.possible_misconception_name}.{" "}
                        {feedback.misconception_note}
                      </p>
                    )}
                    <p className="text-xs text-slate-600 pt-1">
                      BKT Mastery Update:{" "}
                      <strong>{Math.round(feedback.prior_mastery * 100)}%</strong> →{" "}
                      <strong>{Math.round(feedback.next_mastery * 100)}%</strong> (predicted
                      P(correct) was {Math.round(feedback.predicted_p_correct * 100)}%)
                    </p>
                  </div>

                  <div className="flex justify-end">
                    <button type="button" onClick={handleContinue} className="btn-purple px-6 py-2.5">
                      {sessionCompleted ? "View Assessment Summary" : "Next Selected Question"}
                      <ArrowRight className="h-4 w-4" />
                    </button>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Explainable Adaptive Selection Card */}
          {currentQuestion?.selection && (
            <div className="card border-violet-200 bg-violet-50/40 p-5 space-y-2">
              <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wide text-violet-700">
                <Brain className="h-4 w-4" />
                Why the engine chose this question
              </div>
              <p className="text-xs leading-relaxed text-slate-700">
                {currentQuestion.selection.selection_reason}
              </p>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 pt-1 text-xs">
                <div className="rounded-lg bg-white border border-violet-100 p-2">
                  <span className="text-slate-500 block">EIG</span>
                  <span className="font-bold text-violet-700">
                    {currentQuestion.selection.eig.toFixed(4)} bits
                  </span>
                </div>
                <div className="rounded-lg bg-white border border-violet-100 p-2">
                  <span className="text-slate-500 block">Current Entropy</span>
                  <span className="font-bold text-slate-800">
                    {currentQuestion.selection.current_entropy.toFixed(4)}
                  </span>
                </div>
                <div className="rounded-lg bg-white border border-violet-100 p-2">
                  <span className="text-slate-500 block">Predicted P(correct)</span>
                  <span className="font-bold text-blue-700">
                    {Math.round(currentQuestion.selection.predicted_p_correct * 100)}%
                  </span>
                </div>
                <div className="rounded-lg bg-white border border-violet-100 p-2">
                  <span className="text-slate-500 block">Unused Pool</span>
                  <span className="font-bold text-slate-800">
                    {currentQuestion.selection.candidate_count} items
                  </span>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Live Concept Mastery Sidebar */}
        <div className="card p-5 space-y-4 h-fit">
          <div className="flex items-center gap-2">
            <Info className="h-4 w-4 text-blue-600" />
            <h3 className="text-sm font-bold text-slate-900">
              {session?.subject_name ? `${session.subject_name} Mastery` : "Live Concept Mastery"}
            </h3>
          </div>
          <div className="space-y-3.5">
            {mastery.map((m) => (
              <MasteryBar
                key={m.concept_id}
                name={m.concept_name}
                probability={m.mastery_probability}
                level={m.level}
                attempts={m.attempts_count}
              />
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
