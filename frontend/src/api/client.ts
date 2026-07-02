import axios from "axios";

const api = axios.create({
  baseURL: "/api",
  headers: {
    "Content-Type": "application/json",
  },
});

// Response interceptor for error handling
api.interceptors.response.use(
  (response) => response,
  (error) => {
    const detail = error.response?.data?.detail;
    if (detail) {
      const message = typeof detail === "string" ? detail : JSON.stringify(detail);
      console.error("API Error:", message);
    }
    return Promise.reject(error);
  }
);

export default api;
