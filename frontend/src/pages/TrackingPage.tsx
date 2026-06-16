import { FormEvent, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api, post, put } from "../api";
import { EmptyState, ErrorNote, Field, PageHeader, Status } from "../components";
import type { SourceFolder, TrackingSpec } from "../types";

const TRACK_TYPES = ["experiment_result", "experiment_config", "meeting_note", "other"];

export default function TrackingPage() {
  const client = useQueryClient();
  const [name, setName] = useState("");
  const [folderId, setFolderId] = useState("");
  const [pattern, setPattern] = useState("results/**/*.csv");
  const [trackType, setTrackType] = useState(TRACK_TYPES[0]);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [testResult, setTestResult] = useState<string[]>([]);
  const specs = useQuery({
    queryKey: ["tracking-specs"],
    queryFn: () => api<TrackingSpec[]>("/api/tracking-specs"),
  });
  const folders = useQuery({
    queryKey: ["source-folders"],
    queryFn: () => api<SourceFolder[]>("/api/source-folders"),
  });
  const save = useMutation({
    mutationFn: () => {
      const payload = {
        name,
        source_folder_id: folderId || null,
        source_pattern: pattern,
        track_type: trackType,
      };
      return editingId
        ? put<TrackingSpec>(`/api/tracking-specs/${editingId}`, payload)
        : post<TrackingSpec>("/api/tracking-specs", payload);
    },
    onSuccess: () => {
      setName("");
      setEditingId(null);
      void client.invalidateQueries({ queryKey: ["tracking-specs"] });
    },
  });
  const test = useMutation({
    mutationFn: () => post<{ matches: string[] }>("/api/tracking-specs/test", {
      source_folder_id: folderId,
      source_pattern: pattern,
    }),
    onSuccess: (data) => setTestResult(data.matches),
  });
  const sync = useMutation({
    mutationFn: (id: string) => post(`/api/tracking-specs/${id}/sync`, {}),
  });
  const archive = useMutation({
    mutationFn: (id: string) => api(`/api/tracking-specs/${id}`, { method: "DELETE" }),
    onSuccess: () => client.invalidateQueries({ queryKey: ["tracking-specs"] }),
  });

  function submit(event: FormEvent) {
    event.preventDefault();
    save.mutate();
  }

  function edit(spec: TrackingSpec) {
    setEditingId(spec.id);
    setName(spec.name);
    setFolderId(spec.source_folder_id ?? "");
    setPattern(spec.source_pattern);
    setTrackType(spec.track_type);
  }

  return (
    <>
      <PageHeader
        eyebrow="Tracking rules"
        title="Define what deserves attention."
        description="Patterns turn low-level file changes into reviewable workspace suggestions."
      />
      <div className="two-column">
        <form className="editor" onSubmit={submit}>
          <h2>{editingId ? "Edit tracking spec" : "New tracking spec"}</h2>
          <Field label="Name">
            <input value={name} onChange={(event) => setName(event.target.value)} required />
          </Field>
          <Field label="Source folder">
            <select value={folderId} onChange={(event) => setFolderId(event.target.value)} required>
              <option value="">Select folder</option>
              {folders.data?.map((folder) => <option key={folder.id} value={folder.id}>{folder.name}</option>)}
            </select>
          </Field>
          <Field label="Glob pattern">
            <input value={pattern} onChange={(event) => setPattern(event.target.value)} required />
          </Field>
          <Field label="Track type">
            <select value={trackType} onChange={(event) => setTrackType(event.target.value)}>
              {TRACK_TYPES.map((value) => <option key={value}>{value}</option>)}
            </select>
          </Field>
          <ErrorNote error={save.error || test.error} />
          <div className="button-row">
            <button className="primary" disabled={save.isPending}>
              {editingId ? "Save changes" : "Create spec"}
            </button>
            <button type="button" onClick={() => test.mutate()} disabled={!folderId || test.isPending}>Test pattern</button>
            {editingId ? (
              <button type="button" onClick={() => { setEditingId(null); setName(""); }}>Cancel</button>
            ) : null}
          </div>
          {testResult.length ? (
            <div className="test-result">
              <strong>{testResult.length} matches</strong>
              {testResult.slice(0, 6).map((path) => <code key={path}>{path}</code>)}
            </div>
          ) : null}
        </form>
        <section className="list-section">
          <div className="section-heading"><h2>Active specifications</h2></div>
          {specs.data?.map((spec) => (
            <article className="spec-row" key={spec.id}>
              <div>
                <div className="row-title">
                  <h3>{spec.name}</h3>
                  <Status value={spec.status} />
                </div>
                <code>{spec.source_pattern}</code>
                <p>{spec.track_type}</p>
              </div>
              <div className="row-actions">
                <button onClick={() => edit(spec)}>Edit</button>
                <button onClick={() => sync.mutate(spec.id)}>Sync baseline</button>
                <button className="quiet-danger" onClick={() => archive.mutate(spec.id)}>Archive</button>
              </div>
            </article>
          ))}
          {!specs.data?.length ? <EmptyState>No tracking specs yet.</EmptyState> : null}
        </section>
      </div>
    </>
  );
}
