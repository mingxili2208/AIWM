import { FormEvent, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api, post } from "../api";
import { EmptyState, ErrorNote, Field, PageHeader, Status } from "../components";
import type { ScanResult, SourceFile, SourceFolder } from "../types";

export default function WorkspacePage() {
  const client = useQueryClient();
  const [selected, setSelected] = useState<string | null>(null);
  const [lastScan, setLastScan] = useState<ScanResult | null>(null);
  const [name, setName] = useState("");
  const [path, setPath] = useState("");
  const folders = useQuery({
    queryKey: ["source-folders"],
    queryFn: () => api<SourceFolder[]>("/api/source-folders"),
  });
  const files = useQuery({
    queryKey: ["source-files", selected],
    queryFn: () => api<SourceFile[]>(`/api/source-folders/${selected}/files`),
    enabled: Boolean(selected),
  });
  const create = useMutation({
    mutationFn: () => post<SourceFolder>("/api/source-folders", { name, path }),
    onSuccess: (folder) => {
      setName("");
      setPath("");
      setSelected(folder.id);
      void client.invalidateQueries({ queryKey: ["source-folders"] });
    },
  });
  const scan = useMutation({
    mutationFn: (id: string) => post<ScanResult>(`/api/source-folders/${id}/scan`, {}),
    onSuccess: (result) => {
      setLastScan(result);
      void Promise.all([
        client.invalidateQueries({ queryKey: ["source-folders"] }),
        client.invalidateQueries({ queryKey: ["source-files"] }),
        client.invalidateQueries({ queryKey: ["dashboard"] }),
      ]);
    },
  });

  function submit(event: FormEvent) {
    event.preventDefault();
    create.mutate();
  }

  return (
    <>
      <PageHeader
        eyebrow="Source index"
        title="Observe the real files."
        description="Folders remain read-only. Scans establish a baseline, then record only meaningful changes."
      />
      <div className="workspace-layout">
        <section className="source-panel">
          <form className="inline-form" onSubmit={submit}>
            <h2>Add source folder</h2>
            <Field label="Name">
              <input value={name} onChange={(event) => setName(event.target.value)} required />
            </Field>
            <Field label="Absolute path">
              <input value={path} onChange={(event) => setPath(event.target.value)} required />
            </Field>
            <ErrorNote error={create.error} />
            <button className="primary" disabled={create.isPending}>Add folder</button>
          </form>
          <div className="source-list">
            {folders.data?.map((folder) => (
              <button
                key={folder.id}
                className={selected === folder.id ? "selected" : ""}
                onClick={() => setSelected(folder.id)}
              >
                <div>
                  <strong>{folder.name}</strong>
                  <small>{folder.path}</small>
                </div>
                <span>{folder.file_count}</span>
              </button>
            ))}
          </div>
        </section>
        <section className="file-panel">
          {selected ? (
            <>
              <div className="section-heading">
                <div>
                  <span className="eyebrow">Indexed files</span>
                  <h2>{files.data?.length ?? 0} records</h2>
                </div>
                <button className="primary" onClick={() => scan.mutate(selected)} disabled={scan.isPending}>
                  {scan.isPending ? "Scanning..." : "Scan now"}
                </button>
              </div>
              <ErrorNote error={scan.error || files.error} />
              {lastScan ? (
                <div className="scan-summary" role="status">
                  <strong>{lastScan.baseline ? "Baseline established" : "Scan complete"}</strong>
                  <span>{lastScan.scanned} scanned</span>
                  <span>{lastScan.added} added</span>
                  <span>{lastScan.modified} modified</span>
                  <span>{lastScan.deleted} deleted</span>
                  <span>{lastScan.review_items_created} reviews</span>
                </div>
              ) : null}
              <div className="table">
                {files.data?.map((file) => (
                  <div className="table-row" key={file.id}>
                    <div>
                      <strong>{file.relative_path}</strong>
                      <small>{file.size?.toLocaleString() ?? 0} bytes · {file.hash?.slice(0, 10)}</small>
                    </div>
                    <Status value={file.status} />
                  </div>
                ))}
              </div>
              {!files.data?.length ? <EmptyState>Run the first scan to establish a baseline.</EmptyState> : null}
            </>
          ) : (
            <EmptyState>Select a source folder to inspect its index.</EmptyState>
          )}
        </section>
      </div>
    </>
  );
}
