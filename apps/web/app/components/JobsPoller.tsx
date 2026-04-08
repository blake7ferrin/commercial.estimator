"use client";

import { useEffect, useState } from "react";
import { API_PREFIX } from "@/lib/config";

type Job = {
  id: string;
  job_type: string;
  status: string;
  error_message: string | null;
  created_at: string;
};

export function JobsPoller({ projectId }: { projectId: string }) {
  const [jobs, setJobs] = useState<Job[]>([]);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      const r = await fetch(`${API_PREFIX}/projects/${projectId}/jobs`, { cache: "no-store" });
      if (!r.ok || cancelled) return;
      const data = await r.json();
      if (!cancelled) setJobs(data);
    }
    load();
    const t = setInterval(load, 2500);
    return () => {
      cancelled = true;
      clearInterval(t);
    };
  }, [projectId]);

  if (jobs.length === 0) {
    return <p className="muted">No jobs yet. Upload a PDF or run processing.</p>;
  }

  return (
    <table>
      <thead>
        <tr>
          <th>Type</th>
          <th>Status</th>
          <th>Error</th>
          <th>Started</th>
        </tr>
      </thead>
      <tbody>
        {jobs.map((j) => (
          <tr key={j.id}>
            <td>{j.job_type}</td>
            <td>
              <span className={j.status === "failed" ? "badge warn" : "badge"}>{j.status}</span>
            </td>
            <td className="muted">{j.error_message || "—"}</td>
            <td className="muted">{new Date(j.created_at).toLocaleString()}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
