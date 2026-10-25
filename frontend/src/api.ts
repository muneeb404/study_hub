import axios, { AxiosError, type InternalAxiosRequestConfig } from "axios";
import type {
  Assignment,
  Course,
  Dashboard,
  Enrollment,
  Lesson,
  Submission,
  User,
} from "./types";

const accessKey = "studyhub_access";
const refreshKey = "studyhub_refresh";

export const tokenStore = {
  get access() {
    return sessionStorage.getItem(accessKey);
  },
  get refresh() {
    return sessionStorage.getItem(refreshKey);
  },
  set(access: string, refresh: string) {
    sessionStorage.setItem(accessKey, access);
    sessionStorage.setItem(refreshKey, refresh);
  },
  clear() {
    sessionStorage.removeItem(accessKey);
    sessionStorage.removeItem(refreshKey);
  },
};

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "/api",
  headers: { "Content-Type": "application/json" },
});

let refreshing: Promise<string | null> | null = null;
let onAuthLost: (() => void) | null = null;
export const setAuthLostHandler = (handler: () => void) => {
  onAuthLost = handler;
};

api.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = tokenStore.access;
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const original = error.config as
      | (InternalAxiosRequestConfig & { _retry?: boolean })
      | undefined;
    if (
      error.response?.status !== 401 ||
      !original ||
      original._retry ||
      !tokenStore.refresh ||
      original.url?.includes("/token/refresh/")
    ) {
      return Promise.reject(error);
    }
    original._retry = true;
    refreshing ??= api
      .post<{ access: string }>("/auth/token/refresh/", {
        refresh: tokenStore.refresh,
      })
      .then(({ data }) => {
        sessionStorage.setItem(accessKey, data.access);
        return data.access;
      })
      .catch(() => null)
      .finally(() => {
        refreshing = null;
      });
    const access = await refreshing;
    if (!access) {
      tokenStore.clear();
      onAuthLost?.();
      return Promise.reject(error);
    }
    original.headers.Authorization = `Bearer ${access}`;
    return api(original);
  },
);

export const errorMessage = (
  error: unknown,
  fallback = "Something went wrong. Please try again.",
) => {
  if (axios.isAxiosError(error)) {
    const data = error.response?.data as Record<string, unknown> | undefined;
    if (typeof data?.detail === "string") return data.detail;
    if (data) {
      const first = Object.values(data)
        .flat(2)
        .find((value) => typeof value === "string");
      if (typeof first === "string") return first;
    }
    if (error.message === "Network Error")
      return "Unable to reach the StudyHub server.";
  }
  return fallback;
};

const list = <T>(data: T[] | { results: T[] }) =>
  Array.isArray(data) ? data : data.results;
export const authApi = {
  login: (payload: { username: string; password: string }) =>
    api.post<{ access: string; refresh: string }>("/auth/login/", payload),
  register: (payload: { username: string; email: string; password: string }) =>
    api.post<User>("/auth/register/", payload),
  me: () => api.get<User>("/auth/me/"),
  logout: (refresh: string) => api.post("/auth/logout/", { refresh }),
  users: () =>
    api
      .get<User[] | { results: User[] }>("/auth/users/")
      .then((r) => list(r.data)),
  updateUser: (
    id: number,
    data: Partial<Omit<User, "role">> & { role?: User["role"] },
  ) => api.patch<User>(`/auth/users/${id}/`, data),
  deleteUser: (id: number) => api.delete(`/auth/users/${id}/`),
};
export const courseApi = {
  list: () =>
    api
      .get<Course[] | { results: Course[] }>("/courses/")
      .then((r) => list(r.data)),
  get: (id: number) => api.get<Course>(`/courses/${id}/`),
  create: (
    data: Pick<Course, "title" | "description" | "category" | "is_available">,
  ) => api.post<Course>("/courses/", data),
  update: (
    id: number,
    data: Partial<
      Pick<Course, "title" | "description" | "category" | "is_available">
    >,
  ) => api.patch<Course>(`/courses/${id}/`, data),
  delete: (id: number) => api.delete(`/courses/${id}/`),
};
export const enrollmentApi = {
  list: () =>
    api
      .get<Enrollment[] | { results: Enrollment[] }>("/enrollments/")
      .then((r) => list(r.data)),
  create: (course: number) => api.post<Enrollment>("/enrollments/", { course }),
  delete: (id: number) => api.delete(`/enrollments/${id}/`),
};
export const lessonApi = {
  list: () =>
    api
      .get<Lesson[] | { results: Lesson[] }>("/lessons/")
      .then((r) => list(r.data)),
  create: (data: Pick<Lesson, "course" | "title" | "description">) =>
    api.post<Lesson>("/lessons/", data),
  update: (
    id: number,
    data: Partial<Pick<Lesson, "title" | "description" | "course">>,
  ) => api.patch<Lesson>(`/lessons/${id}/`, data),
  delete: (id: number) => api.delete(`/lessons/${id}/`),
};
export const assignmentApi = {
  list: () =>
    api
      .get<Assignment[] | { results: Assignment[] }>("/assignments/")
      .then((r) => list(r.data)),
  create: (data: Omit<Assignment, "id" | "course" | "created_at">) =>
    api.post<Assignment>("/assignments/", data),
  update: (
    id: number,
    data: Partial<
      Pick<
        Assignment,
        "lesson" | "title" | "description" | "instructions" | "deadline"
      >
    >,
  ) => api.patch<Assignment>(`/assignments/${id}/`, data),
  delete: (id: number) => api.delete(`/assignments/${id}/`),
};
export const submissionApi = {
  list: () =>
    api
      .get<Submission[] | { results: Submission[] }>("/submissions/")
      .then((r) => list(r.data)),
  create: (data: Pick<Submission, "assignment" | "submitted_text">) =>
    api.post<Submission>("/submissions/", data),
  update: (
    id: number,
    data: Partial<Pick<Submission, "submitted_text" | "grade" | "feedback">>,
  ) => api.patch<Submission>(`/submissions/${id}/`, data),
};
export const dashboardApi = {
  get: () => api.get<Dashboard>("/dashboard/").then((r) => r.data),
};
