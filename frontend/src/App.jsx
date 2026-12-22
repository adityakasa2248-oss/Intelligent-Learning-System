import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import ProtectedRoute from "./components/ProtectedRoute";
import { AuthProvider } from "./hooks/useAuth";
import AllStudentReportsPage from "./pages/AllStudentReportsPage";
import AssessmentPage from "./pages/AssessmentPage";
import AssessmentSummaryPage from "./pages/AssessmentSummaryPage";
import EvaluationPage from "./pages/EvaluationPage";
import LandingPage from "./pages/LandingPage";
import LoginPage from "./pages/LoginPage";
import RegisterPage from "./pages/RegisterPage";
import StudentDashboard from "./pages/StudentDashboard";
import StudentDetailPage from "./pages/StudentDetailPage";
import StudentProfilePage from "./pages/StudentProfilePage";
import StudentSubjectPage from "./pages/StudentSubjectPage";
import SyllabusPage from "./pages/SyllabusPage";
import TeacherDashboard from "./pages/TeacherDashboard";
import TeacherQuestionsPage from "./pages/TeacherQuestionsPage";

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/syllabus" element={<SyllabusPage />} />

          {/* Student routes */}
          <Route
            path="/student"
            element={
              <ProtectedRoute role="student">
                <Layout>
                  <StudentDashboard />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/student/profile"
            element={
              <ProtectedRoute role="student">
                <Layout>
                  <StudentProfilePage />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/student/subjects/:subjectId"
            element={
              <ProtectedRoute role="student">
                <Layout>
                  <StudentSubjectPage />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/student/assessment/:sessionId"
            element={
              <ProtectedRoute role="student">
                <Layout>
                  <AssessmentPage />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/student/assessments/:sessionId/summary"
            element={
              <ProtectedRoute>
                <Layout>
                  <AssessmentSummaryPage />
                </Layout>
              </ProtectedRoute>
            }
          />

          {/* Teacher routes */}
          <Route
            path="/teacher"
            element={
              <ProtectedRoute role="teacher">
                <Layout>
                  <TeacherDashboard />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/teacher/questions"
            element={
              <ProtectedRoute role="teacher">
                <Layout>
                  <TeacherQuestionsPage />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/teacher/reports"
            element={
              <ProtectedRoute role="teacher">
                <Layout>
                  <AllStudentReportsPage />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/teacher/students/:studentId"
            element={
              <ProtectedRoute role="teacher">
                <Layout>
                  <StudentDetailPage />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/teacher/evaluation"
            element={
              <ProtectedRoute role="teacher">
                <Layout>
                  <EvaluationPage />
                </Layout>
              </ProtectedRoute>
            }
          />

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
