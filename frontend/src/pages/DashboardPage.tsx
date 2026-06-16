import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";

import { api } from "../api";
import { EmptyState, ErrorNote, PageHeader } from "../components";
import type { DashboardSummary } from "../types";

const metrics = [
  ["active_projects", "Active projects", "/objects"],
  ["pending_reviews", "Pending review", "/review"],
  ["recent_changes", "Changes / 7 days", "/workspace"],
  ["open_tasks", "Open tasks", "/objects"],
] as const;

export default function DashboardPage() {
  const query = useQuery({
    queryKey: ["dashboard"],
    queryFn: () => api<DashboardSummary>("/api/dashboard/summary"),
  });

  return (
    <>
      <PageHeader
        eyebrow="Workspace state"
        title="What changed, and what needs your judgment?"
        description="A compact view of confirmed state and work waiting at the review gate."
      />
      <ErrorNote error={query.error} />
      <section className="metric-grid" aria-label="Workspace metrics">
        {metrics.map(([key, label, href]) => (
          <Link className="metric" to={href} key={key}>
            <strong>{query.data?.[key] ?? "—"}</strong>
            <span>{label}</span>
          </Link>
        ))}
      </section>
      <section className="section">
        <div className="section-heading">
          <div>
            <span className="eyebrow">Recent confirmation</span>
            <h2>Latest checkpoints</h2>
          </div>
        </div>
        {query.data?.latest_checkpoints.length ? (
          <div className="timeline">
            {query.data.latest_checkpoints.map((checkpoint) => (
              <article key={checkpoint.id}>
                <time>{new Date(checkpoint.created_at).toLocaleString()}</time>
                <h3>{checkpoint.summary}</h3>
                <p>{checkpoint.scope_type}</p>
              </article>
            ))}
          </div>
        ) : (
          <EmptyState>No checkpoints have been confirmed yet.</EmptyState>
        )}
      </section>
    </>
  );
}

