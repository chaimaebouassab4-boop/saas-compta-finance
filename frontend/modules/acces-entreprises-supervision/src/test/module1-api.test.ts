import { beforeEach, describe, expect, it, vi } from "vitest";
import { module1 } from "@/lib/module1-api";

const sessionResponse = (token: string) => ({
  ok: true,
  status: 200,
  json: async () => ({
    access_token: token,
    token_type: "bearer",
    user: {
      id: token,
      email: `${token}@example.test`,
      full_name: "Compte fictif",
      avatar_url: null,
    },
  }),
});

describe("Module 1 FastAPI client", () => {
  beforeEach(() => {
    vi.unstubAllGlobals();
    window.sessionStorage.clear();
  });

  it("uses each backend session for organization requests", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(sessionResponse("fictif-a"))
      .mockResolvedValueOnce({ ok: true, status: 200, json: async () => [{ id: "org-a" }] })
      .mockResolvedValueOnce(sessionResponse("fictif-b"))
      .mockResolvedValueOnce({ ok: true, status: 200, json: async () => [{ id: "org-b" }] });
    vi.stubGlobal("fetch", fetchMock);

    await module1.auth.login({ email: "a@example.test", password: "mot-de-passe-a" });
    expect(await module1.organizations()).toEqual([{ id: "org-a" }]);
    await module1.auth.login({ email: "b@example.test", password: "mot-de-passe-b" });
    expect(await module1.organizations()).toEqual([{ id: "org-b" }]);

    expect(fetchMock.mock.calls[0]?.[0]).toBe("/api/module1/auth/login");
    expect(
      (fetchMock.mock.calls[1]?.[1]?.headers as Headers | undefined)?.get("Authorization"),
    ).toBe("Bearer fictif-a");
    expect(
      (fetchMock.mock.calls[3]?.[1]?.headers as Headers | undefined)?.get("Authorization"),
    ).toBe("Bearer fictif-b");
  });

  it("surfaces forbidden access without retrying against another service", async () => {
    window.sessionStorage.setItem("mizane_access_token", "fictif-a");
    const fetchMock = vi.fn().mockResolvedValue({
      ok: false,
      status: 403,
      json: async () => ({ detail: "Accès interdit" }),
    });
    vi.stubGlobal("fetch", fetchMock);

    await expect(module1.members("organisation-b")).rejects.toThrow("Accès interdit");
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("rejects an invalid session and clears its local token", async () => {
    window.sessionStorage.setItem("mizane_access_token", "session-expirée");
    const fetchMock = vi.fn().mockResolvedValue({
      ok: false,
      status: 401,
      json: async () => ({ detail: "Session invalide ou expirée" }),
    });
    vi.stubGlobal("fetch", fetchMock);

    await expect(module1.auth.session()).rejects.toThrow("Session invalide ou expirée");
    expect(window.sessionStorage.getItem("mizane_access_token")).toBeNull();
  });

  it("sends multipart uploads with the same backend bearer token", async () => {
    window.sessionStorage.setItem("mizane_access_token", "fictif-a");
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      status: 201,
      json: async () => ({ document_id: "document-a" }),
    });
    vi.stubGlobal("fetch", fetchMock);
    const { module2 } = await import("@/lib/module2-api");

    await module2.upload("org-a", new File(["pdf"], "facture.pdf", { type: "application/pdf" }));

    expect(fetchMock).toHaveBeenCalledWith(
      "/api/module2/invoices/upload",
      expect.objectContaining({
        headers: expect.any(Headers),
        body: expect.any(FormData),
      }),
    );
    const headers = fetchMock.mock.calls[0]?.[1]?.headers as Headers | undefined;
    expect(headers?.get("Authorization")).toBe("Bearer fictif-a");
    expect(headers?.get("Content-Type")).toBeNull();
  });
});
