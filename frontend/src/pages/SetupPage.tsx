import { FormEvent, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";

import { post } from "../api";
import { ErrorNote, Field } from "../components";
import type { Workspace } from "../types";

export default function SetupPage() {
  const client = useQueryClient();
  const [mode, setMode] = useState<"create" | "open">("create");
  const [name, setName] = useState("Research workspace");
  const [rootPath, setRootPath] = useState("");
  const mutation = useMutation({
    mutationFn: () =>
      mode === "create"
        ? post<Workspace>("/api/workspaces", { name, root_path: rootPath })
        : post<Workspace>("/api/workspaces/open", { root_path: rootPath }),
    onSuccess: (workspace) => client.setQueryData(["workspace"], workspace),
  });

  function submit(event: FormEvent) {
    event.preventDefault();
    mutation.mutate();
  }

  return (
    <main className="setup-page">
      <section className="setup-intro">
        <span className="eyebrow">P0 / local first</span>
        <h1>Keep the work visible without letting automation rewrite the truth.</h1>
        <p>
          Index source folders, review meaningful changes, and confirm the state
          of long-running research from one calm workspace.
        </p>
        <div className="principles">
          <span>Sources stay read-only</span>
          <span>Every suggestion is reviewed</span>
          <span>SQLite stays local</span>
        </div>
      </section>
      <form className="setup-form" onSubmit={submit}>
        <div className="segmented">
          <button type="button" className={mode === "create" ? "active" : ""} onClick={() => setMode("create")}>
            Create
          </button>
          <button type="button" className={mode === "open" ? "active" : ""} onClick={() => setMode("open")}>
            Open existing
          </button>
        </div>
        <h2>{mode === "create" ? "Create a workspace" : "Open a workspace"}</h2>
        {mode === "create" ? (
          <Field label="Workspace name">
            <input value={name} onChange={(event) => setName(event.target.value)} required />
          </Field>
        ) : null}
        <Field label="Local root path">
          <input
            value={rootPath}
            onChange={(event) => setRootPath(event.target.value)}
            placeholder="/home/you/research"
            required
          />
        </Field>
        <ErrorNote error={mutation.error} />
        <button className="primary" disabled={mutation.isPending}>
          {mutation.isPending ? "Preparing..." : mode === "create" ? "Create workspace" : "Open workspace"}
        </button>
      </form>
    </main>
  );
}

