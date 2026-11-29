import {
  type ApiFailure,
  clearFollowUpDrafts,
  responseError,
} from "./api-error";
type Reply = { status: number; data: ApiFailure };
type Pending = {
  resolve: (value: Reply) => void;
  reject: (error: Error) => void;
  timer: ReturnType<typeof setTimeout>;
};
let worker: Worker | null = null;
let serial = 0;
let status = "Preparing the local Python engine…";
const pending = new Map<number, Pending>();
const listeners = new Set<() => void>();

export function runtimeStatus() {
  return status;
}
export function subscribeRuntime(callback: () => void) {
  listeners.add(callback);
  return () => {
    listeners.delete(callback);
  };
}
function updateStatus(value: string) {
  status = value;
  for (const listener of listeners) listener();
}
function stop(error: Error) {
  worker?.terminate();
  worker = null;
  for (const request of pending.values()) {
    clearTimeout(request.timer);
    request.reject(error);
  }
  pending.clear();
  updateStatus("Browser engine unavailable · retry loading");
}

export async function browserApi<T>(
  path: string,
  method: string,
  body?: unknown,
): Promise<T> {
  if (!worker) {
    updateStatus("Loading local Python · first visit may take a moment…");
    worker = new Worker(
      `${process.env.NEXT_PUBLIC_BASE_PATH ?? ""}/python-worker.js`,
      { type: "module", name: "Elip Python + SQLite" },
    );
    worker.onmessage = ({ data }) => {
      if (data.progress) {
        updateStatus(data.progress);
        return;
      }
      const request = pending.get(data.id);
      if (!request) return;
      clearTimeout(request.timer);
      pending.delete(data.id);
      if (data.error) {
        const error = new Error(
          `The local Python engine could not finish this operation. ${String(data.error).slice(0, 300)}`,
        );
        request.reject(error);
        if (data.fatal) stop(error);
      } else request.resolve(data.result);
    };
    worker.onerror = () =>
      stop(
        new Error(
          "The browser engine failed to load. Retry with a current browser and allow local site storage.",
        ),
      );
  }
  const id = ++serial;
  const result = await new Promise<Reply>((resolve, reject) => {
    const timer = setTimeout(
      () =>
        stop(
          new Error(
            "The browser engine timed out. Check your connection and retry loading.",
          ),
        ),
      180000,
    );
    pending.set(id, { resolve, reject, timer });
    worker!.postMessage({
      id,
      request: { path: `/api/v1${path}`, method, body },
    });
  });
  if (result.status >= 400)
    throw responseError(
      result.status,
      result.data,
      `Local operation returned ${result.status}.`,
    );
  if (
    (path === "/data" && method === "DELETE") ||
    ["/demo/reset", "/demo/canonical"].includes(path)
  )
    clearFollowUpDrafts();
  return result.data as T;
}
