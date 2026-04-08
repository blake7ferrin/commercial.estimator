"use server";

import { revalidatePath } from "next/cache";

function apiBase() {
  return (process.env.API_URL || "http://127.0.0.1:8000").replace(/\/$/, "");
}

function headers(json = true) {
  const h: Record<string, string> = { "X-API-Key": process.env.API_KEY || "" };
  if (json) h["Content-Type"] = "application/json";
  return h;
}

export async function createProject(name: string) {
  const r = await fetch(`${apiBase()}/projects`, {
    method: "POST",
    headers: headers(),
    body: JSON.stringify({ name }),
  });
  if (!r.ok) throw new Error(await r.text());
  const data = await r.json();
  revalidatePath("/");
  return data as { id: string };
}

export async function createProjectFromForm(formData: FormData) {
  const name = (formData.get("name") as string)?.trim();
  if (!name) return;
  await createProject(name);
}

export async function uploadPlan(projectId: string, formData: FormData) {
  const r = await fetch(`${apiBase()}/projects/${projectId}/files`, {
    method: "POST",
    headers: { "X-API-Key": process.env.API_KEY || "" },
    body: formData,
  });
  if (!r.ok) throw new Error(await r.text());
  revalidatePath(`/projects/${projectId}`);
  revalidatePath(`/projects/${projectId}/review`);
}

export async function runProcess(projectId: string) {
  const r = await fetch(`${apiBase()}/projects/${projectId}/process`, {
    method: "POST",
    headers: headers(),
    body: JSON.stringify({}),
  });
  if (!r.ok) throw new Error(await r.text());
  revalidatePath(`/projects/${projectId}`);
  revalidatePath(`/projects/${projectId}/review`);
}

export async function seedDemoCosts(projectId: string) {
  const r = await fetch(`${apiBase()}/projects/${projectId}/seed-demo-costs`, {
    method: "POST",
    headers: headers(),
  });
  if (!r.ok) throw new Error(await r.text());
  revalidatePath(`/projects/${projectId}`);
  revalidatePath(`/projects/${projectId}/estimate`);
}

export async function generateWorkup(projectId: string) {
  const r = await fetch(`${apiBase()}/projects/${projectId}/workups:generate`, {
    method: "POST",
    headers: headers(),
  });
  if (!r.ok) throw new Error(await r.text());
  revalidatePath(`/projects/${projectId}/estimate`);
}

/** Form actions: pass hidden input `__projectId`. */
export async function uploadWithProject(formData: FormData) {
  const pid = formData.get("__projectId") as string;
  const fd = new FormData();
  const file = formData.get("file");
  if (file instanceof File) fd.set("file", file);
  await uploadPlan(pid, fd);
}

export async function runProcessWithProject(formData: FormData) {
  const pid = formData.get("__projectId") as string;
  await runProcess(pid);
}

export async function seedDemoWithProject(formData: FormData) {
  const pid = formData.get("__projectId") as string;
  await seedDemoCosts(pid);
}

export async function generateWorkupWithProject(formData: FormData) {
  const pid = formData.get("__projectId") as string;
  await generateWorkup(pid);
}
