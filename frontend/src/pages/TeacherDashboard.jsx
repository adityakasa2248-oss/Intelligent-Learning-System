import {
  AlertTriangle,
  BarChart3,
  BookOpen,
  Brain,
  CheckCircle2,
  CheckSquare,
  FileText,
  Search,
  Sparkles,
  Target,
  Users,
} from "lucide-react";
import { useCallback, useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import ErrorAlert from "../components/ErrorAlert";
import Spinner from "../components/Spinner";
import StatCard from "../components/StatCard";
import { extractErrorMessage, teacherAPI } from "../services/api";

export default function TeacherDashboard() {
  const [data, setData] = useState(null);
  const [cyclesData, setCyclesData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // Student directory search, filter, and sort controls
  const [searchQuery, setSearchQuery] = useState("");
  const [gradeFilter, setGradeFilter] = useState("all");
  const [subjectFilter, setSubjectFilter] = useState("all");
  const [sortBy, setSortBy] = useState("mastery_asc");
  const [miscSubjectFilter, setMiscSubjectFilter] = useState("all");

  const loadOverview = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [res, cyclesRes] = await Promise.all([
        teacherAPI.overview(),
        teacherAPI.cycles().catch(() => null),
      ]);
      setData(res);
      setCyclesData(cyclesRes);
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to load teacher dashboard."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadOverview();
  }, [loadOverview]);

  const gradeOptions = useMemo(() => {
    if (!data?.student_performance) return [];
    return Array.from(new Set(data.student_performance.map((s) => s.grade_level))).sort();
  }, [data]);

  const subjectNames = useMemo(() => {
    if (!data?.subject_performance_summary) return [];
    return data.subject_performance_summary.map((s) => s.subject_name);
  }, [data]);

  const filteredStudents = useMemo(() => {
    if (!data?.student_performance) return [];
    const q = searchQuery.trim().toLowerCase();
    const list = data.student_performance.filter((s) => {
      if (q) {
        const match =
          s.full_name.toLowerCase().includes(q) ||
          s.student_code.toLowerCase().includes(q) ||
          (s.email || "").toLowerCase().includes(q) ||
          s.grade_level.toLowerCase().includes(q);
        if (!match) return false;
      }
      if (gradeFilter !== "all" && s.grade_level !== gradeFilter) return false;
      if (
        subjectFilter !== "all" &&
        !(s.subjects_attempted_names || []).includes(subjectFilter)
      ) {
        return false;
      }
      return true;
    });

    const sorted = [...list];
    switch (sortBy) {
      case "mastery_desc":
        sorted.sort((a, b) => b.average_mastery - a.average_mastery);
        break;
      case "name_asc":
        sorted.sort((a, b) => a.full_name.localeCompare(b.full_name));
        break;
      case "assessments_desc":
        sorted.sort((a, b) => b.completed_assessments - a.completed_assessments);
        break;
      case "accuracy_desc":
        sorted.sort((a, b) => b.accuracy_percent - a.accuracy_percent);
        break;
      case "mastery_asc":
      default:
        sorted.sort((a, b) => a.average_mastery - b.average_mastery);
        break;
    }
    return sorted;
  }, [data, searchQuery, gradeFilter, subjectFilter, sortBy]);

  const filteredMisconceptions = useMemo(() => {
    if (!data?.common_misconceptions) return [];
    if (miscSubjectFilter === "all") return data.common_misconceptions;
    return data.common_misconceptions.filter((m) => m.subject_name === miscSubjectFilter);
  }, [data, miscSubjectFilter]);

  if (loading) return <Spinner label="Aggregating multi-subject classroom analytics..." />;

  const subjectChartData = (data?.subject_performance_summary || []).map((s) => ({
    subject: s.subject_name.replace("Computer Science", "Comp Sci").replace("Social Studies", "Social St."),
    mastery: Math.round(s.average_mastery * 100),
    accuracy: s.accuracy_percent,
  }));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Complete Teacher Portal</h1>
          <p className="mt-1 text-sm text-slate-500">
            Central view across all students, all subjects, concept mastery, and misconception patterns.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link to="/teacher/questions" className="btn-secondary">
            <CheckSquare className="h-4 w-4" />
            Question Bank
            {data?.approval_counts?.pending > 0 && (
              <span className="ml-1 rounded-full bg-amber-100 px-1.5 py-0.5 text-[10px] font-bold text-amber-800">
                {data.approval_counts.pending} pending
              </span>
            )}
          </Link>
          <Link to="/teacher/reports" className="btn-primary">
            <FileText className="h-4 w-4" />
            All Student Reports
          </Link>
          <Link to="/teacher/evaluation" className="btn-purple">
            <Brain className="h-4 w-4" />
            Strategy Simulation
          </Link>
        </div>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError("")} />

      {data && (
        <>
          {/* KPI Strip */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
            <StatCard
              label="Total Students"
              value={data.total_students}
              accent="blue"
              icon={Users}
            />
            <StatCard
              label="Total Subjects"
              value={data.total_subjects}
              accent="purple"
              icon={BookOpen}
            />
            <StatCard
              label="Completed"
              value={data.completed_assessments}
              subtitle={`${data.in_progress_assessments} in progress`}
              accent="emerald"
              icon={CheckCircle2}
            />
            <StatCard
              label="Questions Attempted"
              value={data.total_responses}
              subtitle={`${data.average_score_percent}% avg score`}
              accent="blue"
              icon={BarChart3}
            />
            <StatCard
              label="Overall Avg Mastery"
              value={`${Math.round(data.overall_average_mastery * 100)}%`}
              accent="purple"
              icon={Target}
            />
            <StatCard
              label="Need Attention"
              value={data.students_requiring_attention.length}
              subtitle="Mastery < 60% or weak spot"
              accent="amber"
              icon={AlertTriangle}
            />
          </div>

          {/* Subject-wise Performance Summary Chart + Cards */}
          <div className="grid gap-6 lg:grid-cols-3">
            <div className="card p-6 lg:col-span-2 space-y-4">
              <div>
                <h2 className="text-base font-bold text-slate-900">
                  Subject-wise Performance Summary (%)
                </h2>
                <p className="text-xs text-slate-500">
                  Compares estimated BKT mastery vs raw question accuracy across all active subjects.
                </p>
              </div>
              <div className="h-72 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={subjectChartData} margin={{ top: 10, right: 16, left: -10, bottom: 12 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="subject" tick={{ fontSize: 11, fill: "#475569" }} />
                    <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: "#475569" }} />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="mastery" name="Avg Mastery %" fill="#2563eb" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="accuracy" name="Accuracy %" fill="#7c3aed" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="card p-6 space-y-4">
              <div>
                <h2 className="text-base font-bold text-slate-900">Students Requiring Attention</h2>
                <p className="text-xs text-slate-500">
                  Learners with low overall mastery or a weak concept below 45%.
                </p>
              </div>
              {data.students_requiring_attention.length === 0 ? (
                <p className="text-sm text-slate-500">No students currently flagged.</p>
              ) : (
                <div className="space-y-2.5 max-h-72 overflow-y-auto pr-1">
                  {data.students_requiring_attention.map((s) => (
                    <Link
                      key={s.student_id}
                      to={`/teacher/students/${s.student_id}`}
                      className="block rounded-lg border border-amber-200 bg-amber-50/60 p-3 hover:bg-amber-50 transition"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-sm font-semibold text-slate-900">{s.full_name}</span>
                        <span className="text-xs font-bold text-amber-800">
                          {Math.round(s.average_mastery * 100)}% avg
                        </span>
                      </div>
                      <p className="mt-0.5 text-[11px] text-slate-600">
                        Weakest: {s.weakest_subject} · {s.weakest_concept} (
                        {s.weakest_mastery !== null ? Math.round(s.weakest_mastery * 100) : 0}%)
                      </p>
                    </Link>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* Subject Metric Cards */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
            {data.subject_performance_summary.map((s) => (
              <div key={s.subject_id} className="card p-4 space-y-2">
                <p className="text-sm font-bold text-slate-900">{s.subject_name}</p>
                <p className="text-2xl font-bold text-blue-700">
                  {Math.round(s.average_mastery * 100)}%
                </p>
                <div className="space-y-0.5 text-[11px] text-slate-500">
                  <p>{s.completed_assessments} completed assessment(s)</p>
                  <p>{s.total_attempts} questions · {s.accuracy_percent}% acc</p>
                  <p>{s.weak_concepts_count} weak concept(s)</p>
                </div>
              </div>
            ))}
          </div>

          {/* AI-Generated Question Analytics */}
          {data.ai_analytics && (
            <div className="card p-6 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
                    <Sparkles className="h-4 w-4 text-violet-600" />
                    AI-Generated Adaptive Question Analytics
                  </h2>
                  <p className="text-xs text-slate-500">
                    Tracks validated dynamic questions generated for students&apos; weak concepts and
                    compares student performance vs predefined questions.
                  </p>
                </div>
                <span className="rounded-full border border-violet-200 bg-violet-50 px-3 py-1 text-xs font-semibold text-violet-700">
                  {data.ai_analytics.total_ai_questions_generated} AI questions generated
                </span>
              </div>

              <div className="grid gap-4 lg:grid-cols-3">
                <div className="grid grid-cols-2 gap-3 lg:col-span-1">
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                    <p className="text-[11px] font-semibold uppercase text-slate-500">Generated</p>
                    <p className="mt-1 text-xl font-bold text-violet-700">
                      {data.ai_analytics.total_ai_questions_generated}
                    </p>
                  </div>
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                    <p className="text-[11px] font-semibold uppercase text-slate-500">
                      Concepts Targeted
                    </p>
                    <p className="mt-1 text-xl font-bold text-blue-700">
                      {data.ai_analytics.targeted_concepts_count}
                    </p>
                  </div>
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                    <p className="text-[11px] font-semibold uppercase text-slate-500">AI Accuracy</p>
                    <p className="mt-1 text-xl font-bold text-emerald-700">
                      {data.ai_analytics.ai_accuracy_percent}%
                    </p>
                    <p className="text-[10px] text-slate-500">
                      {data.ai_analytics.ai_questions_attempted} attempted
                    </p>
                  </div>
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                    <p className="text-[11px] font-semibold uppercase text-slate-500">
                      Seed Accuracy
                    </p>
                    <p className="mt-1 text-xl font-bold text-slate-800">
                      {data.ai_analytics.predefined_accuracy_percent}%
                    </p>
                    <p className="text-[10px] text-slate-500">
                      {data.ai_analytics.predefined_questions_attempted} attempted
                    </p>
                  </div>
                </div>

                <div className="h-44 lg:col-span-2">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={[
                        {
                          source: "AI-Generated",
                          accuracy: data.ai_analytics.ai_accuracy_percent,
                          attempted: data.ai_analytics.ai_questions_attempted,
                        },
                        {
                          source: "Predefined Seed",
                          accuracy: data.ai_analytics.predefined_accuracy_percent,
                          attempted: data.ai_analytics.predefined_questions_attempted,
                        },
                      ]}
                      margin={{ top: 8, right: 16, left: -10, bottom: 5 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="source" tick={{ fontSize: 12 }} />
                      <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Bar
                        dataKey="accuracy"
                        name="Accuracy %"
                        fill="#7c3aed"
                        radius={[6, 6, 0, 0]}
                      />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>
          )}

          {/* Student Question-Cycle Progress Matrix */}
          {cyclesData && cyclesData.students?.length > 0 && (
            <div className="card p-6 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h2 className="text-base font-bold text-slate-900">
                    No-Repetition Question Cycle Progress
                  </h2>
                  <p className="text-xs text-slate-500">
                    Independent cycle number and unique approved questions attempted per student and
                    subject.
                  </p>
                </div>
                {data.approval_counts && (
                  <Link
                    to="/teacher/questions"
                    className="rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-700 hover:bg-emerald-100"
                  >
                    {data.approval_counts.approved} approved · {data.approval_counts.pending}{" "}
                    pending · {data.approval_counts.rejected} rejected
                  </Link>
                )}
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 uppercase text-slate-500">
                      <th className="py-2 pr-3">Student</th>
                      {cyclesData.subjects.map((subj) => (
                        <th key={subj.id} className="py-2 px-2">
                          {subj.code}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {cyclesData.students.map((st) => (
                      <tr key={st.student_id}>
                        <td className="py-2.5 pr-3">
                          <Link
                            to={`/teacher/students/${st.student_id}`}
                            className="font-semibold text-slate-900 hover:text-blue-600 hover:underline"
                          >
                            {st.full_name}
                          </Link>
                          <span className="block text-[10px] text-slate-500">{st.student_code}</span>
                        </td>
                        {st.subjects.map((sp) => (
                          <td key={sp.subject_id} className="py-2.5 px-2 whitespace-nowrap">
                            <span className="font-semibold text-blue-700">
                              C{sp.current_cycle}
                            </span>
                            <span className="text-slate-600">
                              {" "}
                              · {sp.attempted_in_cycle}/{sp.approved_pool_size}
                            </span>
                            {sp.total_historical_attempts > sp.attempted_in_cycle && (
                              <span className="block text-[10px] text-slate-400">
                                {sp.total_historical_attempts} total
                              </span>
                            )}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Student Management Directory with Search, Filter, and Sort */}
          <div className="card p-6 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-base font-bold text-slate-900">Student Directory</h2>
                <p className="text-xs text-slate-500">
                  Click any student to open their complete multi-subject profile and adaptive trace.
                </p>
              </div>
              <span className="text-xs font-medium text-slate-500">
                Showing {filteredStudents.length} of {data.student_performance.length} students
              </span>
            </div>

            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <div className="relative">
                <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                <input
                  type="search"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Search name, email, ID, grade..."
                  className="input-field pl-9 py-2"
                />
              </div>

              <select
                value={gradeFilter}
                onChange={(e) => setGradeFilter(e.target.value)}
                className="input-field py-2"
                aria-label="Filter by grade"
              >
                <option value="all">All grades</option>
                {gradeOptions.map((g) => (
                  <option key={g} value={g}>
                    {g}
                  </option>
                ))}
              </select>

              <select
                value={subjectFilter}
                onChange={(e) => setSubjectFilter(e.target.value)}
                className="input-field py-2"
                aria-label="Filter by subject attempted"
              >
                <option value="all">All subjects attempted</option>
                {subjectNames.map((name) => (
                  <option key={name} value={name}>
                    Attempted {name}
                  </option>
                ))}
              </select>

              <select
                value={sortBy}
                onChange={(e) => setSortBy(e.target.value)}
                className="input-field py-2"
                aria-label="Sort students"
              >
                <option value="mastery_asc">Sort: Mastery (low → high)</option>
                <option value="mastery_desc">Sort: Mastery (high → low)</option>
                <option value="name_asc">Sort: Name (A → Z)</option>
                <option value="assessments_desc">Sort: Most assessments</option>
                <option value="accuracy_desc">Sort: Highest accuracy</option>
              </select>
            </div>

            {filteredStudents.length === 0 ? (
              <p className="py-6 text-center text-sm text-slate-500">
                No students match the selected search or filters.
              </p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead>
                    <tr className="border-b border-slate-200 text-xs uppercase text-slate-500">
                      <th className="py-2.5 pr-4">Student</th>
                      <th className="py-2.5 pr-4">Grade</th>
                      <th className="py-2.5 pr-4">Assessments</th>
                      <th className="py-2.5 pr-4">Subjects Attempted</th>
                      <th className="py-2.5 pr-4">Accuracy</th>
                      <th className="py-2.5 pr-4">Overall Progress</th>
                      <th className="py-2.5">Profile</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {filteredStudents.map((s) => (
                      <tr key={s.student_id} className="hover:bg-slate-50/70">
                        <td className="py-3 pr-4">
                          <p className="font-semibold text-slate-900">{s.full_name}</p>
                          <p className="text-xs text-slate-500">
                            {s.student_code}
                            {s.email ? ` · ${s.email}` : ""}
                          </p>
                          {s.registered_at && (
                            <p className="text-[11px] text-slate-400">
                              Joined {new Date(s.registered_at).toLocaleDateString()}
                            </p>
                          )}
                        </td>
                        <td className="py-3 pr-4 text-slate-600">{s.grade_level}</td>
                        <td className="py-3 pr-4 text-slate-700">{s.completed_assessments}</td>
                        <td className="py-3 pr-4">
                          {s.subjects_attempted_names?.length > 0 ? (
                            <div className="flex flex-wrap gap-1">
                              {s.subjects_attempted_names.map((sn) => (
                                <span
                                  key={sn}
                                  className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-700"
                                >
                                  {sn}
                                </span>
                              ))}
                            </div>
                          ) : (
                            <span className="text-xs text-slate-400">None yet</span>
                          )}
                        </td>
                        <td className="py-3 pr-4 text-slate-700">{s.accuracy_percent}%</td>
                        <td className="py-3 pr-4 min-w-[130px]">
                          <div className="flex items-center gap-2">
                            <div className="h-2 flex-1 rounded-full bg-slate-100 overflow-hidden">
                              <div
                                className="h-full rounded-full bg-blue-600"
                                style={{ width: `${Math.round(s.average_mastery * 100)}%` }}
                              />
                            </div>
                            <span className="text-xs font-bold text-blue-700 w-9 text-right">
                              {Math.round(s.average_mastery * 100)}%
                            </span>
                          </div>
                        </td>
                        <td className="py-3">
                          <Link
                            to={`/teacher/students/${s.student_id}`}
                            className="font-semibold text-blue-600 hover:underline whitespace-nowrap"
                          >
                            Open profile
                          </Link>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          {/* Common Misconception Patterns with Subject Filter */}
          <div className="card p-6 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-base font-bold text-slate-900">Common Misconception Patterns</h2>
                <p className="text-xs text-slate-500">
                  Aggregated across all subjects and responses. Single errors are possible slips, not confirmed misconceptions.
                </p>
              </div>
              <select
                value={miscSubjectFilter}
                onChange={(e) => setMiscSubjectFilter(e.target.value)}
                className="input-field w-auto py-1.5 text-xs"
                aria-label="Filter misconceptions by subject"
              >
                <option value="all">All subjects</option>
                {subjectNames.map((name) => (
                  <option key={name} value={name}>
                    {name}
                  </option>
                ))}
              </select>
            </div>
            {filteredMisconceptions.length === 0 ? (
              <p className="text-sm text-slate-500">No misconception indicators recorded yet.</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead>
                    <tr className="border-b border-slate-200 text-xs uppercase text-slate-500">
                      <th className="py-2.5 pr-4">Misconception Hypothesis</th>
                      <th className="py-2.5 pr-4">Subject / Concept</th>
                      <th className="py-2.5 pr-4">Students</th>
                      <th className="py-2.5 pr-4">Occurrences</th>
                      <th className="py-2.5">Suggested Remediation</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {filteredMisconceptions.map((m) => (
                      <tr key={m.code}>
                        <td className="py-3 pr-4 font-semibold text-slate-900">{m.name}</td>
                        <td className="py-3 pr-4 text-xs text-slate-600">
                          <span className="font-semibold text-slate-800">{m.subject_name}</span>
                          <br />
                          {m.concept_name}
                        </td>
                        <td className="py-3 pr-4 text-slate-700">{m.affected_students}</td>
                        <td className="py-3 pr-4 font-medium text-violet-700">
                          {m.total_occurrences}
                        </td>
                        <td className="py-3 text-xs text-slate-600 max-w-xs">{m.remediation_hint}</td>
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
