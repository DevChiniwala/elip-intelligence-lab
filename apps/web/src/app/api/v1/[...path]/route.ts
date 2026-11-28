import { NextRequest } from "next/server";
export const dynamic = "force-dynamic";
async function proxy(
  request: NextRequest,
  context: { params: Promise<{ path: string[] }> },
) {
  const { path } = await context.params;
  const suffix = path.join("/");
  const upstream = process.env.API_URL ?? "http://127.0.0.1:8000";
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
  };
  if (process.env.API_TOKEN)
    headers.Authorization = `Bearer ${process.env.API_TOKEN}`;
  try {
    const target = ["docs", "openapi.json"].includes(suffix)
      ? "/" + suffix
      : "/api/v1/" + suffix;
    const response = await fetch(
      `${upstream}${target}${request.nextUrl.search}`,
      {
        method: request.method,
        headers,
        body: ["GET", "HEAD"].includes(request.method)
          ? undefined
          : await request.text(),
        cache: "no-store",
        signal: AbortSignal.timeout(60000),
      },
    );
    let content = await response.text();
    if (suffix === "docs")
      content = content.replace(
        "url: '/openapi.json'",
        "url: '/api/v1/openapi.json'",
      );
    return new Response(content, {
      status: response.status,
      headers: {
        "Content-Type":
          response.headers.get("Content-Type") ?? "application/json",
        "X-Request-ID": response.headers.get("X-Request-ID") ?? "",
      },
    });
  } catch {
    return Response.json(
      {
        error: {
          code: "api_unreachable",
          message:
            "The API could not be reached. Start the backend and check API_URL.",
        },
      },
      { status: 503 },
    );
  }
}
export { proxy as GET, proxy as POST, proxy as PATCH, proxy as DELETE };
