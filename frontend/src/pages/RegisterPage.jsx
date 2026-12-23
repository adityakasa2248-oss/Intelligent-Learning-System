import { Brain } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import ErrorAlert from "../components/ErrorAlert";
import { useAuth } from "../hooks/useAuth";
import { extractErrorMessage } from "../services/api";

export default function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    password: "",
    role: "student",
    grade_level: "Grade 7",
    learning_goal: "",
    department: "Mathematics",
    consent_given: true,
  });
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const handleChange = (field) => (e) => {
    const val = e.target.type === "checkbox" ? e.target.checked : e.target.value;
    setForm((prev) => ({ ...prev, [field]: val }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    if (!form.consent_given) {
      setError("Please confirm consent for diagnostic learning data storage before continuing.");
      return;
    }
    setSubmitting(true);
    try {
      const result = await register(form);
      navigate(result.user?.role === "teacher" ? "/teacher" : "/student", { replace: true });
    } catch (err) {
      setError(extractErrorMessage(err, "Registration failed. Please check your details."));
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

      <div className="card w-full max-w-lg p-8 space-y-6">
        <div className="text-center">
          <h1 className="text-2xl font-bold text-slate-900">Create your account</h1>
          <p className="mt-1 text-sm text-slate-500">
            Quick signup with any username or email — instant access, no email link needed.
          </p>
        </div>

        <ErrorAlert message={error} onDismiss={() => setError("")} />

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            {["student", "teacher"].map((role) => (
              <button
                key={role}
                type="button"
                onClick={() => setForm((prev) => ({ ...prev, role }))}
                className={`rounded-lg border px-4 py-2.5 text-sm font-semibold capitalize transition ${
                  form.role === role
                    ? "border-blue-600 bg-blue-50 text-blue-700"
                    : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
                }`}
              >
                {role}
              </button>
            ))}
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold text-slate-700">Full name</label>
            <input
              type="text"
              required
              minLength={2}
              value={form.full_name}
              onChange={handleChange("full_name")}
              className="input-field"
              placeholder="e.g., Aditya Kumar"
            />
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold text-slate-700">
              Username or Email
            </label>
            <input
              type="text"
              required
              minLength={2}
              autoComplete="username"
              value={form.email}
              onChange={handleChange("email")}
              className="input-field"
              placeholder="e.g., aditya or aditya@school.com"
            />
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold text-slate-700">
              Password (minimum 6 characters)
            </label>
            <input
              type="password"
              required
              minLength={6}
              autoComplete="new-password"
              value={form.password}
              onChange={handleChange("password")}
              className="input-field"
              placeholder="Create a password"
            />
          </div>

          {form.role === "student" ? (
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1.5 block text-xs font-semibold text-slate-700">
                  Grade level
                </label>
                <input
                  type="text"
                  value={form.grade_level}
                  onChange={handleChange("grade_level")}
                  className="input-field"
                  placeholder="e.g., Grade 7"
                />
              </div>
              <div>
                <label className="mb-1.5 block text-xs font-semibold text-slate-700">
                  Learning goal (optional)
                </label>
                <input
                  type="text"
                  value={form.learning_goal}
                  onChange={handleChange("learning_goal")}
                  className="input-field"
                  placeholder="e.g., Master fractions"
                />
              </div>
            </div>
          ) : (
            <div>
              <label className="mb-1.5 block text-xs font-semibold text-slate-700">Department</label>
              <input
                type="text"
                value={form.department}
                onChange={handleChange("department")}
                className="input-field"
                placeholder="e.g., Mathematics"
              />
            </div>
          )}

          <label className="flex items-start gap-2.5 text-xs text-slate-600 cursor-pointer">
            <input
              type="checkbox"
              checked={form.consent_given}
              onChange={handleChange("consent_given")}
              className="mt-0.5 h-4 w-4 rounded border-slate-300 text-blue-600 focus:ring-blue-500"
            />
            <span>
              I agree to store my learning progress and diagnostic assessment responses inside the
              PS-4 Intelligent Learning System.
            </span>
          </label>

          <button type="submit" disabled={submitting} className="btn-primary w-full py-2.5">
            {submitting ? "Creating account..." : "Create account"}
          </button>
        </form>

        <p className="text-center text-sm text-slate-600">
          Already have an account?{" "}
          <Link to="/login" className="font-semibold text-blue-600 hover:underline">
            Sign in
          </Link>
        </p>
      </div>
    </div>
  );
}
