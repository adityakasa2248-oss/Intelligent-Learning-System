import {
  ArrowRight,
  BookOpen,
  Brain,
  Calculator,
  ChevronDown,
  ChevronRight,
  Code2,
  FileText,
  FlaskConical,
  Globe2,
  GraduationCap,
  Layers,
  Play,
  Search,
  Sparkles,
} from "lucide-react";
import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import ErrorAlert from "../components/ErrorAlert";
import Layout from "../components/Layout";
import MasteryBar from "../components/MasteryBar";
import Spinner from "../components/Spinner";
import StatCard from "../components/StatCard";
import { useAuth } from "../hooks/useAuth";
import { extractErrorMessage, studentAPI, syllabusAPI } from "../services/api";
import { supabase } from "../services/supabase";

const SUBJECT_ICONS = {
  MATH: Calculator,
  SCI: FlaskConical,
  ENG: BookOpen,
  SOC: Globe2,
  CS: Code2,
};

const ACCENT_THEMES = {
  blue: {
    pill: "bg-blue-600 text-white",
    pillIdle: "bg-blue-50 text-blue-700 hover:bg-blue-100",
    border: "border-blue-200",
    icon: "bg-blue-50 text-blue-600 border-blue-100",
    badge: "bg-blue-50 text-blue-700 border-blue-200",
  },
  emerald: {
    pill: "bg-emerald-600 text-white",
    pillIdle: "bg-emerald-50 text-emerald-700 hover:bg-emerald-100",
    border: "border-emerald-200",
    icon: "bg-emerald-50 text-emerald-600 border-emerald-100",
    badge: "bg-emerald-50 text-emerald-700 border-emerald-200",
  },
  violet: {
    pill: "bg-violet-600 text-white",
    pillIdle: "bg-violet-50 text-violet-700 hover:bg-violet-100",
    border: "border-violet-200",
    icon: "bg-violet-50 text-violet-600 border-violet-100",
    badge: "bg-violet-50 text-violet-700 border-violet-200",
  },
  amber: {
    pill: "bg-amber-500 text-white",
    pillIdle: "bg-amber-50 text-amber-800 hover:bg-amber-100",
    border: "border-amber-200",
    icon: "bg-amber-50 text-amber-700 border-amber-100",
    badge: "bg-amber-50 text-amber-800 border-amber-200",
  },
  indigo: {
    pill: "bg-indigo-600 text-white",
    pillIdle: "bg-indigo-50 text-indigo-700 hover:bg-indigo-100",
    border: "border-indigo-200",
    icon: "bg-indigo-50 text-indigo-600 border-indigo-100",
    badge: "bg-indigo-50 text-indigo-700 border-indigo-200",
  },
};

const GRADES = [5, 6, 7, 8, 9, 10];

function filterSyllabusClient(rawData, { subjectCode, grade, search }) {
  if (!rawData) return null;
  const term = (search || "").trim().toLowerCase();
  const subjects = [];
  let totalTopics = 0;
  let totalConcepts = 0;

  for (const subj of rawData.subjects || []) {
    if (subjectCode && subj.code !== subjectCode) continue;
    const subjMatch =
      !term ||
      subj.name.toLowerCase().includes(term) ||
      subj.description.toLowerCase().includes(term) ||
      subj.code.toLowerCase().includes(term);

    const topics = [];
    let subjQ = 0;
    let subjPdf = 0;

    for (const topic of subj.topics || []) {
      const topicMatch =
        subjMatch ||
        topic.name.toLowerCase().includes(term) ||
        topic.description.toLowerCase().includes(term);

      const concepts = [];
      let topicQ = 0;
      let topicPdf = 0;

      for (const concept of topic.concepts || []) {
        const conceptMatch =
          topicMatch ||
          concept.name.toLowerCase().includes(term) ||
          concept.description.toLowerCase().includes(term) ||
          concept.code.toLowerCase().includes(term);
        if (!conceptMatch) continue;

        const gradeCount = grade ? Number(concept.grade_counts?.[String(grade)] || 0) : concept.questions_count;
        if (grade && gradeCount === 0) continue;

        topicQ += grade ? gradeCount : concept.questions_count;
        topicPdf += concept.pdf_questions_count || 0;
        concepts.push({
          ...concept,
          display_questions_count: grade ? gradeCount : concept.questions_count,
        });
      }

      if (concepts.length === 0) continue;
      totalTopics += 1;
      totalConcepts += concepts.length;
      subjQ += topicQ;
      subjPdf += topicPdf;
      topics.push({
        ...topic,
        display_questions_count: topicQ,
        concepts,
      });
    }

    if ((term || grade) && topics.length === 0) continue;
    subjects.push({
      ...subj,
      display_questions_count: subjQ,
      topics,
    });
  }

  return {
    summary: {
      ...rawData.summary,
      visible_subjects_count: subjects.length,
      visible_topics_count: totalTopics,
      visible_concepts_count: totalConcepts,
    },
    subjects,
  };
}

