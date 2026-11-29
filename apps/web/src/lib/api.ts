export async function api<T>(
  path: string,
  method = "GET",
  body?: unknown,
): Promise<T> {
  if (process.env.NEXT_PUBLIC_RUNTIME === "browser") {
    const { browserApi } = await import("./browser-api");
    return browserApi<T>(path, method, body);
  }
  const response = await fetch(`/api/v1${path}`, {
    method,
    headers: { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const data = await response.json().catch(() => null);
  if (!response.ok)
    throw responseError(
      response.status,
      data,
      `Service returned ${response.status}. Check that the API is running.`,
      response.headers.get("X-Request-ID") ?? undefined,
    );
  if (
    (path === "/data" && method === "DELETE") ||
    ["/demo/reset", "/demo/canonical"].includes(path)
  )
    clearFollowUpDrafts();
  return data as T;
}
import { clearFollowUpDrafts, responseError } from "./api-error";
