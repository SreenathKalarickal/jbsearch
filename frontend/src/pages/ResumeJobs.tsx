import { useState, useRef } from "react";
import { Upload, Search, Send, ChevronDown, ChevronUp, ExternalLink } from "lucide-react";
import {
  analyseResume,
  searchJobs,
  applyJobs,
  type ResumeProfile,
  type JobListing,
} from "../api/client";

const PORTAL_COLORS: Record<string, string> = {
  linkedin: "bg-blue-900 text-blue-300",
  naukri: "bg-orange-900 text-orange-300",
};

export default function ResumeJobs() {
  const fileRef = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [profile, setProfile] = useState<ResumeProfile | null>(null);
  const [profileOpen, setProfileOpen] = useState(false);
  const [analysing, setAnalysing] = useState(false);

  const [useLinkedin, setUseLinkedin] = useState(true);
  const [useNaukri, setUseNaukri] = useState(true);
  const [searching, setSearching] = useState(false);
  const [jobs, setJobs] = useState<JobListing[]>([]);

  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [applying, setApplying] = useState(false);
  const [applyMsg, setApplyMsg] = useState("");

  const [error, setError] = useState("");

  async function handleAnalyse() {
    if (!file) return;
    setError("");
    setAnalysing(true);
    try {
      const { profile } = await analyseResume(file);
      setProfile(profile);
      setProfileOpen(true);
      setJobs([]);
      setSelected(new Set());
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? "Failed to analyse resume.");
    } finally {
      setAnalysing(false);
    }
  }

  async function handleSearch() {
    setError("");
    setSearching(true);
    setJobs([]);
    setSelected(new Set());
    try {
      const results = await searchJobs(useLinkedin, useNaukri);
      setJobs(results);
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? "Job search failed.");
    } finally {
      setSearching(false);
    }
  }

  function toggleJob(url: string) {
    setSelected((prev) => {
      const next = new Set(prev);
      next.has(url) ? next.delete(url) : next.add(url);
      return next;
    });
  }

  async function handleApply() {
    setApplying(true);
    setApplyMsg("");
    try {
      const { applied } = await applyJobs([...selected]);
      setApplyMsg(`Applied to ${applied} job(s) and saved to tracker.`);
      setSelected(new Set());
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? "Apply failed.");
    } finally {
      setApplying(false);
    }
  }

  return (
    <div className="max-w-3xl mx-auto space-y-8">
      <h1 className="text-2xl font-bold text-white">Resume & Job Search</h1>

      {/* --- Upload --- */}
      <section className="bg-gray-900 rounded-xl p-6 space-y-4 border border-gray-800">
        <h2 className="text-lg font-semibold text-gray-200">1. Upload your resume</h2>
        <div
          className="border-2 border-dashed border-gray-700 rounded-lg p-8 text-center cursor-pointer hover:border-blue-500 transition-colors"
          onClick={() => fileRef.current?.click()}
        >
          <Upload className="mx-auto mb-2 text-gray-500" size={32} />
          {file ? (
            <p className="text-sm text-blue-400">{file.name}</p>
          ) : (
            <p className="text-sm text-gray-500">Click to choose a PDF or DOCX file</p>
          )}
          <input
            ref={fileRef}
            type="file"
            accept=".pdf,.docx"
            className="hidden"
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
          />
        </div>
        <button
          onClick={handleAnalyse}
          disabled={!file || analysing}
          className="w-full py-2 bg-blue-600 hover:bg-blue-500 disabled:opacity-50 rounded-lg font-medium transition-colors flex items-center justify-center gap-2"
        >
          {analysing ? "Analysing…" : <><Search size={16} /> Analyse Resume</>}
        </button>
      </section>

      {/* --- Parsed profile --- */}
      {profile && (
        <section className="bg-gray-900 rounded-xl border border-gray-800 overflow-hidden">
          <button
            className="w-full flex items-center justify-between px-6 py-4 text-left hover:bg-gray-800 transition-colors"
            onClick={() => setProfileOpen((o) => !o)}
          >
            <span className="font-semibold text-gray-200">Parsed Resume — {profile.name}</span>
            {profileOpen ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
          </button>
          {profileOpen && (
            <div className="px-6 pb-5 grid grid-cols-2 gap-4 text-sm text-gray-400 border-t border-gray-800 pt-4">
              <div>
                <p><span className="text-gray-300 font-medium">Email:</span> {profile.email}</p>
                <p><span className="text-gray-300 font-medium">Phone:</span> {profile.phone}</p>
                <p><span className="text-gray-300 font-medium">Experience:</span> {profile.experience_years} yrs</p>
              </div>
              <div>
                <p><span className="text-gray-300 font-medium">Target roles:</span> {profile.target_roles.join(", ")}</p>
                <p><span className="text-gray-300 font-medium">Skills:</span> {profile.skills.slice(0, 8).join(", ")}</p>
              </div>
            </div>
          )}
        </section>
      )}

      {/* --- Search --- */}
      {profile && (
        <section className="bg-gray-900 rounded-xl p-6 space-y-4 border border-gray-800">
          <h2 className="text-lg font-semibold text-gray-200">2. Search jobs</h2>
          <div className="flex gap-6">
            <label className="flex items-center gap-2 text-sm text-gray-300 cursor-pointer">
              <input type="checkbox" checked={useLinkedin} onChange={(e) => setUseLinkedin(e.target.checked)} className="accent-blue-500 w-4 h-4" />
              LinkedIn
            </label>
            <label className="flex items-center gap-2 text-sm text-gray-300 cursor-pointer">
              <input type="checkbox" checked={useNaukri} onChange={(e) => setUseNaukri(e.target.checked)} className="accent-blue-500 w-4 h-4" />
              Naukri
            </label>
          </div>
          <button
            onClick={handleSearch}
            disabled={searching || (!useLinkedin && !useNaukri)}
            className="w-full py-2 bg-blue-600 hover:bg-blue-500 disabled:opacity-50 rounded-lg font-medium transition-colors flex items-center justify-center gap-2"
          >
            {searching ? "Searching…" : <><Search size={16} /> Search Jobs</>}
          </button>
        </section>
      )}

      {/* --- Job listings --- */}
      {jobs.length > 0 && (
        <section className="space-y-3">
          <h2 className="text-lg font-semibold text-gray-200">
            3. Select jobs to apply — {jobs.length} found
          </h2>
          {jobs.map((job) => (
            <label
              key={job.url}
              className={`flex items-start gap-4 p-4 rounded-xl border cursor-pointer transition-colors ${
                selected.has(job.url)
                  ? "border-blue-500 bg-blue-950/40"
                  : "border-gray-800 bg-gray-900 hover:border-gray-700"
              }`}
            >
              <input
                type="checkbox"
                checked={selected.has(job.url)}
                onChange={() => toggleJob(job.url)}
                className="mt-1 accent-blue-500 w-4 h-4 shrink-0"
              />
              <div className="flex-1 min-w-0 space-y-1">
                <div className="flex items-center gap-2 flex-wrap">
                  <span className="font-medium text-white">{job.title}</span>
                  <span className="text-gray-400">@ {job.company}</span>
                  <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${PORTAL_COLORS[job.portal] ?? "bg-gray-800 text-gray-300"}`}>
                    {job.portal}
                  </span>
                  <span className="ml-auto text-sm font-bold text-blue-400">{job.match_score}%</span>
                </div>
                <p className="text-sm text-gray-400">{job.location} {job.required_experience && `· ${job.required_experience}`}</p>
              </div>
              <a
                href={job.url}
                target="_blank"
                rel="noreferrer"
                onClick={(e) => e.stopPropagation()}
                className="text-gray-600 hover:text-blue-400 shrink-0"
              >
                <ExternalLink size={16} />
              </a>
            </label>
          ))}

          {selected.size > 0 && (
            <button
              onClick={handleApply}
              disabled={applying}
              className="w-full py-2.5 bg-green-600 hover:bg-green-500 disabled:opacity-50 rounded-lg font-medium transition-colors flex items-center justify-center gap-2"
            >
              {applying ? "Applying…" : <><Send size={16} /> Apply to {selected.size} Selected Job{selected.size > 1 ? "s" : ""}</>}
            </button>
          )}
          {applyMsg && <p className="text-green-400 text-sm text-center">{applyMsg}</p>}
        </section>
      )}

      {error && <p className="text-red-400 text-sm text-center">{error}</p>}
    </div>
  );
}
