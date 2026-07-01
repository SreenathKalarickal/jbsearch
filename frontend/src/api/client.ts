import axios from "axios";

const api = axios.create({ baseURL: "http://localhost:8000" });

export interface ResumeProfile {
  name: string;
  email: string;
  phone: string;
  skills: string[];
  experience: { company: string; role: string; start_date: string; end_date: string | null; responsibilities: string[] }[];
  education: { institution: string; degree: string; field: string; year: number | null }[];
  certifications: string[];
  target_roles: string[];
  experience_years: number;
}

export interface JobListing {
  title: string;
  company: string;
  location: string;
  url: string;
  portal: "naukri" | "linkedin" | "workday";
  match_score: number;
  required_experience: string;
  description: string;
}

export interface AppliedJob {
  company: string;
  role: string;
  portal: string;
  applied_date: string;
  status: string;
  job_url: string;
}

export interface WorkdayStatusEvent {
  step: string;
  message: string;
}

export const analyseResume = async (file: File): Promise<{ profile: ResumeProfile; resume_path: string }> => {
  const form = new FormData();
  form.append("file", file);
  const { data } = await api.post("/api/resume/analyse", form, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return data;
};

export const searchJobs = async (linkedin: boolean, naukri: boolean): Promise<JobListing[]> => {
  const { data } = await api.post("/api/jobs/search", { linkedin, naukri });
  return data.jobs;
};

export const applyJobs = async (job_urls: string[]): Promise<{ applied: number }> => {
  const { data } = await api.post("/api/jobs/apply", { job_urls });
  return data;
};

export const applyWorkday = async (
  job_url: string,
  username: string,
  password: string
): Promise<{ success: boolean; log: WorkdayStatusEvent[]; filled_fields: Record<string, string>; needs_review: boolean }> => {
  const { data } = await api.post("/api/workday/apply", { job_url, username, password });
  return data;
};

export const getTracker = async (): Promise<AppliedJob[]> => {
  const { data } = await api.get("/api/tracker");
  return data;
};
