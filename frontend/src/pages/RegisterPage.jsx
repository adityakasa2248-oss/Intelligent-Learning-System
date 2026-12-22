import { Brain, MailCheck } from "lucide-react";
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
    consent_given: false,
  });
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [confirmationEmail, setConfirmationEmail] = useState("");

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
      if (result.needsEmailConfirmation) {
        setConfirmationEmail(result.email);
        return;
      }
      navigate(result.user?.role === "teacher" ? "/teacher" : "/student", { replace: true });
    } catch (err) {
      setError(extractErrorMessage(err, "Registration failed. Please check your details."));
    } finally {
      setSubmitting(false);
    }
  };

  if (confirmationEmail) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center bg-slate-50 px-4 py-10">
        <div className="card w-full max-w-md p-8 text-center space-y-4">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-blue-50 text-blue-600">
            <MailCheck className="h-6 w-6" />
          </div>
          <h1 className="text-xl font-bold text-slate-900">Confirm your email</h1>
          <p className="text-sm text-slate-600">
            We&apos;ve sent a confirmation link to <strong>{confirmationEmail}</strong>. Click the
            link in your inbox, then sign in to start using PS-4 Intelligent Learning.
          </p>
          <div className="flex flex-col gap-2 pt-2">
            <Link to="/login" className="btn-primary w-full py-2.5">
              Go to sign in
            </Link>
            <Link to="/syllabus" className="btn-secondary w-full py-2">
              Browse Syllabus meanwhile
            </Link>
          </div>
        </div>
      </div>
    );
  }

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
            Register via Supabase Auth as a student or teacher for adaptive assessments.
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
              placeholder="e.g., Priya Nair"
            />
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold text-slate-700">Email address</label>
            <input
              type="email"
              required
              value={form.email}
              onChange={handleChange("email")}
              className="input-field"
              placeholder="name@school.edu"
            />
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold text-slate-700">
              Password (minimum 8 characters)
            </label>
            <input
              type="password"
              required
              minLength={8}
              value={form.password}
              onChange={handleChange("password")}
              className="input-field"
              placeholder="Create a strong password"
            />
          </div>

          {form.role === "student" ? (
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1.5 block text-xs font-semibold text-slate-700">
                  Grade level
                </label>
                <select
                  value={form.grade_level}
                  onChange={handleChange("grade_level")}
                  className="input-field"
                >
                  {[5, 6, 7, 8, 9, 10].map((g) => (
                    <option key={g} value={`Grade ${g}`}>
                      Grade {g}
                    </option>
                  ))}
                </select>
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
                  placeholder="Strengthen fractions"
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
                placeholder="Mathematics"
              />
            </div>
          )}

          <label className="flex items-start gap-2.5 rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-600 cursor-pointer">
            <input
              type="checkbox"
              checked={form.consent_given}
              onChange={handleChange("consent_given")}
              className="mt-0.5 h-4 w-4 rounded border-slate-300 text-blue-600 focus:ring-blue-500"
            />
            <span>
              I consent to storing my assessment responses and concept mastery estimates strictly
              for personalized diagnostic feedback and authorized teacher review. No sensitive data
              is shared publicly.
            </span>
          </label>

          <button type="submit" disabled={submitting} className="btn-primary w-full py-2.5">
            {submitting ? "Creating account..." : "Create account"}
          </button>
        </form>

        <p className="text-center text-sm text-slate-600">
          Already registered?{" "}
          <Link to="/login" className="font-semibold text-blue-600 hover:underline">
            Sign in
          </Link>
        </p>
      </div>
    </div>
  );
}
