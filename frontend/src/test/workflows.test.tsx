import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import ObjectsPage from "../pages/ObjectsPage";
import ReviewPage from "../pages/ReviewPage";
import TrackingPage from "../pages/TrackingPage";
import WorkspacePage from "../pages/WorkspacePage";

function json(data: unknown, status = 200) {
  return Promise.resolve(
    new Response(JSON.stringify(data), {
      status,
      headers: { "Content-Type": "application/json" },
    }),
  );
}

function renderPage(node: React.ReactNode) {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
        {node}
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe("page workflows", () => {
  beforeEach(() => vi.restoreAllMocks());

  it("scans a selected source folder and shows the summary", async () => {
    vi.stubGlobal("fetch", vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      if (url.endsWith("/api/source-folders/folder-1/scan") && init?.method === "POST") {
        return json({ baseline: true, scanned: 2, added: 0, modified: 0, deleted: 0, review_items_created: 0 });
      }
      if (url.endsWith("/api/source-folders/folder-1/files")) {
        return json([]);
      }
      return json([{ id: "folder-1", name: "Source", path: "/tmp/source", status: "active", last_scanned_at: null, file_count: 0 }]);
    }));
    renderPage(<WorkspacePage />);
    fireEvent.click(await screen.findByText("Source"));
    fireEvent.click(await screen.findByRole("button", { name: "Scan now" }));
    expect(await screen.findByText("Baseline established")).toBeInTheDocument();
    expect(screen.getByText("2 scanned")).toBeInTheDocument();
  });

  it("creates a tracking specification", async () => {
    const fetchMock = vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      if (url.endsWith("/api/tracking-specs") && init?.method === "POST") {
        return json({
          id: "spec-1",
          name: "Results",
          source_folder_id: "folder-1",
          source_pattern: "results/**/*.csv",
          track_type: "experiment_result",
          linked_object_type: null,
          linked_object_id: null,
          monitor_goal: null,
          review_required: 1,
          status: "active",
        });
      }
      if (url.endsWith("/api/source-folders")) {
        return json([{ id: "folder-1", name: "Source", path: "/tmp/source", status: "active", last_scanned_at: null, file_count: 0 }]);
      }
      return json([]);
    });
    vi.stubGlobal("fetch", fetchMock);
    renderPage(<TrackingPage />);
    await userEvent.type(screen.getByLabelText("Name"), "Results");
    await userEvent.selectOptions(await screen.findByLabelText("Source folder"), "folder-1");
    await userEvent.click(screen.getByRole("button", { name: "Create spec" }));
    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledWith(
        "/api/tracking-specs",
        expect.objectContaining({ method: "POST" }),
      );
    });
  });

  it("accepts a review payload", async () => {
    const review = {
      id: "review-1",
      title: "New result",
      suggestion_type: "experiment_result_update",
      proposed_payload: JSON.stringify({ title: "Baseline", result_path: "/tmp/result.csv" }),
      source_hash: "abc",
      risk_level: "medium",
      status: "pending",
      human_comment: null,
      created_at: "2026-06-15T00:00:00Z",
    };
    const fetchMock = vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      if (url.endsWith("/context")) {
        return json({ relative_path: "results/result.csv", source_path: "/tmp/result.csv", change_type: "added", suggestion_hash: "abc" });
      }
      if (url.endsWith("/accept") && init?.method === "POST") {
        return json({ review_item: { ...review, status: "accepted" }, target_object: { id: "experiment-1" } });
      }
      return json([review]);
    });
    vi.stubGlobal("fetch", fetchMock);
    renderPage(<ReviewPage />);
    fireEvent.click(await screen.findByText("New result"));
    expect(await screen.findByText("results/result.csv")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Accept update" }));
    await waitFor(() => expect(fetchMock).toHaveBeenCalledWith(
      "/api/review-items/review-1/accept",
      expect.objectContaining({ method: "POST" }),
    ));
  });

  it("creates a confirmed project", async () => {
    const fetchMock = vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
      if (init?.method === "POST") {
        return json({ id: "project-1", title: "SafeBench", current_status: "active" });
      }
      return json([]);
    });
    vi.stubGlobal("fetch", fetchMock);
    renderPage(<ObjectsPage />);
    await userEvent.type(screen.getByLabelText("Title"), "SafeBench");
    await userEvent.click(screen.getByRole("button", { name: "Create project" }));
    await waitFor(() => expect(fetchMock).toHaveBeenCalledWith(
      "/api/projects",
      expect.objectContaining({ method: "POST" }),
    ));
  });
});
