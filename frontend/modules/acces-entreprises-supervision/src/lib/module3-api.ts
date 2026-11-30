import type { Invoice, Line } from "@/lib/finance";
import { requestAt } from "@/lib/module1-api";

type InvoicePayload = Omit<
  Invoice,
  | "id"
  | "created_by"
  | "created_at"
  | "updated_at"
  | "validated_by"
  | "validated_at"
  | "paid_amount"
>;

export const module3 = {
  invoices: (organizationId: string) =>
    requestAt<Invoice[]>(
      "/api/module3",
      `/invoices?organization_id=${encodeURIComponent(organizationId)}`,
    ),
  createInvoice: (invoice: InvoicePayload) =>
    requestAt<Invoice>("/api/module3", "/invoices", "POST", invoice),
  updateInvoice: (
    id: string,
    body: {
      invoice_number: string;
      counterparty_name: string;
      invoice_date: string | null;
      due_date: string | null;
      subtotal: number;
      tax_amount: number;
      total: number;
      extracted_fields: Line[];
      notes: string;
      status: Invoice["status"];
    },
  ) => requestAt<Invoice>("/api/module3", `/invoices/${encodeURIComponent(id)}`, "PATCH", body),
  events: (id: string) =>
    requestAt<
      { action: string; created_at: string; user_id: string; details: Record<string, unknown> }[]
    >("/api/module3", `/invoices/${encodeURIComponent(id)}/events`),
  payment: (id: string, body: { amount: number; paid_at: string; method: string }) =>
    requestAt<Invoice>(
      "/api/module3",
      `/invoices/${encodeURIComponent(id)}/payments`,
      "POST",
      body,
    ),
};
