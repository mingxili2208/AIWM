import { FormEvent, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api, post, put } from "../api";
import { EmptyState, ErrorNote, Field, PageHeader, Status } from "../components";
import type { WorkspaceObject } from "../types";

const KINDS = ["projects", "experiments", "tasks", "checkpoints"] as const;
type Kind = typeof KINDS[number];

function defaultPayload(kind: Kind, title: string) {
  if (kind === "checkpoints") return { scope_type: "workspace", summary: title };
  return { title };
}

export default function ObjectsPage() {
  const client = useQueryClient();
  const [kind, setKind] = useState<Kind>("projects");
  const [title, setTitle] = useState("");
  const [editing, setEditing] = useState<WorkspaceObject | null>(null);
  const [draft, setDraft] = useState("{}");
  const query = useQuery({
    queryKey: ["objects", kind],
    queryFn: () => api<WorkspaceObject[]>(`/api/${kind}`),
  });
  const create = useMutation({
    mutationFn: () => post<WorkspaceObject>(`/api/${kind}`, defaultPayload(kind, title)),
    onSuccess: () => {
      setTitle("");
      void Promise.all([
        client.invalidateQueries({ queryKey: ["objects", kind] }),
        client.invalidateQueries({ queryKey: ["dashboard"] }),
      ]);
    },
  });
  const update = useMutation({
    mutationFn: () => put<WorkspaceObject>(
      `/api/${kind}/${String(editing?.id)}`,
      JSON.parse(draft),
    ),
    onSuccess: () => {
      setEditing(null);
      void Promise.all([
        client.invalidateQueries({ queryKey: ["objects", kind] }),
        client.invalidateQueries({ queryKey: ["dashboard"] }),
      ]);
    },
  });

  function submit(event: FormEvent) {
    event.preventDefault();
    create.mutate();
  }

  function beginEdit(item: WorkspaceObject) {
    const editable = Object.fromEntries(
      Object.entries(item).filter(([key]) => !["id", "workspace_id", "created_at", "updated_at"].includes(key)),
    );
    setEditing(item);
    setDraft(JSON.stringify(editable, null, 2));
  }

  return (
    <>
      <PageHeader
        eyebrow="Confirmed state"
        title="The durable view of the work."
        description="Projects, experiments, tasks, and checkpoints only change through explicit user action."
      />
      <div className="tabs">
        {KINDS.map((value) => (
          <button className={kind === value ? "active" : ""} onClick={() => setKind(value)} key={value}>
            {value}
          </button>
        ))}
      </div>
      <div className="objects-toolbar">
        <form onSubmit={submit}>
          <Field label={kind === "checkpoints" ? "Checkpoint summary" : "Title"}>
            <input value={title} onChange={(event) => setTitle(event.target.value)} required />
          </Field>
          <button className="primary" disabled={create.isPending}>Create {kind.slice(0, -1)}</button>
        </form>
      </div>
      <ErrorNote error={create.error || query.error} />
      {editing ? (
        <section className="object-editor">
          <div className="section-heading">
            <div>
              <span className="eyebrow">Edit confirmed object</span>
              <h2>{String(editing.title ?? editing.summary)}</h2>
            </div>
            <button onClick={() => setEditing(null)}>Close</button>
          </div>
          <textarea
            className="json-editor"
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            spellCheck={false}
          />
          <ErrorNote error={update.error} />
          <button className="primary" onClick={() => update.mutate()} disabled={update.isPending}>
            Save confirmed state
          </button>
        </section>
      ) : null}
      <section className="object-list">
        {query.data?.map((item) => (
          <article key={String(item.id)}>
            <div>
              <span className="eyebrow">{kind.slice(0, -1)}</span>
              <h2>{String(item.title ?? item.summary)}</h2>
              <p>{String(item.current_goal ?? item.result_summary ?? item.notes ?? item.current_state ?? "No additional context yet.")}</p>
            </div>
            <div className="row-actions">
              {item.status ? <Status value={String(item.status)} /> : null}
              <button onClick={() => beginEdit(item)}>Edit</button>
            </div>
          </article>
        ))}
        {!query.data?.length ? <EmptyState>No confirmed {kind} yet.</EmptyState> : null}
      </section>
    </>
  );
}
