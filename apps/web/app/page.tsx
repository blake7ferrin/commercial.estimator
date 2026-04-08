import Link from "next/link";
import { createProjectFromForm } from "./actions";

type Project = {
  id: string;
  name: string;
  status: string;
  created_at: string;
};

async function getProjects(): Promise<Project[]> {
  const r = await fetch(`${(process.env.API_URL || "http://127.0.0.1:8000").replace(/\/$/, "")}/projects`, {
    headers: { "X-API-Key": process.env.API_KEY || "" },
    cache: "no-store",
  });
  if (!r.ok) return [];
  return r.json();
}

export default async function HomePage() {
  const projects = await getProjects();

  return (
    <div>
      <h1>Projects</h1>
      <p className="muted">Multifamily HVAC estimator — internal dashboard</p>

      <div className="card">
        <h2 style={{ marginTop: 0 }}>New project</h2>
        <form action={createProjectFromForm} className="row-actions">
          <input name="name" placeholder="Project name" required style={{ minWidth: "240px" }} />
          <button type="submit">Create</button>
        </form>
      </div>

      <div className="card">
        <h2 style={{ marginTop: 0 }}>All projects</h2>
        {projects.length === 0 ? (
          <p className="muted">No projects yet. Create one above.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Name</th>
                <th>Status</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {projects.map((p) => (
                <tr key={p.id}>
                  <td>
                    <Link href={`/projects/${p.id}`}>{p.name}</Link>
                  </td>
                  <td>
                    <span className="badge">{p.status}</span>
                  </td>
                  <td>
                    <Link href={`/projects/${p.id}`}>Open</Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
