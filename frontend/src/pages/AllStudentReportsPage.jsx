import { ArrowLeft, Download, FileSpreadsheet, Printer } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import ErrorAlert from "../components/ErrorAlert";
import Spinner from "../components/Spinner";
import StudentFullReportCard from "../components/StudentFullReportCard";
import { extractErrorMessage, teacherAPI } from "../services/api";

function downloadBlob(content, filename, mimeType) {
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

function escapeCSV(value) {
  if (value === null || value === undefined) return "";
  const str = String(value);
  if (/[",\n]/.test(str)) return `"${str.replace(/"/g, '""')}"`;
  return str;
}

export default function AllStudentReportsPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [filterQuery, setFilterQuery] = useState("");

  const loadReports = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const res = await teacherAPI.allStudentReports();
      setData(res);
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to load full student reports."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadReports();
  }, [loadReports]);

  const handleExportJSON = () => {
    if (!data) return;
    downloadBlob(
      JSON.stringify(data, null, 2),
      `ps4_all_student_reports_${new Date().toISOString().slice(0, 10)}.json`,
      "application/json"
    );
  };

  const handleExportCSV = () => {
    if (!data?.reports) return;
    const headers = [
      "student_code",
      "full_name",
      "grade_level",
      "session_id",
      "step",
      "question_code",
      "concept_name",
      "difficulty",
      "selected_option",
      "is_correct",
      "predicted_p_correct",
      "prediction_hit",
      "bkt_prior",
      "bkt_posterior",
      "bkt_next",
      "p_guess",
      "p_slip",
      "p_transition",
      "current_entropy",
      "expected_posterior_entropy",
      "eig_bits",
      "candidate_count",
      "misconception_code",
      "misconception_name",
      "answered_at",
    ];
    const rows = [headers.join(",")];
    for (const report of data.reports) {
      if (report.full_response_trace.length === 0) {
        rows.push(
          [
            report.student_code,
            report.full_name,
            report.grade_level,
            ...Array(headers.length - 3).fill(""),
          ]
            .map(escapeCSV)
            .join(",")
        );
        continue;
      }
      for (const t of report.full_response_trace) {
        rows.push(
          [
            report.student_code,
            report.full_name,
            report.grade_level,
            t.session_id,
            t.step,
            t.question_code,
            t.concept_name,
            t.difficulty,
            `${t.selected_option_label}:${t.selected_option_text}`,
            t.is_correct,
            t.predicted_p_correct,
            t.prediction_hit,
            t.bkt_prior,
            t.bkt_posterior,
            t.bkt_next,
            t.p_guess,
            t.p_slip,
            t.p_transition,
            t.current_entropy,
            t.expected_posterior_entropy,
            t.eig,
            t.candidate_count,
            t.misconception_code,
            t.misconception_name,
            t.answered_at,
          ]
            .map(escapeCSV)
            .join(",")
        );
      }
    }
    downloadBlob(
      rows.join("\n"),
      `ps4_all_student_reports_${new Date().toISOString().slice(0, 10)}.csv`,
      "text/csv;charset=utf-8;"
    );
  };

  if (loading) return <Spinner label="Generating full diagnostic reports for every student..." />;

  const filteredReports = (data?.reports || []).filter((r) => {
    const q = filterQuery.trim().toLowerCase();
    if (!q) return true;
    return (
      r.full_name.toLowerCase().includes(q) ||
      r.student_code.toLowerCase().includes(q) ||
      (r.email || "").toLowerCase().includes(q) ||
      r.grade_level.toLowerCase().includes(q)
    );
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4 print:hidden">
        <div>
          <Link
            to="/teacher"
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-blue-600 hover:underline mb-1"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Teacher Dashboard
          </Link>
          <h1 className="text-2xl font-bold text-slate-900">
            Full Diagnostic Reports — All Students
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Complete BKT parameters, response predictions, misconception checks, and Expected
            Information Gain (EIG) traces for all {data?.total_students ?? 0} registered student(s).
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button type="button" onClick={handleExportCSV} className="btn-secondary py-2">
            <FileSpreadsheet className="h-4 w-4" />
            Export CSV
          </button>
          <button type="button" onClick={handleExportJSON} className="btn-secondary py-2">
            <Download className="h-4 w-4" />
            Export JSON
          </button>
          <button type="button" onClick={() => window.print()} className="btn-primary py-2">
            <Printer className="h-4 w-4" />
            Print / Save PDF
          </button>
        </div>
      </div>

      <div className="hidden print:block border-b border-slate-300 pb-3 mb-4">
        <h1 className="text-xl font-bold text-slate-900">
          PS-4 Intelligent Learning System — Full Student Diagnostic Reports
        </h1>
        <p className="text-xs text-slate-600">
          Generated: {data?.generated_at ? new Date(data.generated_at).toLocaleString() : ""} ·
          Total students: {data?.total_students ?? 0}
        </p>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError("")} />

      <div className="print:hidden">
        <input
          type="search"
          value={filterQuery}
          onChange={(e) => setFilterQuery(e.target.value)}
          placeholder="Filter students by name, email, code, or grade..."
          className="input-field max-w-md"
        />
      </div>

      {filteredReports.length === 0 ? (
        <div className="card p-8 text-center text-sm text-slate-500">
          No student reports match your filter.
        </div>
      ) : (
        <div className="space-y-6">
          {filteredReports.map((report) => (
            <StudentFullReportCard key={report.student_id} report={report} showHeader />
          ))}
        </div>
      )}
    </div>
  );
}
