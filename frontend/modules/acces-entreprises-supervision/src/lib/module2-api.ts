import { requestAt, requestBlobAt } from "@/lib/module1-api";

type UploadedDocument = {
  document_id: string;
  filename: string;
  status: string;
};

export const module2 = {
  upload: (organizationId: string, file: File) => {
    const form = new FormData();
    form.set("organization_id", organizationId);
    form.set("file", file);
    return requestAt<UploadedDocument>("/api/module2", "/invoices/upload", "POST", form);
  },
  fileUrl: (documentId: string) =>
    requestBlobAt("/api/module2", `/invoices/documents/${encodeURIComponent(documentId)}/file`),
};
