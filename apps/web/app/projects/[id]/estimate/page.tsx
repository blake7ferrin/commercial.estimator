import Link from "next/link";
import { notFound } from "next/navigation";
import { generateWorkupWithProject } from "@/app/actions";
import { API_PREFIX } from "@/lib/config";

type Workup = {
  id: string;
  version: number;
  total_cost: string;
  bid_price: string;
  snapshot: Record<string, unknown>;
  created_at: string;
};

async function getProject(id: string) {
  const base = (process.env.API_URL || "http://127.0.0.1:8000").replace(/\/$/, "");
  const r = await fetch(`${base}/projects/${id}`, {
    headers: { "X-API-Key": process.env.API_KEY || "" },
    cache: "no-store",
  });
  if (!r.ok) return null;
  return r.json();
}

async function getWorkups(projectId: string): Promise<Workup[]> {
  const base = (process.env.API_URL || "http://127.0.0.1:8000").replace(/\/$/, "");
  const r = await fetch(`${base}/projects/${projectId}/workups`, {
    headers: { "X-API-Key": process.env.API_KEY || "" },
    cache: "no-store",
  });
  if (!r.ok) return [];
  return r.json();
}

export default async function EstimatePage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const project = await getProject(id);
  if (!project) notFound();
  const workups = await getWorkups(id);
  const latest = workups[0];

  return (
    <div>
      <div className="tabs">
        <Link href={`/projects/${id}`}>Dashboard</Link>
        <Link href={`/projects/${id}/review`}>Review</Link>
        <Link href={`/projects/${id}/estimate`} className="active">
          Estimate
        </Link>
      </div>

      <h1>Estimate — {project.name}</h1>

      <div className="row-actions">
        <form action={generateWorkupWithProject}>
          <input type="hidden" name="__projectId" value={id} />
          <button type="submit">Generate work-up</button>
        </form>
        {latest && (
          <a
            href={`${API_PREFIX}/projects/${id}/workups/${latest.version}/export.xlsx`}
            className="badge"
            style={{ padding: "0.5rem 0.75rem", alignSelf: "center" }}
          >
            Download Excel (v{latest.version})
          </a>
        )}
      </div>

      {!latest ? (
        <p className="muted">No work-up yet. Add template costs and equipment unit costs, then generate.</p>
      ) : (
        <div className="card">
          <h2 style={{ marginTop: 0 }}>Latest work-up (v{latest.version})</h2>
          <p>
            <strong>Total cost:</strong> ${latest.total_cost}
          </p>
          <p>
            <strong>Bid price (cost ÷ 0.75):</strong> ${latest.bid_price}
          </p>
          <p className="muted">Generated {new Date(latest.created_at).toLocaleString()}</p>
          <h3>Subtotals</h3>
          <pre
            style={{
              background: "var(--bg)",
              padding: "1rem",
              borderRadius: 8,
              overflow: "auto",
              fontSize: "0.8rem",
            }}
          >
            {JSON.stringify((latest.snapshot as { subtotals?: unknown }).subtotals ?? {}, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
}
