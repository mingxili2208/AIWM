import { beforeEach, describe, expect, it, vi } from "vitest";

import { api, ApiError } from "../api";

describe("api client", () => {
  beforeEach(() => vi.restoreAllMocks());

  it("returns parsed JSON", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ status: "ok" }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    ));
    await expect(api("/api/health")).resolves.toEqual({ status: "ok" });
  });

  it("surfaces structured errors", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ detail: "No active workspace" }), {
        status: 404,
        headers: { "Content-Type": "application/json" },
      }),
    ));
    try {
      await api("/api/workspaces/current");
    } catch (error) {
      expect(error).toBeInstanceOf(ApiError);
      expect((error as ApiError).status).toBe(404);
    }
  });
});
