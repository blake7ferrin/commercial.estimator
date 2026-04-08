import Link from "next/link";
import { notFound } from "next/navigation";
import { JobsPoller } from "@/app/components/JobsPoller";
import { runProcessWithProject, seedDemoWithProject, uploadWithProject } from "@/app/actions";

type Project = { id: string; name: string; status: string };
type PlanFile = {
  id: string;
  original_filename: string;
  page_count: number | null;
  created_at: string;
};

async function getProject(id: string): Promise<Project | null> {
  const base = (process.env.API_URL || "http://127.0.0.1:8000").replace(/\/$/, "");
  const r = await fetch(`${base}/projects/${id}`, {
    headers: { "X-API-Key": process.env.API_KEY || "" },
    cache: "no-store",
  });
  if (r.status === 404) return null;
  if (!r.ok) return null;
  return r.json();
}

async function getPlanFiles(projectId: string): Promise<PlanFile[]> {
  const base = (process.env.API_URL || "http://127.0.0.1:8000").replace(/\/$/, "");
  const r = await fetch(`${base}/projects/${projectId}/plan-files`, {
    headers: { "X-API-Key": process.env.API_KEY || "" },
    cache: "no-store",
  });
  if (!r.ok) return [];
  return r.json();
}

export default async function ProjectDashboard({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const project = await getProject(id);
  if (!project) notFound();
  const files = await getPlanFiles(id);

  return (
    <div>
      <p className="muted">
        <Link href="/">← Projects</Link>
      </p>
      <h1>{project.name}</h1>
      <p className="muted">
        Status: <span className="badge">{project.status}</span>
      </p>

      <div className="tabs">
        <Link href={`/projects/${id}`} className="active">
          Dashboard
        </Link>
        <Link href={`/projects/${id}/review`}>Review</Link>
        <Link href={`/projects/${id}/estimate`}>Estimate</Link>
      </div>

      <div className="card">
        <h2 style={{ marginTop: 0 }}>Upload plan (PDF)</h2>
        <form action={uploadWithProject} encType="multipart/form-data" className="row-actions">
          <input type="hidden" name="__projectId" value={id} />
          <input type="file" name="file" accept="application/pdf,.pdf" required />
          <button type="submit">Upload</button>
        </form>
        <p className="muted">After upload, sheets are indexed in the background. Then run stub processing.</p>
      </div>

      <div className="card">
        <h2 style={{ marginTop: 0 }}>Plan files</h2>
        {files.length === 0 ? (
          <p className="muted">No files uploaded.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>File</th>
                <th>Pages</th>
                <th>Uploaded</th>
              </tr>
            </thead>
            <tbody>
              {files.map((f) => (
                <tr key={f.id}>
                  <td>{f.original_filename}</td>
                  <td>{f.page_count ?? "…"}</td>
                  <td className="muted">{new Date(f.created_at).toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      <div className="row-actions">
        <form action={runProcessWithProject}>
          <input type="hidden" name="__projectId" value={id} />
          <button type="submit">Run stub pipeline</button>
        </form>
        <form action={seedDemoWithProject}>
          <input type="hidden" name="__projectId" value={id} />
          <button type="submit" className="secondary">
            Load demo template costs
          </button>
        </form>
      </div>

      <div className="card">
        <h2 style={{ marginTop: 0 }}>Processing jobs</h2>
        <JobsPoller projectId={id} />
      </div>
    </div>
  );
}
