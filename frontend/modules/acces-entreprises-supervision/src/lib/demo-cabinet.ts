import { blankInvoice, demoInvoices, totals, type Invoice } from "@/lib/finance";

/** Identifiants réservés au mode démo. Aucun de ces objets n’est envoyé à une API. */
export const DEMO_ATELIER_ID = "demo-atelier";
export const DEMO_CABINET_ID = "demo-cabinet";
export const DEMO_NADIA_ID = "demo-nadia";
export const DEMO_KARIM_ID = "demo-karim";
export const DEMO_PDF_INVOICE_ID = "demo-pdf-horizon";

export type DemoAccount = { id: string; full_name: string; email: string };
export type DemoOrganization = {
  id: string;
  name: string;
  kind: "company" | "accounting_firm";
};
export type DemoMembership = {
  organization_id: string;
  user_id: string;
  email: string;
  full_name: string;
  role: "company_owner" | "firm_manager" | "accountant";
};

export const demoAccounts: DemoAccount[] = [
  {
    id: DEMO_NADIA_ID,
    full_name: "Nadia El Fassi",
    email: "nadia.elfassi@demo.invalid",
  },
  {
    id: DEMO_KARIM_ID,
    full_name: "Karim Bennani",
    email: "karim.bennani@demo.invalid",
  },
];

export const demoOrganizations: DemoOrganization[] = [
  { id: DEMO_ATELIER_ID, name: "Atelier Lumière · DÉMO", kind: "company" },
  { id: DEMO_CABINET_ID, name: "Cabinet Horizon · DÉMO", kind: "accounting_firm" },
];

export const demoMemberships: DemoMembership[] = [
  {
    organization_id: DEMO_ATELIER_ID,
    user_id: DEMO_NADIA_ID,
    email: "nadia.elfassi@demo.invalid",
    full_name: "Nadia El Fassi",
    role: "company_owner",
  },
  {
    organization_id: DEMO_CABINET_ID,
    user_id: DEMO_NADIA_ID,
    email: "nadia.elfassi@demo.invalid",
    full_name: "Nadia El Fassi",
    role: "firm_manager",
  },
  {
    organization_id: DEMO_ATELIER_ID,
    user_id: DEMO_KARIM_ID,
    email: "karim.bennani@demo.invalid",
    full_name: "Karim Bennani",
    role: "accountant",
  },
  {
    organization_id: DEMO_CABINET_ID,
    user_id: "demo-omar",
    email: "omar.tazi@demo.invalid",
    full_name: "Omar Tazi",
    role: "accountant",
  },
];

const stableAtelierIds: Record<string, string> = {
  "FV-042": "demo-fv-042",
  "FA-018": "demo-fa-018",
  "FV-041": "demo-fv-041",
};

function catalogInvoice(
  organizationId: string,
  id: string,
  kind: Invoice["kind"],
  number: string,
  counterparty: string,
  amount: number,
  status: Invoice["status"],
  paidAmount = 0,
  documentName: string | null = null,
): Invoice {
  const lines = [
    {
      description: "Prestation fictive de démonstration",
      quantity: 1,
      unit_price: amount,
      tax_rate: 20,
    },
  ];
  return {
    ...blankInvoice(organizationId, kind, DEMO_NADIA_ID),
    id,
    invoice_number: number,
    counterparty_name: counterparty,
    ...totals(lines),
    extracted_fields: lines,
    status,
    paid_amount: paidAmount,
    document_name: documentName,
    document_path: documentName ? "demo-pdf" : null,
    notes: "Jeu fictif du mode démonstration. Aucune extraction automatique.",
    extraction_mode: "manual",
  };
}

/** Copie neuve à chaque appel, pour qu’une réinitialisation reparte du jeu d’origine. */
export function demoInvoiceCatalog(): Invoice[] {
  const atelier = demoInvoices().map((invoice) => ({
    ...invoice,
    id: stableAtelierIds[invoice.invoice_number] ?? invoice.id,
    organization_id: DEMO_ATELIER_ID,
    created_by: DEMO_NADIA_ID,
    notes: "Jeu fictif du mode démonstration. Aucune extraction automatique.",
    extraction_mode: "manual",
  }));
  const cabinet = [
    catalogInvoice(
      DEMO_CABINET_ID,
      DEMO_PDF_INVOICE_ID,
      "purchase",
      "FA-DEMO-PDF",
      "Papeterie Fiction",
      640,
      "needs_review",
      0,
      "facture-fictive-horizon.pdf",
    ),
    catalogInvoice(DEMO_CABINET_ID, "demo-cab-imported", "purchase", "FA-DEMO-01", "Fournitures Fiction", 3100, "imported"),
    catalogInvoice(
      DEMO_CABINET_ID,
      "demo-cab-correction",
      "purchase",
      "FA-DEMO-02",
      "Imprimerie Fiction",
      890,
      "needs_correction",
    ),
    catalogInvoice(DEMO_CABINET_ID, "demo-cab-draft", "sale", "FV-DEMO-03", "Client Brouillon", 1200, "draft"),
    catalogInvoice(DEMO_CABINET_ID, "demo-cab-validated", "purchase", "FA-DEMO-04", "Studio Validé", 4500, "validated"),
    catalogInvoice(
      DEMO_CABINET_ID,
      "demo-cab-partial",
      "sale",
      "FV-DEMO-05",
      "Client Partiel",
      8000,
      "partially_paid",
      1000,
    ),
  ];
  return [...atelier, ...cabinet];
}

export function membershipFor(accountId: string, organizationId: string) {
  return demoMemberships.find(
    (membership) =>
      membership.user_id === accountId && membership.organization_id === organizationId,
  );
}

export function organizationsFor(accountId: string) {
  const ids = new Set(
    demoMemberships
      .filter((membership) => membership.user_id === accountId)
      .map((membership) => membership.organization_id),
  );
  return demoOrganizations.filter((organization) => ids.has(organization.id));
}

export function membersFor(organizationId: string) {
  return demoMemberships
    .filter((membership) => membership.organization_id === organizationId)
    .map((membership) => ({
      id: membership.user_id,
      email: membership.email,
      full_name: membership.full_name,
      avatar_url: null,
      role: membership.role,
    }));
}

export function roleLabel(role: string | undefined) {
  if (role === "firm_manager") return "Responsable du cabinet";
  if (role === "company_owner") return "Responsable d’entreprise";
  if (role === "accountant") return "Comptable";
  return "Membre";
}

export function isManagerRole(role: string | undefined) {
  return role === "firm_manager" || role === "company_owner";
}

/** PDF minimal généré localement. Le fichier ne quitte pas le navigateur. */
export function demoPdfSource() {
  const stream = "BT /F1 16 Tf 72 760 Td (Facture fictive - Cabinet Horizon DEMO) Tj ET\n";
  const objects = [
    "1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
    "2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
    "3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\nendobj\n",
    `4 0 obj\n<< /Length ${stream.length} >>\nstream\n${stream}endstream\nendobj\n`,
    "5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
  ];
  let body = "%PDF-1.4\n";
  const offsets = [0];
  for (const object of objects) {
    offsets.push(body.length);
    body += object;
  }
  const xref = body.length;
  body += `xref\n0 ${objects.length + 1}\n`;
  body += "0000000000 65535 f \n";
  for (let index = 1; index <= objects.length; index += 1) {
    body += `${String(offsets[index]).padStart(10, "0")} 00000 n \n`;
  }
  body += `trailer\n<< /Size ${objects.length + 1} /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF`;
  return body;
}

export function buildDemoPdf(): Blob {
  return new Blob([demoPdfSource()], { type: "application/pdf" });
}
