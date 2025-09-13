// Get all feedback for the user
export const getAllFeedback = async (token: string) =>
  request("/api/feedback/user/all", { headers: { Authorization: `Bearer ${token}` } });
// utils/api.ts
const BASE_URL = "REMOVED_FOR_PROJECT_SUBMISSION"; // FastAPI backend URL

// Generic request helper
async function request(endpoint: string, options: RequestInit = {}) {
  try {
    const res = await fetch(`${BASE_URL}${endpoint}`, {
      headers: {
        "Content-Type": "application/json",
        ...(options.headers || {}),
      },
      ...options,
    });

    if (!res.ok) {
      let errorText = await res.text();
      let errorData;
      try {
        errorData = JSON.parse(errorText);
      } catch {
        errorData = { message: errorText };
      }
      console.error("API Error Response:", {
        url: `${BASE_URL}${endpoint}`,
        status: res.status,
        statusText: res.statusText,
        errorData,
        token: options.headers && (options.headers as any)["Authorization"],
      });
      throw new Error(errorData.message || `API request failed: ${res.status} ${res.statusText}`);
    }

    return res.json();
  } catch (error) {
    console.error("API Error (network or parsing):", error);
    throw error;
  }
}

/* -------------------- Authentication & Users -------------------- */

// Register a new user with location
export const registerUser = async (data: { 
  name: string; 
  email: string; 
  password: string; 
  location: {
    latitude: number;
    longitude: number;
    city: string;
    country: string;
  }
}) =>
  request("/api/auth/register", { method: "POST", body: JSON.stringify(data) });

// Login
export const loginUser = async (data: { email: string; password: string }) =>
  request("/api/auth/login", { method: "POST", body: JSON.stringify(data) });

// Get user profile
export const getProfile = async (token: string) =>
  request("/api/users/profile", {
    method: "GET",
    headers: { Authorization: `Bearer ${token}` },
  });

// Update user profile
export const updateProfile = async (token: string, data: any) =>
  request("/api/users/profile", {
    method: "PUT",
    headers: { Authorization: `Bearer ${token}` },
    body: JSON.stringify(data),
  });

// Get nearby users
export const getNearbyUsers = async (token: string) =>
  request("/api/users/nearby", { headers: { Authorization: `Bearer ${token}` } });

/* -------------------- Prompts -------------------- */

// Get available prompts
export const getPrompts = async (token?: string, query?: string) =>
  request(`/api/prompts/${query ? `?${query}` : ""}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : undefined,
  });

// Get specific prompt
export const getPromptById = async (id: string, token?: string) =>
  request(`/api/prompts/${id}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : undefined,
  });

// Create new prompt
export const createPrompt = async (token: string, data: any) =>
  request("/api/prompts/", {
    method: "POST",
    headers: { Authorization: `Bearer ${token}` },
    body: JSON.stringify(data),
  });

/* -------------------- Videos -------------------- */

// Upload video for prompt
export const uploadVideo = async (token: string, formData: FormData) =>
  request("/api/videos/upload", {
    method: "POST",
    headers: { Authorization: `Bearer ${token}` }, // fetch automatically sets multipart headers
    body: formData,
  });

// Get user's own videos
export const getMyVideos = async (token: string) =>
  request("/api/videos/my-videos", { headers: { Authorization: `Bearer ${token}` } });

// Get nearby videos for a prompt
export const getNearbyVideos = async (token: string, promptId: string) =>
  request(`/api/videos/nearby/${promptId}`, { headers: { Authorization: `Bearer ${token}` } });

// Get specific video details
export const getVideoById = async (token: string, videoId: string) =>
  request(`/api/videos/${videoId}`, { headers: { Authorization: `Bearer ${token}` } });

// Get random videos for feed
export const getRandomVideos = async (token: string, limit: number = 3, processed_only: boolean = false) =>
  request(`/api/videos/random?limit=${limit}&processed_only=${processed_only}`, { headers: { Authorization: `Bearer ${token}` } });

/* -------------------- AI Feedback -------------------- */

// Get AI analysis for a video
export const getFeedback = async (token: string, videoId: string) =>
  request(`/api/feedback/${videoId}`, { headers: { Authorization: `Bearer ${token}` } });

// Trigger AI analysis manually
export const generateFeedback = async (token: string, videoId: string) =>
  request("/api/feedback/generate", {
    method: "POST",
    headers: { Authorization: `Bearer ${token}` },
    body: JSON.stringify({ video_id: videoId }),
  });

// Get user's feedback summary
export const getFeedbackSummary = async (token: string) =>
  request("/api/feedback/user/summary", { headers: { Authorization: `Bearer ${token}` } });

/* -------------------- Social Features -------------------- */

// Local leaderboard
export const getLeaderboard = async (token: string) =>
  request("/api/social/leaderboard", { headers: { Authorization: `Bearer ${token}` } });

// Nearby activity feed
export const getActivityFeed = async (token: string) =>
  request("/api/social/activity-feed", { headers: { Authorization: `Bearer ${token}` } });

// Social stats
export const getSocialStats = async (token: string) =>
  request("/api/social/stats", { headers: { Authorization: `Bearer ${token}` } });


/* -------------------- Recording Status -------------------- */

export const getRecordingStatus = async (token: string) =>
    request("/api/users/recording-status", { headers: { Authorization: `Bearer ${token}` } });
