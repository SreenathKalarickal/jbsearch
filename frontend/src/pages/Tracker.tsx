import { useEffect, useState } from "react";
import { RefreshCw, ExternalLink } from "lucide-react";
import { getTracker, type AppliedJob } from "../api/client";

const STATUS_STYLES: Record<string, string> = {
  applied: "bg-green-900 text-green-300",
  failed:  "bg-red-900 text-red-300",
  pending: "bg-yellow-900 text-yellow-300",
};

const PORTAL_STYLES: Record<string, string> = {
  linkedin: "bg-blue-900 text-blue-300",
  naukri:   "bg-orange-900 text-orange-300",
  workday:  "bg-purple-900 text-purple-300",
};

export default function Tracker() {
  const [jobs, setJobs] = useState<AppliedJob[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function load() {
    setLoading(true);
    setError("");
    try {
      setJobs(await getTracker());
    } catch {
      setError("Failed to load tracker.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, []);

  const thisMonth = jobs.filter((j) => {
    const d = new Date(j.applied_date);
    const now = new Date();
    return d.getMonth() === now.getMonth() && d.getFullYear() === now.getFullYear();
  }).length;

  const portals = new Set(jobs.map((j) => j.portal)).size;

  return (
    <div className="max-w-4xl mx-auto space-y-8">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-white">Applied Jobs</h1>
        <button
          onClick={load}
          className="flex items-center gap-2 px-4 py-2 bg-gray-800 hover:bg-gray-700 rounded-lg text-sm text-gray-300 transition-colors"
        >
          <RefreshCw size={14} /> Refresh
        </button>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-3 gap-4">
        {[
          { label: "Total Applied", value: jobs.length },
          { label: "Portals Used", value: portals },
          { label: "This Month", value: thisMonth },
        ].map(({ label, value }) => (
          <div key={label} className="bg-gray-900 border border-gray-800 rounded-xl p-5 text-center">
            <p className="text-3xl font-bold text-blue-400">{value}</p>
            <p className="text-sm text-gray-500 mt-1">{label}</p>
          </div>
        ))}
      </div>

      {/* Table */}
      {loading ? (
        <p className="text-gray-500 text-center py-12">Loading…</p>
      ) : error ? (
        <p className="text-red-400 text-center py-12">{error}</p>
      ) : jobs.length === 0 ? (
        <p className="text-gray-500 text-center py-12">No applications yet.</p>
      ) : (
        <div className="bg-gray-900 rounded-xl border border-gray-800 overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-gray-800 text-gray-400 uppercase text-xs tracking-wider">
              <tr>
                {["Company", "Role", "Portal", "Applied Date", "Status", ""].map((h) => (
                  <th key={h} className="px-4 py-3 text-left font-medium">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-800">
              {jobs.map((job, i) => (
                <tr key={i} className="hover:bg-gray-800/50 transition-colors">
                  <td className="px-4 py-3 text-white font-medium">{job.company}</td>
                  <td className="px-4 py-3 text-gray-300">{job.role}</td>
                  <td className="px-4 py-3">
                    <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${PORTAL_STYLES[job.portal] ?? "bg-gray-800 text-gray-300"}`}>
                      {job.portal}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-gray-400">{job.applied_date}</td>
                  <td className="px-4 py-3">
                    <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${STATUS_STYLES[job.status] ?? "bg-gray-800 text-gray-300"}`}>
                      {job.status}
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    <a href={job.job_url} target="_blank" rel="noreferrer" className="text-gray-600 hover:text-blue-400">
                      <ExternalLink size={14} />
                    </a>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
