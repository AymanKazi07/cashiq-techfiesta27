import axios from "axios";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api";

export const api = axios.create({
  baseURL: API_BASE,
  headers: { "Content-Type": "application/json" },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("cashiq_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401 && !window.location.pathname.startsWith("/login")) {
      localStorage.removeItem("cashiq_token");
    }
    return Promise.reject(err);
  }
);

export const publicApi = {
  submitFeedback: (payload: {
    type: "feedback" | "error";
    name: string;
    email: string;
    message: string;
  }) => api.post<{ status: string; message: string }>("/public/feedback", payload),

  submitContact: (payload: {
    name: string;
    contact_number: string;
    email: string;
    inquiry_type: string;
    message: string;
  }) => api.post<{ status: string; message: string }>("/public/contact", payload),
};
