import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api, post } from "../api";
import { EmptyState, ErrorNote, PageHeader, Status } from "../components";
import type { ReviewContext, ReviewItem } from "../types";

const TABS = ["pending", "accepted", "rejected", "conflict"];

export default function ReviewPage() {
  const client = useQueryClient();
  const [status, setStatus] = useState("pending");
  const [selected, setSelected] = useState<ReviewItem | null>(null);
  const [payload, setPayload] = useState("{}");
  const reviews = useQuery({
    queryKey: ["review-items", status],
    queryFn: () => api<ReviewItem[]>(`/api/review-items?status=${status}`),
  });
  const context = useQuery({
    queryKey: ["review-context", selected?.id],
    queryFn: () => api<ReviewContext>(`/api/review-items/${selected?.id}/context`),
    enabled: Boolean(selected),
  });
  useEffect(() => {
    setSelected(null);
  }, [status]);
  const action = useMutation({
    mutationFn: ({ id, kind }: { id: string; kind: string }) => {
      const body = kind === "accept"
        ? { proposed_payload: JSON.parse(payload) }
        : { comment: kind === "conflict" ? "Marked as conflict by reviewer" : null };
      return post(`/api/review-items/${id}/${kind}`, body);
    },
    onSuccess: () => {
      setSelected(null);
      void Promise.all([
        client.invalidateQueries({ queryKey: ["review-items"] }),
        client.invalidateQueries({ queryKey: ["dashboard"] }),
        client.invalidateQueries({ queryKey: ["objects"] }),
      ]);
    },
  });

  function choose(item: ReviewItem) {
    setSelected(item);
    setPayload(JSON.stringify(JSON.parse(item.proposed_payload), null, 2));
  }

  return (
    <>
      <PageHeader
        eyebrow="Human gate"
        title="Nothing becomes fact by accident."
        description="Inspect the source evidence, edit the proposal, then accept, reject, or flag a conflict."
      />
      <div className="tabs">
        {TABS.map((tab) => (
          <button className={status === tab ? "active" : ""} onClick={() => setStatus(tab)} key={tab}>
            {tab}
          </button>
        ))}
      </div>
      <div className="review-layout">
        <section className="review-list">
          {reviews.data?.map((item) => (
            <button className={selected?.id === item.id ? "selected" : ""} key={item.id} onClick={() => choose(item)}>
              <div>
                <span className="eyebrow">{item.suggestion_type}</span>
                <strong>{item.title}</strong>
                <small>{new Date(item.created_at).toLocaleString()}</small>
              </div>
              <Status value={item.status} />
            </button>
          ))}
          {!reviews.data?.length ? <EmptyState>No {status} review items.</EmptyState> : null}
        </section>
        <section className="review-detail">
          {selected ? (
            <>
              <div className="section-heading">
                <div>
                  <span className="eyebrow">Proposed update</span>
                  <h2>{selected.title}</h2>
                </div>
                <Status value={selected.risk_level} />
              </div>
              <div className="source-context">
                <div>
                  <span>Source</span>
                  <strong>{context.data?.relative_path ?? "Loading..."}</strong>
                  <small>{context.data?.source_path}</small>
                </div>
                <div>
                  <span>Change</span>
                  <strong>{context.data?.change_type ?? "—"}</strong>
                  <small>{context.data?.suggestion_hash?.slice(0, 16) ?? "deleted source"}</small>
                </div>
              </div>
              <textarea
                className="json-editor"
                value={payload}
                onChange={(event) => setPayload(event.target.value)}
                spellCheck={false}
                readOnly={selected.status !== "pending"}
              />
              <ErrorNote error={action.error} />
              {selected.status === "pending" ? (
                <div className="button-row">
                  <button className="primary" onClick={() => action.mutate({ id: selected.id, kind: "accept" })}>Accept update</button>
                  <button onClick={() => action.mutate({ id: selected.id, kind: "reject" })}>Reject</button>
                  <button className="quiet-danger" onClick={() => action.mutate({ id: selected.id, kind: "conflict" })}>Conflict</button>
                </div>
              ) : null}
            </>
          ) : (
            <EmptyState>Select an item to inspect the proposed payload.</EmptyState>
          )}
        </section>
      </div>
    </>
  );
}
