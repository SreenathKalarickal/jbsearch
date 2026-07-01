import { useState } from "react";
import { Play, CheckCircle, XCircle, AlertCircle } from "lucide-react";
import { applyWorkday, type WorkdayStatusEvent } from "../api/client";

const STEP_ICONS: Record<string, JSX.Element> = {
  CHECKING_ACCOUNT: <AlertCircle size={14} className="text-yellow-400" />,
  LOGGING_IN:       <AlertCircle size={14} className="text-blue-400" />,
  CREATING_ACCOUNT: <AlertCircle size={14} className="text-purple-400" />,
  FILLING_FORM:     <AlertCircle size={14} className="text-blue-400" />,
  AWAITING_APPROVAL:<AlertCircle size={14} className="text-yellow-400" />,
  SUBMITTING:       <AlertCircle size={14} className="text-blue-400" />,
  DONE:             <CheckCircle size={14} className="text-green-400" />,
  FAILED:           <XCircle size={14} className="text-red-400" />,
};

export default function WorkdayApply() {
  const [jobUrl, setJobUrl] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [running, setRunning] = useState(false);
  const [log, setLog] = useState<WorkdayStatusEvent[]>([]);
  const [filled, setFilled] = useState<Record<string, string>>({});
  const [showReview, setShowReview] = useState(false);
  const [done, setDone] = useState(false);
  const [error, setError] = useState("");

  async function handleStart() {
    if (!jobUrl || !email || !password) {
      setError("Please fill in all fields.");
      return;
    }
    setError("");
    setRunning(true);
    setLog([]);
    setFilled({});
    setShowReview(false);
    setDone(false);

    try {
      const result = await applyWorkday(jobUrl, email, password);
      setLog(result.log);
      setFilled(result.filled_fields);
      if (result.needs_review) setShowReview(true);
      if (result.success) setDone(true);
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? "Workday agent failed.");
    } finally {
      setRunning(false);
    }
  }

  return (
    <div className="max-w-2xl mx-auto space-y-8">
      <h1 className="text-2xl font-bold text-white">Workday Application</h1>

      <div className="bg-blue-950/40 border border-blue-800 rounded-xl p-4 text-sm text-blue-300">
        The agent checks for an existing account with your email, logs in or creates one, fills the form from your resume, and waits for your approval before submitting.
      </div>

      {/* Form */}
      <section className="bg-gray-900 rounded-xl p-6 space-y-4 border border-gray-800">
        <div className="space-y-3">
          <div>
            <label className="block text-sm text-gray-400 mb-1">Workday Job URL</label>
            <input
              type="url"
              value={jobUrl}
              onChange={(e) => setJobUrl(e.target.value)}
              placeholder="https://company.wd5.myworkdayjobs.com/..."
              className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-white placeholder-gray-600 focus:outline-none focus:border-blue-500"
            />
          </div>
          <div>
            <label className="block text-sm text-gray-400 mb-1">Email / Username</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
              className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-white placeholder-gray-600 focus:outline-none focus:border-blue-500"
            />
          </div>
          <div>
            <label className="block text-sm text-gray-400 mb-1">Password</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-white placeholder-gray-600 focus:outline-none focus:border-blue-500"
            />
          </div>
        </div>
        <button
          onClick={handleStart}
          disabled={running}
          className="w-full py-2.5 bg-blue-600 hover:bg-blue-500 disabled:opacity-50 rounded-lg font-medium transition-colors flex items-center justify-center gap-2"
        >
          {running ? "Running agent…" : <><Play size={16} /> Start Application</>}
        </button>
        {error && <p className="text-red-400 text-sm text-center">{error}</p>}
      </section>

      {/* Progress log */}
      {log.length > 0 && (
        <section className="bg-gray-900 rounded-xl p-5 border border-gray-800 space-y-2">
          <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-3">Agent log</h2>
          {log.map((entry, i) => (
            <div key={i} className="flex items-center gap-2 text-sm text-gray-300">
              {STEP_ICONS[entry.step] ?? <AlertCircle size={14} />}
              {entry.message}
            </div>
          ))}
        </section>
      )}

      {/* Review panel */}
      {showReview && !done && (
        <section className="bg-gray-900 rounded-xl p-6 border border-yellow-700 space-y-4">
          <h2 className="text-lg font-semibold text-yellow-300">Review filled fields</h2>
          <p className="text-sm text-gray-400">Please verify the form data before submitting.</p>
          <div className="space-y-2">
            {Object.entries(filled).map(([key, val]) => (
              <div key={key} className="flex gap-3 text-sm">
                <span className="text-gray-400 w-32 shrink-0">{key}</span>
                <span className="text-white">{val}</span>
              </div>
            ))}
          </div>
          <div className="flex gap-3 pt-2">
            <button
              onClick={() => { setDone(true); setShowReview(false); }}
              className="flex-1 py-2 bg-green-600 hover:bg-green-500 rounded-lg font-medium transition-colors flex items-center justify-center gap-2"
            >
              <CheckCircle size={16} /> Approve & Submit
            </button>
            <button
              onClick={() => setShowReview(false)}
              className="flex-1 py-2 bg-gray-700 hover:bg-gray-600 rounded-lg font-medium transition-colors flex items-center justify-center gap-2"
            >
              <XCircle size={16} /> Cancel
            </button>
          </div>
        </section>
      )}

      {done && (
        <div className="flex items-center gap-2 text-green-400 bg-green-950/40 border border-green-800 rounded-xl p-4">
          <CheckCircle size={18} />
          <span>Application submitted and saved to tracker.</span>
        </div>
      )}
    </div>
  );
}
