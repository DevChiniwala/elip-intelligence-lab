import { afterEach, describe, expect, it, vi } from "vitest";
import { api } from "../../src/lib/api";
import { ApiError, clearFollowUpDrafts } from "../../src/lib/api-error";
import { interviewUtc, localDateInput } from "../../src/lib/interview-time";

afterEach(() => {
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
  vi.resetModules();
});

describe("Follow-up recovery contracts", () => {
  it("retains structured server recovery data", async () => {
    vi.stubGlobal(
      "fetch",
      vi
        .fn()
        .mockResolvedValue(
          new Response(
            JSON.stringify({
              error: {
                code: "pending_request_exists",
                message: "Inspect the existing request.",
                retryable: false,
                details: { request_id: "synthetic-request" },
              },
              request_id: "synthetic-correlation",
            }),
            { status: 409 },
          ),
        ),
    );
    const error = await api("/follow-up-requests", "POST").catch(
      (e: unknown) => e,
    );
    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({
      status: 409,
      code: "pending_request_exists",
      requestId: "synthetic-correlation",
      details: { request_id: "synthetic-request" },
    });
  });

  it("retains structured errors through the browser worker transport", async () => {
    class WorkerStub {
      onmessage: ((event: { data: unknown }) => void) | null = null;
      postMessage(data: { id: number }) {
        queueMicrotask(() =>
          this.onmessage?.({
            data: {
              id: data.id,
              result: {
                status: 409,
                data: {
                  error: {
                    code: "request_conflict",
                    message: "Refresh the saved request.",
                    retryable: true,
                  },
                  request_id: "worker-reference",
                },
              },
            },
          }),
        );
      }
      terminate() {}
    }
    vi.stubGlobal("Worker", WorkerStub);
    const { browserApi } = await import("../../src/lib/browser-api");
    await expect(
      browserApi("/follow-up-requests/x", "POST"),
    ).rejects.toMatchObject({
      code: "request_conflict",
      requestId: "worker-reference",
      retryable: true,
    });
  });

  it("clears only follow-up recovery drafts on privacy reset", () => {
    const storage: Record<string, unknown> = {
      "elip-follow-up-request:one": "draft",
      "elip-follow-up-delivery:two": "key",
      unrelated: "keep",
    };
    Object.defineProperty(storage, "removeItem", {
      value: (key: string) => {
        delete storage[key];
      },
      enumerable: false,
    });
    vi.stubGlobal("window", {});
    vi.stubGlobal("sessionStorage", storage);
    clearFollowUpDrafts();
    expect(Object.keys(storage)).toEqual(["unrelated"]);
  });
});

describe("Interview times", () => {
  it("round trips valid browser-local times to an offset-bearing UTC value", () => {
    const local = localDateInput(new Date(2030, 4, 20, 14, 30));
    const utc = interviewUtc(local);
    expect(utc).toMatch(/Z$/);
    expect(localDateInput(new Date(utc))).toBe(local);
  });
  it("rejects invalid and missing times", () => {
    expect(() => interviewUtc("")).toThrow("valid local time");
    expect(() => interviewUtc("2030-02-31T10:00")).toThrow("valid local time");
  });
  it("rejects nonexistent daylight-saving times", () => {
    vi.stubEnv("TZ", "America/New_York");
    expect(() => interviewUtc("2030-03-10T02:30")).toThrow("daylight-saving");
  });
});