function PublicShell({ children }) {
  return (
    <div className="min-h-screen bg-slate-50 flex flex-col">
      <header className="sticky top-0 z-30 border-b border-slate-200 bg-white">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-gradient-to-br from-blue-600 to-violet-600 text-white shadow-sm">
              <Brain className="h-5 w-5" />
            </div>
            <div>
              <p className="text-sm font-bold leading-tight text-slate-900">PS-4</p>
              <p className="text-[11px] font-medium leading-tight text-slate-500">
                Intelligent Learning
              </p>
            </div>
          </Link>
          <div className="flex items-center gap-2.5">
            <Link to="/syllabus" className="hidden sm:inline-flex items-center gap-1.5 rounded-lg bg-blue-50 px-3 py-2 text-sm font-semibold text-blue-700">
              <GraduationCap className="h-4 w-4" />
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
      <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8">{children}</main>
      <footer className="border-t border-slate-200 bg-white py-4">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-2 px-4 text-xs text-slate-500 sm:px-6 lg:px-8">
          <span>PS-4 Intelligent Learning System · Grades 5–10 Curriculum</span>
          <span>Powered by Supabase PostgreSQL &amp; Supabase Auth</span>
        </div>
      </footer>
    </div>
  );
}

export default function SyllabusPage() {
  const { user } = useAuth();
  const navigate = useNavigate();

  const [rawData, setRawData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [dataSource, setDataSource] = useState("api");

  const [selectedSubject, setSelectedSubject] = useState("");
  const [selectedGrade, setSelectedGrade] = useState(null);
  const [search, setSearch] = useState("");
  const [collapsedTopics, setCollapsedTopics] = useState({});
  const [startingSubjectId, setStartingSubjectId] = useState(null);

  const loadSyllabus = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const res = await syllabusAPI.get();
      setRawData(res);
      setDataSource("api");
    } catch (apiErr) {
      // Fall back to read-only aggregate RPC directly from Supabase if backend API is unavailable
      if (supabase) {
        const { data: rpcData, error: rpcErr } = await supabase.rpc("get_syllabus_overview");
        if (!rpcErr && rpcData) {
          setRawData(rpcData);
          setDataSource("supabase");
          setLoading(false);
          return;
        }
      }
      setError(extractErrorMessage(apiErr, "Unable to load syllabus right now."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadSyllabus();
  }, [loadSyllabus, user?.id]);

  const filtered = useMemo(
    () =>
      filterSyllabusClient(rawData, {
        subjectCode: selectedSubject,
        grade: selectedGrade,
        search,
      }),
    [rawData, selectedSubject, selectedGrade, search]
  );

  const toggleTopic = (topicId) => {
    setCollapsedTopics((prev) => ({ ...prev, [topicId]: !prev[topicId] }));
  };

  const handleStartPractice = async (subject) => {
    if (!user) {
      navigate("/login");
      return;
    }
    if (user.role !== "student") {
      navigate("/teacher/questions");
      return;
    }
    setStartingSubjectId(subject.id);
    setError("");
    try {
      const session = await studentAPI.startAssessment({
        subject_id: subject.id,
        mode: "adaptive",
        max_questions: Math.min(12, Math.max(6, subject.questions_count || 6)),
      });
      navigate(`/student/assessment/${session.id}`);
    } catch (err) {
      setError(extractErrorMessage(err, `Could not start ${subject.name} assessment.`));
    } finally {
      setStartingSubjectId(null);
    }
  };

  const content = (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <span className="inline-flex items-center gap-1.5 rounded-full border border-blue-200 bg-blue-50 px-3 py-1 text-xs font-semibold text-blue-700 mb-2">
            <GraduationCap className="h-3.5 w-3.5" />
            Grades 5–10 Curriculum · All 5 Subjects
          </span>
          <h1 className="text-2xl font-bold text-slate-900 sm:text-3xl">Course Syllabus</h1>
          <p className="mt-1 max-w-2xl text-sm text-slate-600">
            Explore every topic, concept, misconception indicator, and verified MCQ bank across
            Mathematics, Science, English, Social Studies, and Computer Science.
          </p>
        </div>

        {!user && (
          <Link to="/register" className="btn-primary">
            Start Adaptive Practice
            <ArrowRight className="h-4 w-4" />
          </Link>
        )}
      </div>

      <ErrorAlert message={error} onDismiss={() => setError("")} />

      {loading ? (
        <Spinner label="Loading Grades 5–10 syllabus..." />
      ) : rawData && filtered ? (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard
              label="Subjects"
              value={rawData.summary.subjects_count}
              subtitle="Independent BKT mastery"
              accent="blue"
              icon={BookOpen}
            />
            <StatCard
              label="Topics & Concepts"
              value={`${rawData.summary.topics_count} / ${rawData.summary.concepts_count}`}
              subtitle="Structured learning units"
              accent="purple"
              icon={Layers}
            />
            <StatCard
              label="Verified MCQs"
              value={rawData.summary.total_approved_questions}
              subtitle={`${rawData.summary.total_pdf_questions} from Grades 5–10 PDFs`}
              accent="emerald"
              icon={FileText}
            />
            <StatCard
              label="Grade Coverage"
              value="5 – 10"
              subtitle={
                rawData.summary.personalized
                  ? "Showing your live mastery"
                  : dataSource === "supabase"
                  ? "Live from Supabase"
                  : "Sign in to track mastery"
              }
              accent="amber"
              icon={Sparkles}
            />
          </div>

          {/* Search & Filters */}
          <div className="card p-4 space-y-4">
            <div className="flex flex-wrap items-center gap-3">
              <div className="relative flex-1 min-w-[220px]">
                <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
                <input
                  type="text"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Search topics or concepts (e.g., Algebra, Binary, Grammar, Monsoon)..."
                  className="input-field pl-9"
                />
              </div>

              {(selectedSubject || selectedGrade || search) && (
                <button
                  type="button"
                  onClick={() => {
                    setSelectedSubject("");
                    setSelectedGrade(null);
                    setSearch("");
                  }}
                  className="btn-secondary py-2 text-xs"
                >
                  Clear filters
                </button>
              )}
            </div>

            {/* Subject Pills */}
            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                onClick={() => setSelectedSubject("")}
                className={`rounded-full px-3.5 py-1.5 text-xs font-semibold transition ${
                  selectedSubject === ""
                    ? "bg-slate-900 text-white"
                    : "bg-slate-100 text-slate-700 hover:bg-slate-200"
                }`}
              >
                All Subjects ({rawData.subjects.length})
              </button>
              {rawData.subjects.map((subj) => {
                const theme = ACCENT_THEMES[subj.accent_color] || ACCENT_THEMES.blue;
                const active = selectedSubject === subj.code;
                return (
                  <button
                    key={subj.code}
                    type="button"
                    onClick={() => setSelectedSubject(active ? "" : subj.code)}
                    className={`rounded-full px-3.5 py-1.5 text-xs font-semibold transition ${
                      active ? theme.pill : theme.pillIdle
                    }`}
                  >
                    {subj.name} ({subj.questions_count})
                  </button>
                );
              })}
            </div>

            {/* Grade Filter Pills */}
            <div className="flex flex-wrap items-center gap-2 border-t border-slate-100 pt-3">
              <span className="text-xs font-semibold text-slate-500 mr-1">Grade:</span>
              <button
                type="button"
                onClick={() => setSelectedGrade(null)}
                className={`rounded-md px-2.5 py-1 text-xs font-semibold transition ${
                  selectedGrade === null
                    ? "bg-blue-600 text-white"
                    : "bg-slate-100 text-slate-600 hover:bg-slate-200"
                }`}
              >
                All Grades
              </button>
              {GRADES.map((g) => (
                <button
                  key={g}
                  type="button"
                  onClick={() => setSelectedGrade(selectedGrade === g ? null : g)}
                  className={`rounded-md px-2.5 py-1 text-xs font-semibold transition ${
                    selectedGrade === g
                      ? "bg-blue-600 text-white"
                      : "bg-slate-100 text-slate-600 hover:bg-slate-200"
                  }`}
                >
                  Grade {g}
                  {rawData.summary.grade_counts?.[String(g)]
                    ? ` (${rawData.summary.grade_counts[String(g)]})`
                    : ""}
                </button>
              ))}
            </div>
          </div>

          {/* Subject Sections */}
          {filtered.subjects.length === 0 ? (
            <div className="card p-10 text-center space-y-2">
              <p className="text-base font-semibold text-slate-800">No matching syllabus items</p>
              <p className="text-sm text-slate-500">
                Try clearing your search query or switching grade/subject filters.
              </p>
            </div>
          ) : (
            <div className="space-y-6">
              {filtered.subjects.map((subj) => {
                const Icon = SUBJECT_ICONS[subj.code] || BookOpen;
                const theme = ACCENT_THEMES[subj.accent_color] || ACCENT_THEMES.blue;
                const isStarting = startingSubjectId === subj.id;

                return (
                  <section key={subj.id} className={`card overflow-hidden border ${theme.border}`}>
                    <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-100 bg-white p-5">
                      <div className="flex items-start gap-3.5">
                        <div className={`rounded-xl border p-2.5 ${theme.icon}`}>
                          <Icon className="h-6 w-6" />
                        </div>
                        <div>
                          <div className="flex flex-wrap items-center gap-2">
                            <h2 className="text-lg font-bold text-slate-900">{subj.name}</h2>
                            <span className={`rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${theme.badge}`}>
                              {subj.topics.length} topics · {subj.display_questions_count} Qs
                            </span>
                            {subj.pdf_questions_count > 0 && (
                              <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-medium text-slate-600">
                                {subj.pdf_questions_count} PDF Bank Qs
                              </span>
                            )}
                          </div>
                          <p className="mt-1 text-sm text-slate-600">{subj.description}</p>
                        </div>
                      </div>

                      <div className="flex flex-wrap items-center gap-2">
                        {subj.average_mastery !== null && subj.average_mastery !== undefined && (
                          <div className="mr-2 text-right">
                            <p className="text-[11px] font-medium text-slate-500">Your Mastery</p>
                            <p className="text-base font-bold text-blue-700">
                              {Math.round(subj.average_mastery * 100)}%
                            </p>
                          </div>
                        )}
                        <button
                          type="button"
                          onClick={() => handleStartPractice(subj)}
                          disabled={isStarting}
                          className="btn-primary py-2 text-xs"
                        >
                          <Play className="h-3.5 w-3.5" />
                          {!user
                            ? "Sign in to Practice"
                            : user.role === "teacher"
                            ? "Manage Questions"
                            : isStarting
                            ? "Starting..."
                            : "Start Adaptive Quiz"}
                        </button>
                      </div>
                    </div>

                    <div className="divide-y divide-slate-100 bg-slate-50/40">
                      {subj.topics.map((topic) => {
                        const collapsed = Boolean(collapsedTopics[topic.id]);
                        return (
                          <div key={topic.id} className="p-4 sm:p-5">
                            <button
                              type="button"
                              onClick={() => toggleTopic(topic.id)}
                              className="flex w-full items-center justify-between gap-3 text-left"
                            >
                              <div className="flex items-start gap-2">
                                {collapsed ? (
                                  <ChevronRight className="mt-0.5 h-4 w-4 shrink-0 text-slate-400" />
                                ) : (
                                  <ChevronDown className="mt-0.5 h-4 w-4 shrink-0 text-slate-500" />
                                )}
                                <div>
                                  <h3 className="text-sm font-bold text-slate-900">{topic.name}</h3>
                                  <p className="text-xs text-slate-500">{topic.description}</p>
                                </div>
                              </div>
                              <div className="flex items-center gap-2 shrink-0">
                                {topic.average_mastery !== null &&
                                  topic.average_mastery !== undefined && (
                                    <span className="rounded-full bg-blue-50 px-2.5 py-0.5 text-xs font-bold text-blue-700">
                                      {Math.round(topic.average_mastery * 100)}%
                                    </span>
                                  )}
                                <span className="rounded-full bg-white border border-slate-200 px-2.5 py-0.5 text-[11px] font-semibold text-slate-600">
                                  {topic.concepts.length} concept{topic.concepts.length === 1 ? "" : "s"} ·{" "}
                                  {topic.display_questions_count} Qs
                                </span>
                              </div>
                            </button>

                            {!collapsed && (
                              <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3 pl-6">
                                {topic.concepts.map((c) => (
                                  <div
                                    key={c.id}
                                    className="rounded-lg border border-slate-200 bg-white p-4 space-y-2.5 shadow-sm"
                                  >
                                    <div className="flex items-start justify-between gap-2">
                                      <h4 className="text-sm font-bold text-slate-900">{c.name}</h4>
                                      <span className="shrink-0 rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-semibold text-slate-600">
                                        {c.display_questions_count} Qs
                                      </span>
                                    </div>
                                    <p className="text-xs leading-relaxed text-slate-600">
                                      {c.description}
                                    </p>

                                    <div className="flex flex-wrap gap-1">
                                      {(c.grades || []).map((gr) => (
                                        <span
                                          key={gr}
                                          className={`rounded px-1.5 py-0.5 text-[10px] font-semibold ${
                                            selectedGrade === gr
                                              ? "bg-blue-600 text-white"
                                              : "bg-slate-100 text-slate-600"
                                          }`}
                                        >
                                          G{gr}
                                        </span>
                                      ))}
                                      <span className="rounded bg-violet-50 px-1.5 py-0.5 text-[10px] font-semibold text-violet-700">
                                        {c.misconceptions_count} misconceptions
                                      </span>
                                    </div>

                                    {c.mastery_probability !== null &&
                                      c.mastery_probability !== undefined && (
                                        <div className="pt-1 border-t border-slate-100">
                                          <MasteryBar
                                            name="Mastery"
                                            probability={c.mastery_probability}
                                            level={c.mastery_level}
                                            attempts={c.attempts_count}
                                          />
                                        </div>
                                      )}
                                  </div>
                                ))}
                              </div>
                            )}
                          </div>
                        );
                      })}
                    </div>
                  </section>
                );
              })}
            </div>
          )}
        </>
      ) : null}
    </div>
  );

  return user ? <Layout>{content}</Layout> : <PublicShell>{content}</PublicShell>;
}
