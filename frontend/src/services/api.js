import axios from "axios";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "/api/v1";
const TOKEN_KEY = "ps4_access_token";

export const tokenStorage = {
  get: () => {
    try {
      return window.localStorage.getItem(TOKEN_KEY);
    } catch {
      return null;
    }
  },
  set: (token) => {
    try {
      if (token) window.localStorage.setItem(TOKEN_KEY, token);
      else window.localStorage.removeItem(TOKEN_KEY);
    } catch {
      // Ignore storage errors (private mode, etc.)
    }
  },
  clear: () => {
    try {
      window.localStorage.removeItem(TOKEN_KEY);
    } catch {
      // Ignore
    }
  },
};

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    "Content-Type": "application/json",
  },
});

api.interceptors.request.use((config) => {
  const token = tokenStorage.get();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export function extractErrorMessage(err, fallback = "Something went wrong. Please try again.") {
  if (err?.response?.data?.detail) {
    const detail = err.response.data.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) return detail.map((d) => d.msg).join(", ");
  }
  if (err?.message === "Network Error") {
    return "Cannot reach the backend API server. Verify FastAPI is running and configured.";
  }
  if (err?.message) return err.message;
  return fallback;
}

export const authAPI = {
  login: (payload) => api.post("/auth/login", payload).then((r) => r.data),
  register: (payload) => api.post("/auth/register", payload).then((r) => r.data),
  me: () => api.get("/auth/me").then((r) => r.data),
  updateMe: (payload) => api.patch("/auth/me", payload).then((r) => r.data),
};

export const syllabusAPI = {
  get: (params = {}) => api.get("/syllabus", { params }).then((r) => r.data),
};

export const studentAPI = {
  dashboard: () => api.get("/student/dashboard").then((r) => r.data),
  subjectDetail: (subjectId) => api.get(`/student/subjects/${subjectId}`).then((r) => r.data),
  startAssessment: (payload = { mode: "adaptive", max_questions: 12 }) =>
    api.post("/student/assessments/start", payload).then((r) => r.data),
  getAssessment: (sessionId) => api.get(`/student/assessments/${sessionId}`).then((r) => r.data),
  submitAnswer: (sessionId, payload) =>
    api.post(`/student/assessments/${sessionId}/answer`, payload).then((r) => r.data),
  getSummary: (sessionId) => api.get(`/student/assessments/${sessionId}/summary`).then((r) => r.data),
};

export const subjectsAPI = {
  list: () => api.get("/subjects").then((r) => r.data),
};

export const teacherAPI = {
  overview: () => api.get("/teacher/overview").then((r) => r.data),
  studentDetail: (studentId) => api.get(`/teacher/students/${studentId}`).then((r) => r.data),
  allStudentReports: () => api.get("/teacher/reports/students").then((r) => r.data),
  questions: (params = {}) => api.get("/teacher/questions", { params }).then((r) => r.data),
  reviewQuestion: (questionId, payload) =>
    api.patch(`/teacher/questions/${questionId}/review`, payload).then((r) => r.data),
  generateQuestions: (payload) =>
    api.post("/teacher/questions/generate", payload, { timeout: 90000 }).then((r) => r.data),
  cycles: () => api.get("/teacher/cycles").then((r) => r.data),
  runSimulation: (payload) => api.post("/evaluation/simulate", payload).then((r) => r.data),
};

export default api;
