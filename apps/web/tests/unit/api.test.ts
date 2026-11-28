import { afterEach, describe, expect, it, vi } from "vitest";
import { api } from "../../src/lib/api";
afterEach(() => vi.unstubAllGlobals());
describe("API error boundary", () => {
  it("surfaces actionable domain errors for rollback", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(
          JSON.stringify({
            error: {
              code: "stale_preview",
              message: "Generate a fresh preview.",
            },
          }),
          { status: 409 },
        ),
      ),
    );
    await expect(api("/matches/preview/x/commit", "POST")).rejects.toThrow(
      "Generate a fresh preview.",
    );
  });
  it("handles unreachable non-JSON upstream failures", async () => {
    vi.stubGlobal(
      "fetch",
      vi
        .fn()
        .mockResolvedValue(
          new Response("upstream unavailable", { status: 503 }),
        ),
    );
    await expect(api("/preferences")).rejects.toThrow("503");
  });
});
