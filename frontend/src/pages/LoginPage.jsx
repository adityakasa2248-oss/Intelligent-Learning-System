import { Brain, CheckCircle2 } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import ErrorAlert from "../components/ErrorAlert";
import { useAuth } from "../hooks/useAuth";
import { extractErrorMessage } from "../services/api";

export default function LoginPage() {
  const { login, resetPassword } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [resetMode, setResetMode] = useState(false);
  const [resetSent, setResetSent] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setResetSent(false);
    setSubmitting(true);
    try {
      if (resetMode) {
        await resetPassword(email);
        setResetSent(true);
      } else {
        const user = await login(email, password);
        navigate(user?.role === "teacher" ? "/teacher" : "/student", { replace: true });
      }
    } catch (err) {
      setError(
        extractErrorMessage(
          err,
          resetMode
            ? "Could not send password reset email."
            : "Unable to sign in. Check your email and password."
        )
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-slate-50 px-4 py-10">
      <Link to="/" className="mb-6 flex items-center gap-2.5">
        <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-gradient-to-br from-blue-600 to-violet-600 text-white">
          <Brain className="h-5 w-5" />
        </div>
        <span className="text-lg font-bold text-slate-900">PS-4 Intelligent Learning</span>
      </Link>

      <div className="card w-full max-w-md p-8 space-y-6">
        <div className="text-center">
          <h1 className="text-2xl font-bold text-slate-900">
            {resetMode ? "Reset password" : "Sign in"}
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            {resetMode
              ? "Enter your email and we will send a Supabase password reset link."
              : "Powered by Supabase Auth · Access your student or teacher dashboard."}
          </p>
        </div>

        <ErrorAlert message={error} onDismiss={() => setError("")} />

        {resetSent && (
          <div className="flex items-start gap-2 rounded-lg border border-emerald-200 bg-emerald-50 p-3.5 text-sm text-emerald-800">
            <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />
            <span>Password reset email sent to <strong>{email}</strong>. Check your inbox.</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label htmlFor="email" className="mb-1.5 block text-xs font-semibold text-slate-700">
              Email address
            </label>
            <input
              id="email"
              type="email"
              required
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="input-field"
              placeholder="name@school.edu"
            />
          </div>

          {!resetMode && (
            <div>
              <div className="mb-1.5 flex items-center justify-between">
                <label htmlFor="password" className="block text-xs font-semibold text-slate-700">
                  Password
                </label>
                <button
                  type="button"
                  onClick={() => {
                    setResetMode(true);
                    setError("");
                    setResetSent(false);
                  }}
                  className="text-xs font-medium text-blue-600 hover:underline"
                >
                  Forgot password?
                </button>
              </div>
              <input
                id="password"
                type="password"
                required
                autoComplete="current-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="input-field"
                placeholder="Enter your password"
              />
            </div>
          )}

          <button type="submit" disabled={submitting} className="btn-primary w-full py-2.5">
            {submitting
              ? resetMode
                ? "Sending reset link..."
                : "Signing in..."
              : resetMode
              ? "Send reset link"
              : "Sign in"}
          </button>
        </form>

        <div className="space-y-2 text-center text-sm text-slate-600">
          {resetMode ? (
            <button
              type="button"
              onClick={() => {
                setResetMode(false);
                setError("");
                setResetSent(false);
              }}
              className="font-semibold text-blue-600 hover:underline"
            >
              Back to sign in
            </button>
          ) : (
            <p>
              Don&apos;t have an account?{" "}
              <Link to="/register" className="font-semibold text-blue-600 hover:underline">
                Register here
              </Link>
            </p>
          )}
          <p className="text-xs text-slate-500">
            <Link to="/syllabus" className="hover:text-blue-600 hover:underline">
              Browse Grades 5–10 Syllabus →
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
