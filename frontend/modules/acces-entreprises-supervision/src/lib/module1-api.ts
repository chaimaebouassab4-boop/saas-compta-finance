const TOKEN_KEY = "mizane_access_token";

export type Organization = { id: string; name: string; kind: "company" | "accounting_firm" };
export type Supervision = { organization_id: string; pending: number; needs_correction: number };
export type Member = {
  id: string;
  email: string;
  full_name: string;
  avatar_url: string | null;
  role: string;
};
export type UserProfile = {
  id: string;
  email: string;
  full_name: string;
  avatar_url: string | null;
};
export type SessionResponse = { access_token: string; token_type: "bearer"; user: UserProfile };

export function getAccessToken(): string | null {
  return typeof window === "undefined" ? null : window.sessionStorage.getItem(TOKEN_KEY);
}

function storeAccessToken(token: string | null) {
  if (typeof window === "undefined") return;
  if (token) window.sessionStorage.setItem(TOKEN_KEY, token);
  else window.sessionStorage.removeItem(TOKEN_KEY);
}

export async function requestAt<T>(
  base: string,
  path: string,
  method = "GET",
  body?: unknown,
  authenticated = true,
): Promise<T> {
  const headers = new Headers();
  const token = getAccessToken();
  if (authenticated && token) headers.set("Authorization", `Bearer ${token}`);

  let requestBody: BodyInit | undefined;
  if (body instanceof FormData) {
    requestBody = body;
  } else if (body !== undefined) {
    headers.set("Content-Type", "application/json");
    requestBody = JSON.stringify(body);
  }

  const requestInit: RequestInit = { method, headers };
  if (requestBody !== undefined) requestInit.body = requestBody;
  const response = await fetch(`${base}${path}`, requestInit);
  if (!response.ok) {
    if (response.status === 401) storeAccessToken(null);
    const payload = (await response.json().catch(() => null)) as { detail?: unknown } | null;
    const detail = payload?.detail;
    throw new Error(
      typeof detail === "string"
        ? detail
        : response.status === 401
          ? "Votre session a expiré. Reconnectez-vous."
          : response.status === 403
            ? "Vous n’avez pas accès à cette organisation ou à cette action."
            : "Le service est indisponible ou l’opération a été refusée.",
    );
  }
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export const request = <T>(path: string, method = "GET", body?: unknown, authenticated = true) =>
  requestAt<T>("/api/module1", path, method, body, authenticated);

export async function requestBlobAt(base: string, path: string): Promise<string> {
  const headers = new Headers();
  const token = getAccessToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const response = await fetch(`${base}${path}`, { headers });
  if (!response.ok) {
    if (response.status === 401) storeAccessToken(null);
    throw new Error(
      response.status === 401
        ? "Votre session a expiré. Reconnectez-vous."
        : response.status === 403
          ? "Vous n’avez pas accès à ce document."
          : "Le document est indisponible.",
    );
  }
  return URL.createObjectURL(await response.blob());
}

export const module1 = {
  auth: {
    register: async (body: { email: string; password: string; full_name: string }) => {
      const session = await request<SessionResponse>("/auth/register", "POST", body, false);
      storeAccessToken(session.access_token);
      return session.user;
    },
    login: async (body: { email: string; password: string }) => {
      const session = await request<SessionResponse>("/auth/login", "POST", body, false);
      storeAccessToken(session.access_token);
      return session.user;
    },
    session: () => request<UserProfile>("/auth/session"),
    logout: async () => {
      try {
        await request<void>("/auth/logout", "POST");
      } finally {
        storeAccessToken(null);
      }
    },
  },
  organizations: () => request<Organization[]>("/organizations"),
  createOrganization: (body: { name: string; kind: Organization["kind"] }) =>
    request("/organizations", "POST", body),
  permissions: (id: string) =>
    request<{ manager: boolean; processor: boolean; role: string | null }>(
      `/organizations/${encodeURIComponent(id)}/permissions`,
    ),
  members: (id: string) =>
    request<Member[]>(`/organizations/${encodeURIComponent(id)}/members`),
  changeRole: (id: string, user: string, role: "accountant" | "firm_manager") =>
    request(
      `/organizations/${encodeURIComponent(id)}/members/${encodeURIComponent(user)}`,
      "PATCH",
      { role },
    ),
  invite: (id: string) =>
    request<{ token: string }>(`/organizations/${encodeURIComponent(id)}/invitations`, "POST"),
  accept: (token: string) =>
    request<{ organization_id: string }>("/invitations/accept", "POST", { token }),
  profile: () => request<UserProfile>("/me"),
  saveProfile: (full_name: string, avatar_url: string | null) =>
    request("/me", "PATCH", { full_name, avatar_url }),
  supervision: () => request<Supervision[]>("/supervision"),
};
