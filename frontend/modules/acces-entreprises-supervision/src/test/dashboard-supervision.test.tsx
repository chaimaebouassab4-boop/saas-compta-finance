import { fireEvent, render, screen, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { Workspace } from "@/components/workspace";
import { buildDemoPdf, demoInvoiceCatalog, demoPdfSource, organizationsFor, DEMO_KARIM_ID, DEMO_NADIA_ID } from "@/lib/demo-cabinet";

const apis = vi.hoisted(() => ({
  module1: {
    auth: { session: vi.fn(), logout: vi.fn() },
    organizations: vi.fn(),
    profile: vi.fn(),
    permissions: vi.fn(),
    supervision: vi.fn(),
    members: vi.fn(),
  },
  module3: { invoices: vi.fn() },
}));

vi.mock("@/lib/module1-api", () => ({ module1: apis.module1 }));
vi.mock("@/lib/module2-api", () => ({ module2: { upload: vi.fn(), fileUrl: vi.fn() } }));
vi.mock("@/lib/module3-api", () => ({
  module3: { invoices: apis.module3.invoices, createInvoice: vi.fn(), updateInvoice: vi.fn(), events: vi.fn(), payment: vi.fn() },
}));

function accountReady() {
  apis.module1.auth.session.mockResolvedValue({
    id: "user-fictif",
    email: "responsable@example.test",
    full_name: "Responsable Fictif",
    avatar_url: null,
  });
  apis.module1.profile.mockResolvedValue({
    id: "user-fictif",
    email: "responsable@example.test",
    full_name: "Responsable Fictif",
    avatar_url: null,
  });
  apis.module1.organizations.mockResolvedValue([
    { id: "cabinet-fictif", name: "Cabinet Fictif", kind: "accounting_firm" },
    { id: "atelier-fictif", name: "Atelier Fictif", kind: "company" },
  ]);
  apis.module3.invoices.mockResolvedValue([]);
}

describe("Tableau de bord du responsable", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("affiche le jeu démo isolé, le PDF fictif et la réinitialisation sans appeler le réseau", async () => {
    const fetchSpy = vi.fn();
    vi.stubGlobal("fetch", fetchSpy);
    render(<Workspace demo />);
    expect(await screen.findByText(/Mode démonstration/)).toBeTruthy();
    const organizations = await screen.findByLabelText("Organisation");
    expect(within(organizations).getByRole("option", { name: "Atelier Lumière · DÉMO" })).toBeTruthy();
    expect(within(organizations).getByRole("option", { name: "Cabinet Horizon · DÉMO" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "Nadia El Fassi" }).getAttribute("aria-pressed")).toBe("true");

    fireEvent.change(organizations, { target: { value: "demo-cabinet" } });
    expect(await screen.findByText("facture-fictive-horizon.pdf")).toBeTruthy();
    expect(screen.getByText("Omar Tazi")).toBeTruthy();
    expect(screen.getByText("Imprimerie Fiction")).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: "Karim Bennani" }));
    const limited = await screen.findByLabelText("Organisation");
    expect(within(limited).queryByRole("option", { name: "Cabinet Horizon · DÉMO" })).toBeNull();
    expect(screen.getByText("La liste des membres est réservée au responsable de cette organisation.")).toBeTruthy();
    expect(screen.queryByText("Omar Tazi")).toBeNull();

    fireEvent.click(screen.getByRole("button", { name: "Réinitialiser la démonstration" }));
    const restored = await screen.findByLabelText("Organisation");
    expect(within(restored).getByRole("option", { name: "Cabinet Horizon · DÉMO" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "Nadia El Fassi" }).getAttribute("aria-pressed")).toBe("true");
    expect(fetchSpy).not.toHaveBeenCalled();
    vi.unstubAllGlobals();
  });

  it("n’affiche les dossiers d’un vrai compte qu’avec les compteurs de l’API", async () => {
    accountReady();
    apis.module1.permissions.mockResolvedValue({
      manager: true,
      processor: true,
      role: "firm_manager",
    });
    apis.module1.supervision.mockResolvedValue([
      { organization_id: "cabinet-fictif", pending: 4, needs_correction: 2 },
      { organization_id: "atelier-fictif", pending: 9, needs_correction: 8 },
    ]);
    apis.module1.members.mockResolvedValue([
      {
        id: "manager-fictif",
        email: "responsable@example.test",
        full_name: "Responsable Fictif",
        avatar_url: null,
        role: "firm_manager",
      },
      {
        id: "comptable-fictif",
        email: "comptable@example.test",
        full_name: "Comptable Fictif",
        avatar_url: null,
        role: "accountant",
      },
    ]);
    render(<Workspace demo={false} />);
    const supervision = await screen.findByRole("region", { name: "Dossiers à superviser" });
    expect(within(supervision).getByText("4")).toBeTruthy();
    expect(within(supervision).getByText("2")).toBeTruthy();
    expect(within(supervision).queryByText("9")).toBeNull();
    expect(await within(supervision).findByText("Comptable Fictif")).toBeTruthy();
    expect(within(supervision).getByText("Comptable")).toBeTruthy();

    fireEvent.change(screen.getByLabelText("Organisation"), { target: { value: "atelier-fictif" } });
    expect(await within(supervision).findByText("9")).toBeTruthy();
    expect(within(supervision).getByText("8")).toBeTruthy();
    expect(within(supervision).queryByText("4")).toBeNull();
  });

  it("laisse l’écran en erreur sans inventer un zéro de dossiers", async () => {
    accountReady();
    apis.module1.supervision.mockRejectedValue(new Error("supervision indisponible"));
    render(<Workspace demo={false} />);
    expect(await screen.findByRole("alert")).toHaveTextContent("Chargement impossible");
    expect(screen.queryByText("Dossiers à traiter")).toBeNull();
    expect(screen.queryByText("Créons votre espace de travail")).toBeNull();
    expect(screen.queryByText("0,00 MAD")).toBeNull();
  });

  it("cache la liste des membres à un comptable", async () => {
    accountReady();
    apis.module1.organizations.mockResolvedValue([
      { id: "atelier-fictif", name: "Atelier Fictif", kind: "company" },
    ]);
    apis.module1.permissions.mockResolvedValue({
      manager: false,
      processor: true,
      role: "accountant",
    });
    apis.module1.supervision.mockResolvedValue([
      { organization_id: "atelier-fictif", pending: 1, needs_correction: 1 },
    ]);
    render(<Workspace demo={false} />);
    expect(
      await screen.findByText("La liste des membres est réservée au responsable de cette organisation."),
    ).toBeTruthy();
    expect(apis.module1.members).not.toHaveBeenCalled();
  });

  it("montre l’état vide lorsqu’aucune organisation n’est renvoyée", async () => {
    accountReady();
    apis.module1.organizations.mockResolvedValue([]);
    apis.module1.supervision.mockResolvedValue([]);
    render(<Workspace demo={false} />);
    expect(await screen.findByText("Créons votre espace de travail")).toBeTruthy();
    expect(screen.queryByText("Dossiers à traiter")).toBeNull();
  });
});

describe("Jeu de démonstration", () => {
  it("garde deux organisations, plusieurs statuts et un PDF qui commence par l’en-tête PDF", async () => {
    expect(organizationsFor(DEMO_NADIA_ID)).toHaveLength(2);
    expect(organizationsFor(DEMO_KARIM_ID).map((organization) => organization.id)).toEqual(["demo-atelier"]);
    const statuses = new Set(demoInvoiceCatalog().map((invoice) => invoice.status));
    expect(statuses).toEqual(
      new Set([
        "imported",
        "needs_review",
        "needs_correction",
        "validated",
        "draft",
        "issued",
        "partially_paid",
        "paid",
      ]),
    );
    expect(demoInvoiceCatalog().every((invoice) => invoice.organization_id.startsWith("demo-"))).toBe(true);
    const header = demoPdfSource();
    expect(header.startsWith("%PDF-1.4")).toBe(true);
    expect(header).toContain("Facture fictive");
    expect(buildDemoPdf().type).toBe("application/pdf");
  });
});
