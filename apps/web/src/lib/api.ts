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
    throw new Error(
      data?.error?.message ??
        `Service returned ${response.status}. Check that the API is running.`,
    );
  return data as T;
}
