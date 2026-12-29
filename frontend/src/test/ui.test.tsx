import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { StatusBadge } from "@/components/StatusBadge";
import { ERDiagram } from "@/components/ERDiagram";
import LoginPage from "@/app/login/page";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn() }),
}));

describe("CareModel UI", () => {
  it("renders login and demo credentials", () => {
    render(<LoginPage />);
    expect(screen.getByText("Sign in to CareModel AI")).toBeInTheDocument();
    expect(screen.getByDisplayValue("demo@caremodel.ai")).toBeInTheDocument();
  });

  it("renders workflow status badges", () => {
    render(<StatusBadge status="requires_human_review" />);
    expect(screen.getByText("requires human review")).toBeInTheDocument();
  });

  it("renders an ER diagram from structured model data", () => {
    render(
      <ERDiagram
        entities={[
          { name: "Patient", description: "Patient record", attributes: [{ name: "patient_id", data_type: "VARCHAR(36)", is_primary_key: true }] },
          { name: "Appointment", description: "Visit", attributes: [{ name: "appointment_id", data_type: "VARCHAR(36)", is_primary_key: true }] },
        ]}
        relationships={[{ from_entity: "Patient", to_entity: "Appointment", cardinality: "one-to-many" }]}
      />
    );
    expect(screen.getByText("Patient")).toBeInTheDocument();
    expect(screen.getByText("Appointment")).toBeInTheDocument();
    expect(screen.getByText(/structured model/)).toBeInTheDocument();
  });
});
