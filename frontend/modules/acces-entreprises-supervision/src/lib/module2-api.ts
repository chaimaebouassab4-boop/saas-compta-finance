
import { requestAt, requestBlobAt } from "@/lib/module1-api";

type UploadedDocumentResponse = {
  message: string;
  document: {
    id: string;
    filename: string;
    file_size: number;
    mime_type: string;
    status: string;
  };
  extraction: {
    supplier_name: string | null;
    invoice_number: string | null;
    invoice_date: string | null;
    total_ht: number | null;
    vat_amount: number | null;
    total_ttc: number | null;
    method: string;
  };
};

type UploadedDocument = {
  document_id: string;
  filename: string;
  status: string;
  extraction: UploadedDocumentResponse["extraction"];
};

export type M2Document = {
  document_id: string;
  filename: string;
  status: string;
  created_at?: string | null;
  extraction: {
    supplier_name: string | null;
    invoice_number: string | null;
    invoice_date: string | null;
    total_ht: number | null;
    vat_amount: number | null;
    total_ttc: number | null;
  };
};

export const module2 = {
  upload: async (organizationId: string, file: File): Promise<UploadedDocument> => {
    const form = new FormData();
    form.set("organization_id", organizationId);
    form.set("file", file);

    const response = await requestAt<UploadedDocumentResponse>(
      "/api/module2",
      "/invoices/upload",
      "POST",
      form,
    );

    return {
      document_id: response.document.id,
      filename: response.document.filename,
      status: response.document.status,
      extraction: response.extraction,
    };
  },

  documents: async (organizationId: string): Promise<M2Document[]> => {
    return requestAt<M2Document[]>(
      "/api/module2",
      `/invoices?organization_id=${encodeURIComponent(organizationId)}`,
      "GET",
    );
  },

  fileUrl: (documentId: string) =>
    requestBlobAt(
      "/api/module2",
      `/documents/${encodeURIComponent(documentId)}/file`,
    ),
};
