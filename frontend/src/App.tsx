import { useQuery } from "@tanstack/react-query";
import { NavLink, Navigate, Route, Routes } from "react-router-dom";

import { api, ApiError } from "./api";
import type { Workspace } from "./types";
import DashboardPage from "./pages/DashboardPage";
import ObjectsPage from "./pages/ObjectsPage";
import ReviewPage from "./pages/ReviewPage";
import SetupPage from "./pages/SetupPage";
import TrackingPage from "./pages/TrackingPage";
import WorkspacePage from "./pages/WorkspacePage";

const nav = [
  ["/", "Overview"],
  ["/workspace", "Workspace"],
  ["/tracking", "Tracking"],
  ["/review", "Review"],
  ["/objects", "Objects"],
];

export default function App() {
  const workspace = useQuery({
    queryKey: ["workspace"],
    queryFn: () => api<Workspace>("/api/workspaces/current"),
  });

  if (workspace.isLoading) {
    return <div className="boot-screen">Opening workspace...</div>;
  }
  if (
    workspace.error instanceof ApiError &&
    workspace.error.status === 404
  ) {
    return <SetupPage />;
  }
  if (workspace.isError) {
    return <div className="boot-screen">Backend unavailable. Start the API on port 8765.</div>;
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark">P0</span>
          <div>
            <strong>Workspace Monitor</strong>
            <small>Observe. Review. Confirm.</small>
          </div>
        </div>
        <nav>
          {nav.map(([to, label]) => (
            <NavLink key={to} to={to} end={to === "/"}>
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>
        <div className="workspace-identity">
          <span>Active workspace</span>
          <strong>{workspace.data?.name}</strong>
          <small title={workspace.data?.root_path}>{workspace.data?.root_path}</small>
        </div>
      </aside>
      <main className="main-content">
        <Routes>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/workspace" element={<WorkspacePage />} />
          <Route path="/tracking" element={<TrackingPage />} />
          <Route path="/review" element={<ReviewPage />} />
          <Route path="/objects" element={<ObjectsPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </div>
  );
}

