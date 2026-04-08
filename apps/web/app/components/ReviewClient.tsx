"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { API_PREFIX } from "@/lib/config";

type Sheet = {
  id: string;
  page_index: number;
  sheet_type: string | null;
  classification_confidence: number | null;
  classification_source: string | null;
  manual_override: boolean;
  status: string;
};

type Layout = { id: string; code: string; label: string };

type LayoutCount = {
  id: string;
  layout_id: string;
  quantity: number;
  source: string;
  confidence: number | null;
  manual_override: boolean;
};

type Equipment = {
  id: string;
  zone: string;
  item_key: string;
  description: string;
  qty: string;
  unit: string;
  confidence: number | null;
  source: string;
  unit_cost: string | null;
  manual_override: boolean;
};

export function ReviewClient({ projectId }: { projectId: string }) {
  const [tab, setTab] = useState<"sheets" | "layouts" | "equipment">("sheets");
  const [sheets, setSheets] = useState<Sheet[]>([]);
  const [layouts, setLayouts] = useState<Layout[]>([]);
  const [counts, setCounts] = useState<LayoutCount[]>([]);
  const [equipment, setEquipment] = useState<Equipment[]>([]);
  const [err, setErr] = useState<string | null>(null);

  const load = useCallback(async () => {
    setErr(null);
    try {
      const [sh, ly, ct, eq] = await Promise.all([
        fetch(`${API_PREFIX}/projects/${projectId}/sheets`).then((r) => r.json()),
        fetch(`${API_PREFIX}/layouts`).then((r) => r.json()),
        fetch(`${API_PREFIX}/projects/${projectId}/layout-counts`).then((r) => r.json()),
        fetch(`${API_PREFIX}/projects/${projectId}/equipment`).then((r) => r.json()),
      ]);
      setSheets(sh);
      setLayouts(ly);
      setCounts(ct);
      setEquipment(eq);
    } catch (e) {
      setErr(String(e));
    }
  }, [projectId]);

  useEffect(() => {
    load();
  }, [load]);

  const layoutCode = (id: string) => layouts.find((l) => l.id === id)?.code ?? id.slice(0, 8);

  async function patchSheet(sheetId: string, body: Record<string, unknown>) {
    const r = await fetch(`${API_PREFIX}/sheets/${sheetId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (!r.ok) setErr(await r.text());
    else await load();
  }

  async function patchCount(rowId: string, quantity: number) {
    const r = await fetch(`${API_PREFIX}/project-layout-counts/${rowId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ quantity }),
    });
    if (!r.ok) setErr(await r.text());
    else await load();
  }

  async function patchEquipment(lineId: string, body: Record<string, unknown>) {
    const r = await fetch(`${API_PREFIX}/equipment-lines/${lineId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (!r.ok) setErr(await r.text());
    else await load();
  }

  return (
    <div>
      <p className="muted">
        <Link href={`/projects/${projectId}`}>← Dashboard</Link>
      </p>
      <h1>Review extraction</h1>
      {err && <p style={{ color: "var(--danger)" }}>{err}</p>}

      <div className="tabs">
        <button
          type="button"
          className={tab === "sheets" ? "active" : ""}
          onClick={() => setTab("sheets")}
          style={{ background: "none", border: "none", color: "inherit", cursor: "pointer" }}
        >
          Sheets
        </button>
        <button
          type="button"
          className={tab === "layouts" ? "active" : ""}
          onClick={() => setTab("layouts")}
          style={{ background: "none", border: "none", color: "inherit", cursor: "pointer" }}
        >
          Layout counts
        </button>
        <button
          type="button"
          className={tab === "equipment" ? "active" : ""}
          onClick={() => setTab("equipment")}
          style={{ background: "none", border: "none", color: "inherit", cursor: "pointer" }}
        >
          Equipment
        </button>
        <Link href={`/projects/${projectId}/estimate`} style={{ marginLeft: "auto" }}>
          Estimate →
        </Link>
      </div>

      {tab === "sheets" && (
        <div className="card">
          <table>
            <thead>
              <tr>
                <th>Page</th>
                <th>Type</th>
                <th>Confidence</th>
                <th>Source</th>
                <th>Override</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {sheets.map((s) => (
                <SheetRow key={s.id} sheet={s} onSave={patchSheet} />
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === "layouts" && (
        <div className="card">
          <table>
            <thead>
              <tr>
                <th>Layout</th>
                <th>Qty</th>
                <th>Confidence</th>
                <th>Source</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {counts.map((c) => (
                <tr key={c.id}>
                  <td>{layoutCode(c.layout_id)}</td>
                  <td>
                    <input
                      type="number"
                      defaultValue={c.quantity}
                      id={`qty-${c.id}`}
                      style={{ width: "5rem" }}
                    />
                  </td>
                  <td className="muted">{c.confidence?.toFixed(2) ?? "—"}</td>
                  <td>{c.source}</td>
                  <td>
                    <button
                      type="button"
                      onClick={() => {
                        const el = document.getElementById(`qty-${c.id}`) as HTMLInputElement;
                        patchCount(c.id, Number(el.value));
                      }}
                    >
                      Save
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === "equipment" && (
        <div className="card">
          <table>
            <thead>
              <tr>
                <th>Zone</th>
                <th>Item</th>
                <th>Qty</th>
                <th>Unit cost</th>
                <th>Conf</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {equipment.map((e) => (
                <EquipmentRow key={e.id} equipment={e} onSave={patchEquipment} />
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

function SheetRow({
  sheet,
  onSave,
}: {
  sheet: Sheet;
  onSave: (id: string, b: Record<string, unknown>) => void;
}) {
  const [type, setType] = useState(sheet.sheet_type ?? "");
  const [conf, setConf] = useState(sheet.classification_confidence ?? "");

  return (
    <tr>
      <td>{sheet.page_index + 1}</td>
      <td>
        <input value={type} onChange={(ev) => setType(ev.target.value)} style={{ width: "10rem" }} />
      </td>
      <td>
        <input
          value={conf}
          onChange={(ev) => setConf(ev.target.value === "" ? "" : Number(ev.target.value))}
          type="number"
          step="0.01"
          style={{ width: "5rem" }}
        />
      </td>
      <td className="muted">{sheet.classification_source ?? "—"}</td>
      <td>{sheet.manual_override ? "yes" : "no"}</td>
      <td>
        <button
          type="button"
          onClick={() =>
            onSave(sheet.id, {
              sheet_type: type || null,
              classification_confidence: conf === "" ? null : Number(conf),
            })
          }
        >
          Save
        </button>
      </td>
    </tr>
  );
}

function EquipmentRow({
  equipment: e,
  onSave,
}: {
  equipment: Equipment;
  onSave: (id: string, b: Record<string, unknown>) => void;
}) {
  const [qty, setQty] = useState(e.qty);
  const [cost, setCost] = useState(e.unit_cost ?? "");

  return (
    <tr>
      <td>{e.zone}</td>
      <td>{e.item_key}</td>
      <td>
        <input value={qty} onChange={(ev) => setQty(ev.target.value)} style={{ width: "5rem" }} />
      </td>
      <td>
        <input
          value={cost}
          onChange={(ev) => setCost(ev.target.value)}
          placeholder="—"
          style={{ width: "6rem" }}
        />
      </td>
      <td className="muted">{e.confidence?.toFixed(2) ?? "—"}</td>
      <td>
        <button
          type="button"
          onClick={() =>
            onSave(e.id, {
              qty: Number(qty),
              unit_cost: cost === "" ? null : Number(cost),
            })
          }
        >
          Save
        </button>
      </td>
    </tr>
  );
}
