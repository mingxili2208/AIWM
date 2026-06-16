import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { EmptyState, PageHeader, Status } from "../components";

describe("shared UI", () => {
  it("renders page hierarchy and status", () => {
    render(
      <>
        <PageHeader eyebrow="Review" title="Human gate" description="Confirm state." />
        <Status value="pending" />
        <EmptyState>Nothing here.</EmptyState>
      </>,
    );
    expect(screen.getByRole("heading", { name: "Human gate" })).toBeInTheDocument();
    expect(screen.getByText("pending")).toBeInTheDocument();
    expect(screen.getByText("Nothing here.")).toBeInTheDocument();
  });
});

