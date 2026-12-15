import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { Workspace } from "@/components/workspace";

const apis = vi.hoisted(() => ({
  module1: {
    auth: { session: vi.fn(), logout: vi.fn() },
    organizations: vi.fn(),
    profile: vi.fn(),
    permissions: vi.fn(),
    supervision: vi.fn(),
    members: vi.fn(),
  },
  module2: { upload: vi.fn(), fileUrl: vi.fn() },
  module3: {
    invoices: vi.fn(),
    createInvoice: vi.fn(),
    updateInvoice: vi.fn(),
    events: vi.fn(),
    payment: vi.fn(),
  },
}));

vi.mock("@/lib/module1-api", () => ({ module1: apis.module1 }));
vi.mock("@/lib/module2-api", () => ({ module2: apis.module2 }));
vi.mock("@/lib/module3-api", () => ({ module3: apis.module3 }));

describe("PostgreSQL-backed workspace", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    apis.module1.auth.session.mockResolvedValue({
      id: "user-test",
      email: "user@example.test",
      full_name: "Compte de test",
      avatar_url: null,
    });
    apis.module1.organizations.mockResolvedValue([
      { id: "org-test", name: "Organisation de test", kind: "company" },
    ]);
    apis.module1.profile.mockResolvedValue({ full_name: "Compte de test", avatar_url: null });
    apis.module1.permissions.mockResolvedValue({
      manager: true,
      processor: true,
      role: "company_owner",
    });
    apis.module1.supervision.mockResolvedValue([
      { organization_id: "org-test", pending: 0, needs_correction: 0 },
    ]);
    apis.module1.members.mockResolvedValue([]);
    apis.module2.upload.mockResolvedValue({
      document_id: "document-test",
      filename: "facture-test.pdf",
      status: "uploaded",
    });
    apis.module3.invoices.mockResolvedValue([]);
    apis.module3.createInvoice.mockImplementation(async (invoice) => ({
      ...invoice,
      id: "invoice-test",
      created_by: "user-test",
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      paid_amount: 0,
      validated_by: null,
      validated_at: null,
    }));
  });

  it("uses the backend identity for PDF upload and invoice creation", async () => {
    render(<Workspace demo={false} />);
    fireEvent.click(await screen.findByRole("button", { name: /Importer des pièces/ }));
    fireEvent.change(screen.getByLabelText("Importer des factures"), {
      target: {
        files: [new File(["fichier fictif"], "facture-test.pdf", { type: "application/pdf" })],
      },
    });

    await screen.findByText(/1 pièce\(s\) importée\(s\)/);
    expect(apis.module2.upload).toHaveBeenCalledWith(
      "org-test",
      expect.objectContaining({ name: "facture-test.pdf", type: "application/pdf" }),
    );
    expect(apis.module3.createInvoice).toHaveBeenCalledWith(
      expect.objectContaining({
        organization_id: "org-test",
        document_path: "document-test",
        document_name: "facture-test.pdf",
        created_by: "user-test",
      }),
    );
    await waitFor(() => expect(apis.module1.auth.session).toHaveBeenCalled());
  });
});
