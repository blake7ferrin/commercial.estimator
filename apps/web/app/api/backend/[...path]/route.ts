import { NextRequest, NextResponse } from "next/server";

const methods = ["GET", "POST", "PATCH", "PUT", "DELETE", "HEAD"] as const;

async function forward(
  request: NextRequest,
  pathSegments: string[],
  method: (typeof methods)[number],
): Promise<NextResponse> {
  const base = (process.env.API_URL || "http://127.0.0.1:8000").replace(/\/$/, "");
  const path = pathSegments.join("/");
  const url = `${base}/${path}${request.nextUrl.search}`;
  const headers = new Headers();
  const key = process.env.API_KEY || "";
  headers.set("X-API-Key", key);

  let body: ArrayBuffer | undefined;
  if (method !== "GET" && method !== "HEAD") {
    const ct = request.headers.get("content-type");
    if (ct) headers.set("content-type", ct);
    body = await request.arrayBuffer();
  }

  const res = await fetch(url, {
    method,
    headers,
    body: body && body.byteLength > 0 ? body : undefined,
  });

  const out = new NextResponse(res.body, { status: res.status });
  const ct = res.headers.get("content-type");
  if (ct) out.headers.set("content-type", ct);
  const cd = res.headers.get("content-disposition");
  if (cd) out.headers.set("content-disposition", cd);
  return out;
}

function handler(method: (typeof methods)[number]) {
  return async (
    request: NextRequest,
    context: { params: Promise<{ path: string[] }> },
  ): Promise<NextResponse> => {
    const { path } = await context.params;
    return forward(request, path, method);
  };
}

export const GET = handler("GET");
export const POST = handler("POST");
export const PATCH = handler("PATCH");
export const PUT = handler("PUT");
export const DELETE = handler("DELETE");
export const HEAD = handler("HEAD");
