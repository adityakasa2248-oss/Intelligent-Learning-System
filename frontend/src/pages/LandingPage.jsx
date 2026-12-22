import { ArrowRight, BarChart3, Brain, CheckCircle2, Target } from "lucide-react";
import { Link, Navigate } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import Spinner from "../components/Spinner";

export default function LandingPage() {
  const { user, loading } = useAuth();

  if (loading) return <Spinner label="Loading..." />;
  if (user) {
    return <Navigate to={user.role === "teacher" ? "/teacher" : "/student"} replace />;
  }

  return (
    <div className="min-h-screen bg-white">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-gradient-to-br from-blue-600 to-violet-600 text-white">
              <Brain className="h-5 w-5" />
            </div>
            <span className="text-base font-bold text-slate-900">PS-4 Intelligent Learning</span>
          </div>
          <div className="flex items-center gap-3">
            <Link to="/syllabus" className="hidden sm:inline-flex items-center rounded-lg px-3 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-100">
              Syllabus
            </Link>
            <Link to="/login" className="btn-secondary py-2">
              Sign in
            </Link>
            <Link to="/register" className="btn-primary py-2">
              Get started
            </Link>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
        <div className="grid gap-12 lg:grid-cols-2 lg:items-center">
          <div className="space-y-6">
            <span className="inline-flex items-center gap-2 rounded-full border border-violet-200 bg-violet-50 px-3 py-1 text-xs font-semibold text-violet-700">
              Adaptive Diagnostic Assessment Platform
            </span>
            <h1 className="text-4xl font-bold tracking-tight text-slate-900 sm:text-5xl">
              Discover <span className="text-blue-600">why</span> a student struggles, not just their score.
            </h1>
            <p className="text-base leading-relaxed text-slate-600">
              Two students with identical marks can hold completely different misconceptions. PS-4
              uses Bayesian Knowledge Tracing, response prediction, and Expected Information Gain
              to select the most informative next question for each learner in real time.
            </p>
            <div className="flex flex-wrap gap-3">
              <Link to="/register" className="btn-primary px-6 py-3">
                Create account
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link to="/syllabus" className="btn-secondary px-6 py-3">
                Explore Syllabus
              </Link>
              <Link to="/login" className="btn-secondary px-6 py-3">
                Sign in
              </Link>
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            {[
              {
                icon: Brain,
                color: "text-blue-600 bg-blue-50",
                title: "Bayesian Knowledge Tracing",
                desc: "Maintains separate mastery probabilities for every concept using P(L0), P(T), P(G), and P(S).",
              },
              {
                icon: Target,
                color: "text-violet-600 bg-violet-50",
                title: "Expected Information Gain",
                desc: "Scores every unused question by entropy reduction and asks the highest-value question next.",
              },
              {
                icon: CheckCircle2,
                color: "text-emerald-600 bg-emerald-50",
                title: "Misconception Detection",
                desc: "Flags possible error patterns calibrated by repeated evidence—never overclaiming from a single slip.",
              },
              {
                icon: BarChart3,
                color: "text-indigo-600 bg-indigo-50",
                title: "Teacher Analytics & Sim",
                desc: "Visualizes classroom gaps and compares Adaptive vs Fixed vs Random selection on simulated cohorts.",
              },
            ].map(({ icon: Icon, color, title, desc }) => (
              <div key={title} className="card p-5 space-y-2.5">
                <div className={`inline-flex rounded-lg p-2.5 ${color}`}>
                  <Icon className="h-5 w-5" />
                </div>
                <h2 className="text-sm font-bold text-slate-900">{title}</h2>
                <p className="text-xs leading-relaxed text-slate-600">{desc}</p>
              </div>
            ))}
          </div>
        </div>
      </main>
    </div>
  );
}
