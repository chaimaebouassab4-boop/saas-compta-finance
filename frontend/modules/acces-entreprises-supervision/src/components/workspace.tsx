
import { useEffect, useState, useRef } from "react";
import {
  Layers,
  LayoutDashboard,
  FileUp,
  ReceiptText,
  History,
  Building2,
  Settings,
  LogOut,
  Plus,
  ArrowUpRight,
  Search,
  Check,
  X,
} from "lucide-react";
import {
  blankInvoice,
  issues,
  labels,
  metrics,
  money,
  today,
  totals,
} from "@/lib/finance";
import type { Invoice, Line } from "@/lib/finance";

import { module1, type Member, type Organization as Org, type Supervision } from "@/lib/module1-api";
import { module2, type M2Document } from "@/lib/module2-api";
import { module3 } from "@/lib/module3-api";
import { CabinetDashboard } from "@/components/cabinet-dashboard";
import {
  DEMO_NADIA_ID,
  DEMO_PDF_INVOICE_ID,
  buildDemoPdf,
  demoAccounts,
  demoInvoiceCatalog,
  isManagerRole,
  membersFor,
  membershipFor,
  organizationsFor,
  roleLabel,
} from "@/lib/demo-cabinet";
type Event = {
  action: string;
  created_at: string;
  user_id: string;
  details: Record<string, unknown>;
};


const nav = [
  ["dashboard", "Tableau de bord", LayoutDashboard],
  ["import", "Importer des pièces", FileUp],
  ["invoices", "Factures", ReceiptText],
  ["clients", "Entreprises", Building2],
  ["history", "Historique", History],
  ["profile", "Mon profil", Settings],
] as const;

const newLine = (): Line => ({
  description: "",
  quantity: 1,
  unit_price: 0,
  tax_rate: 20,
});

export function Workspace({ demo }: { demo: boolean }) {
  const [tab, T] = useState("dashboard"),
    [orgs, O] = useState<Org[]>([]),
    [orgId, OI] = useState(""),
    [invoices, I] = useState<Invoice[]>([]),
    [user, U] = useState(""),
    [name, N] = useState(""),
    [avatar, AV] = useState(""),
    [role, R] = useState("Entreprise"),
    [processor, PR] = useState(false),
    [manager, MA] = useState(false),
    [busy, B] = useState(true),
    [message, M] = useState(""),
    [selected, S] = useState<Invoice | null>(null),
    [lines, L] = useState<Line[]>([]),
    [preview, V] = useState(""),
    [events, E] = useState<Event[]>([]),
    [blobs, BL] = useState<Record<string, string>>({}),
    [query, Q] = useState(""),
    [status, ST] = useState(""),
    [kind, K] = useState(""),
    [period, PE] = useState(""),
    [importKind, IK] = useState<Invoice["kind"]>("purchase"),
    [invite, IN] = useState("");

  // M2 : tous les documents récupérés depuis PostgreSQL.
  const [documents, setDocuments] = useState<M2Document[]>([]);

  // M2 : uniquement les documents importés pendant la session en cours.
  const [recentDocuments, setRecentDocuments] = useState<M2Document[]>([]);











  const [supervision, setSupervision] = useState<Supervision[]>([]);
  const [supervisionState, setSupervisionState] = useState<
    "loading" | "ready" | "error"
  >("loading");
  const [members, setMembers] = useState<Member[]>([]);
  const [membersState, setMembersState] = useState<
    "idle" | "loading" | "ready" | "error" | "forbidden"
  >("idle");
  const [membersAttempt, setMembersAttempt] = useState(0);
  const [figuresReady, setFiguresReady] = useState(false);
  const [boot, setBoot] = useState<"loading" | "ready" | "error">("loading");
  const [demoAccount, setDemoAccount] = useState(DEMO_NADIA_ID);
  const [demoEpoch, setDemoEpoch] = useState(0);
  const [access, setAccess] = useState<"loading" | "ready">("loading");

  const org = orgs.find((o) => o.id === orgId);
  const scoped = invoices.filter((i) => i.organization_id === orgId);
  const stats = metrics(scoped);

  const demoHistory = useRef<Record<string, Event[]>>({});

  useEffect(() => {
    if (demo && selected) {
      demoHistory.current[selected.id] = events;
    }
  }, [events, selected, demo]);

  async function load() {
    setSupervisionState("loading");
    setFiguresReady(false);

    try {
      const organizations = await module1.organizations();
      const summaries = await module1.supervision();

      O(organizations);
      I([]);

      OI((previous) =>
        previous && organizations.some((organization) => organization.id === previous)
          ? previous
          : organizations[0]?.id || "",
      );

      setSupervision(summaries);
      setSupervisionState("ready");
      setFiguresReady(true);
      setBoot("ready");
    } catch (error) {
      setSupervisionState("error");
      setFiguresReady(false);
      setBoot("error");
      throw error;
    }
  }

  async function loadDocuments(organizationId: string) {
    if (demo || !organizationId) {
      setDocuments([]);
      return;
    }

    const result = await module2.documents(organizationId);
    setDocuments(result);
  }

  useEffect(() => {
    let active = true;
    let demoUrl = "";

    if (demo) {
      const account =
        demoAccounts.find((item) => item.id === demoAccount) ?? demoAccounts[0];

      if (!account) return;

      const visible = organizationsFor(account.id);
      const selectedOrg =
        visible.find((item) => item.id === "demo-atelier")?.id ||
        visible[0]?.id ||
        "";

      const membership = membershipFor(account.id, selectedOrg);
      const managerRole = isManagerRole(membership?.role);

      O(visible);
      OI(selectedOrg);

      I(
        demoInvoiceCatalog().filter((invoice) =>
          visible.some((item) => item.id === invoice.organization_id),
        ),
      );

      U(account.id);
      N(account.full_name);
      AV("");

      PR(managerRole || membership?.role === "accountant");
      MA(managerRole);
      R(roleLabel(membership?.role) + " · Démo");

      setMembers(managerRole ? membersFor(selectedOrg) : []);
      setMembersState(managerRole ? "ready" : "forbidden");
      setSupervision([]);
      setSupervisionState("ready");
      setFiguresReady(true);
      setBoot("ready");
      setAccess("ready");

      S(null);
      M("");

      if (
        typeof URL !== "undefined" &&
        typeof URL.createObjectURL === "function"
      ) {
        demoUrl = URL.createObjectURL(buildDemoPdf());
        BL({ [DEMO_PDF_INVOICE_ID]: demoUrl });
      } else {
        BL({});
      }

      B(false);

      return () => {
        active = false;

        if (demoUrl && typeof URL.revokeObjectURL === "function") {
          URL.revokeObjectURL(demoUrl);
        }
      };
    }

    (async () => {
      try {
        const account = await module1.auth.session();

        if (!active) return;

        U(account.id);

        const profile = await module1.profile();

        if (!active) return;

        N(profile.full_name);
        AV(profile.avatar_url || "");

        await load();
      } catch (e) {
        if (!active) return;

        setBoot("error");
        setFiguresReady(false);
        setSupervisionState("error");
        M("Chargement impossible : " + errorText(e));
      } finally {
        if (active) B(false);
      }
    })();

    return () => {
      active = false;
    };
  }, [demo, demoAccount, demoEpoch]);

  useEffect(() => {
    if (demo) {
      if (!orgId) return;

      const membership = membershipFor(demoAccount, orgId);
      const managerRole = isManagerRole(membership?.role);

      PR(managerRole || membership?.role === "accountant");
      MA(managerRole);
      R(roleLabel(membership?.role) + " · Démo");

      setMembers(managerRole ? membersFor(orgId) : []);
      setMembersState(managerRole ? "ready" : "forbidden");
      setAccess("ready");

      return;
    }

    if (!orgId) {
      PR(false);
      MA(false);
      setAccess("loading");
      return;
    }

    PR(false);
    MA(false);
    setAccess("loading");

    let active = true;

    (async () => {
      try {
        const permissions = await module1.permissions(orgId);

        if (active) {
          PR(permissions.processor);
          MA(permissions.manager);
          R(roleLabel(permissions.role || undefined));
          setAccess("ready");
        }
      } catch (e) {
        if (active) M(errorText(e));
      }
    })();

    return () => {
      active = false;
    };
  }, [orgId, user, demo, demoAccount]);

  useEffect(() => {
    if (demo || !orgId || access !== "ready") return;

    if (!manager) {
      setMembers([]);
      setMembersState("forbidden");
      return;
    }

    let active = true;
    setMembersState("loading");

    module1
      .members(orgId)
      .then((rows) => {
        if (!active) return;
        setMembers(rows);
        setMembersState("ready");
      })
      .catch(() => {
        if (active) setMembersState("error");
      });

    return () => {
      active = false;
    };
  }, [demo, orgId, manager, access, membersAttempt]);

  useEffect(() => {
    setRecentDocuments([]);

    if (demo || !orgId) {
      setDocuments([]);
      return;
    }

    let active = true;

    (async () => {
      try {
        const result = await module2.documents(orgId);

        if (active) {
          setDocuments(result);
        }
      } catch (e) {
        if (active) {
          M("Chargement des documents impossible : " + errorText(e));
        }
      }
    })();

    return () => {
      active = false;
    };
  }, [orgId, demo]);





  

async function action(fn: () => Promise<void>) {
    B(true);
    M("");

    try {
      await fn();
    } catch (e) {
      M(errorText(e));
    } finally {
      B(false);
    }
  }

  async function open(i: Invoice) {
    S({ ...i });

    const saved = i.extracted_fields;

    L(
      Array.isArray(saved) && saved.length
        ? (saved as unknown as Line[])
        : [
            {
              description: "Montant de la pièce",
              quantity: 1,
              unit_price: i.subtotal,
              tax_rate: i.subtotal
                ? Math.round((i.tax_amount / i.subtotal) * 100)
                : 20,
            },
          ],
    );

    E(demoHistory.current[i.id] || []);
    M("");
    V(blobs[i.id] || "");

    if (!demo) {
      await action(async () => {
        E(await module3.events(i.id));

        if (i.document_path) {
          V(await module2.fileUrl(i.document_path));
        }
      });
    }
  }

  const current = selected ? { ...selected, ...totals(lines) } : null;

  const problems = current ? issues(current, invoices) : [];

  const locked = selected
    ? ["validated", "issued", "partially_paid", "paid"].includes(selected.status)
    : false;

  async function save(next: Invoice["status"]) {
    if (!current) return;

    await action(async () => {
      if (["validated", "issued"].includes(next) && problems.length)
        throw new Error(problems.join(" "));

      if (
        !lines.length ||
        lines.some(
          (l) =>
            !l.description.trim() ||
            !Number.isFinite(l.quantity) ||
            l.quantity <= 0 ||
            !Number.isFinite(l.unit_price) ||
            l.unit_price < 0 ||
            !Number.isFinite(l.tax_rate) ||
            l.tax_rate < 0 ||
            l.tax_rate > 100,
        )
      )
        throw new Error(
          "Complétez les lignes : description, quantité positive, prix et taxe valides.",
        );

      if (next === "validated" && !processor)
        throw new Error("La validation est réservée au comptable.");

      const payload = {
        invoice_number: current.invoice_number,
        counterparty_name: current.counterparty_name,
        invoice_date: current.invoice_date,
        due_date: current.due_date,
        notes: current.notes,
        ...totals(lines),
        extracted_fields: lines,
        status: next,
      };

      if (demo) {
        const updated = {
          ...current,
          ...payload,
          validated_by: next === "validated" ? user : current.validated_by,
          validated_at:
            next === "validated"
              ? new Date().toISOString()
              : current.validated_at,
        };

        I((a) => [updated, ...a.filter((x) => x.id !== updated.id)]);

        E((a) => [
          {
            action: labels[next],
            created_at: new Date().toISOString(),
            user_id: user,
            details: {},
          },
          ...a,
        ]);

        S(updated);
      } else {
        const existing = invoices.some((i) => i.id === current.id);

        const saved = existing
          ? await module3.updateInvoice(current.id, payload)
          : await module3.createInvoice({ ...current, ...payload });

        S(saved);

        await load();
      }

      M("Facture enregistrée.");
    });
  }

  
  async function upload(files: FileList | null) {
    if (!files || !orgId) return;

    await action(async () => {
      const allowedExtensions = new Set([
        ".pdf",
        ".png",
        ".jpg",
        ".jpeg",
        ".tif",
        ".tiff",
        ".bmp",
        ".webp",
        ".docx",
        ".xlsx",
        ".xls",
        ".xlsm",
        ".xlsb",
        ".ods",
        ".csv",
        ".txt",
        ".odt",
        ".xml",
      ]);

      const selectedFiles = Array.from(files);

      // Vérifier les fichiers avant de commencer l'import.
      for (const file of selectedFiles) {
        const dotIndex = file.name.lastIndexOf(".");
        const extension =
          dotIndex >= 0
            ? file.name.slice(dotIndex).toLowerCase()
            : "";

        if (!allowedExtensions.has(extension)) {
          throw new Error(
            `Format non autorisé : ${file.name}. ` +
            "Formats acceptés : PDF, images, DOCX, Excel, ODS, CSV, TXT et XML."
          );
        }

        if (file.size === 0) {
          throw new Error(`Le fichier ${file.name} est vide.`);
        }

        if (file.size > 10 * 1024 * 1024) {
          throw new Error(
            `Le fichier ${file.name} dépasse la limite de 10 Mo.`
          );
        }
      }

      let count = 0;

      for (const file of selectedFiles) {
        const invoice = {
          ...blankInvoice(orgId, importKind, user),
          status: "needs_review" as const,
          document_name: file.name,
        };

        if (demo) {
          const url = URL.createObjectURL(file);

          BL((previous) => ({
            ...previous,
            [invoice.id]: url,
          }));

          I((previous) => [invoice, ...previous]);
        } else {
          const document = await module2.upload(orgId, file);

          setRecentDocuments((previous) => [
            {
              document_id: document.document_id,
              filename: document.filename,
              status: document.status,
              created_at: null,
              extraction: document.extraction,
            },
            ...previous,
          ]);
        }

        count++;
      }

      if (!demo) {
        await loadDocuments(orgId);
      }

      M(
        demo
          ? `${count} pièce(s) importée(s) en mode démonstration.`
          : `${count} document(s) importé(s). Consultez les résultats OCR ci-dessous.`
      );
    });
  }


  function newInvoice() {
    S(blankInvoice(orgId, "sale", user));
    L([newLine()]);
    V("");
    E([]);
  }

  async function payment(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();

    if (!selected) return;

    const f = new FormData(e.currentTarget),
      amount = Number(f.get("amount")),
      invoice = selected;

    await action(async () => {
      const cents = Math.round(amount * 100),
        remaining = Math.round((invoice.total - invoice.paid_amount) * 100);

      if (!Number.isFinite(amount) || cents <= 0 || cents > remaining)
        throw new Error("Montant supérieur au solde ou invalide.");

      if (demo) {
        const paid =
          (Math.round(invoice.paid_amount * 100) + cents) / 100;

        const updated = {
          ...invoice,
          paid_amount: paid,
          status: (paid >= invoice.total
            ? "paid"
            : "partially_paid") as Invoice["status"],
        };

        I((a) => a.map((x) => (x.id === invoice.id ? updated : x)));

        S(updated);

        E((a) => [
          {
            action: "Paiement : " + money(amount),
            created_at: new Date().toISOString(),
            user_id: user,
            details: {},
          },
          ...a,
        ]);
      } else {
        const updated = await module3.payment(invoice.id, {
          amount: cents / 100,
          paid_at: String(f.get("date")),
          method: String(f.get("method")),
        });

        S(updated);

        await load();
      }

      M("Paiement enregistré.");
    });
  }

  const summary = supervision.find((entry) => entry.organization_id === orgId);
  const dossiersReady = demo ? figuresReady : supervisionState === "ready";
  const dossiersPending = dossiersReady
    ? demo
      ? stats.pending
      : (summary?.pending ?? null)
    : null;
  const dossiersCorrection = dossiersReady
    ? demo
      ? scoped.filter((invoice) => invoice.status === "needs_correction").length
      : (summary?.needs_correction ?? null)
    : null;

  const filtered = scoped.filter(
    (i) =>
      (
        i.invoice_number +
        " " +
        i.counterparty_name +
        " " +
        (i.document_name || "")
      )
        .toLowerCase()
        .includes(query.toLowerCase()) &&
      (!status || i.status === status) &&
      (!kind || i.kind === kind) &&
      (!period || i.invoice_date?.startsWith(period)),
  );

  function table(items: Invoice[]) {
    return (
      <div className="table-scroll">
        <table>
          <thead>
            <tr>
              <th>Facture / document</th>
              <th>Client ou fournisseur</th>
              <th>Date</th>
              <th>Type</th>
              <th>Montant TTC</th>
              <th>Statut</th>
              <th />
            </tr>
          </thead>

          <tbody>
            {items.map((i) => (
              <tr key={i.id}>
                <td>
                  <strong>{i.invoice_number || "À compléter"}</strong>
                  <small>
                    {i.document_name ||
                      (i.kind === "sale"
                        ? "Facture de vente"
                        : "Facture d’achat")}
                  </small>
                </td>

                <td>{i.counterparty_name || "Tiers à renseigner"}</td>

                <td>{i.invoice_date || "—"}</td>

                <td>{i.kind === "sale" ? "Vente" : "Achat"}</td>

                <td className="amount">{money(i.total)}</td>

                <td>
                  <span className={"badge " + i.status}>
                    {labels[i.status]}
                  </span>

                  {i.kind === "sale" &&
                    ["issued", "partially_paid"].includes(i.status) &&
                    i.due_date &&
                    i.due_date < today() && (
                      <small className="danger">En retard</small>
                    )}
                </td>

                <td>
                  <button
                    aria-label={"Ouvrir " + (i.invoice_number || i.document_name)}
                    className="icon-btn"
                    onClick={() => void open(i)}
                  >
                    <ArrowUpRight size={18} />
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>

        {!items.length && (
          <div className="empty">
            <ReceiptText />
            <h3>Aucune facture pour le moment</h3>
            <p>Importez une pièce ou créez votre première facture de vente.</p>
          </div>
        )}
      </div>
    );
  }

  return (
    <div className="finance workspace">
      <aside className="sidebar">
        <a href="/" className="brand">
          <Layers /> mizane
        </a>

        <div className="workspace-label">
          VOTRE ESPACE {demo ? "DÉMO" : ""}
        </div>

        <div className="org-pill">
          <Building2 size={18} />

          <span>
            {org?.name || "Mon organisation"}
            <small>{role}</small>
          </span>
        </div>

        <nav>
          {nav.map(([id, label, Icon]) => (
            <button
              key={id}
              type="button"
              aria-current={tab === id ? "page" : undefined}
              onClick={() => {
                T(id);
                M("");
              }}
              className={tab === id ? "active" : ""}
            >
              <Icon size={19} />
              {label}

              {id === "import" && dossiersPending != null && dossiersPending > 0 && (
                <b>{dossiersPending}</b>

              )}
            </button>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="user-avatar">{name.slice(0, 1) || "M"}</div>

          <div>
            <strong>{name || "Mon compte"}</strong>
            <small>{role}</small>
          </div>

          <button
            className="icon-btn"
            aria-label="Se déconnecter"
            onClick={() =>
              demo
                ? location.assign("/")
                : void action(async () => {
                    await module1.auth.logout();
                    location.assign("/connexion");
                  })
            }
          >
            <LogOut size={18} />
          </button>
        </div>
      </aside>

      <div className="work-main">
        <header className="work-header">
          <span>
            Mon espace{" "}
            <span className="crumb">
              / {nav.find((n) => n[0] === tab)?.[1]}
            </span>
          </span>

          <div className="header-right">
            <span className="currency">MAD · Maroc</span>

            {orgs.length > 0 && (
            <label className="org-select">
              Organisation
              <select
                id="organisation-active"
                value={orgId}
                onChange={(e) => {
                  OI(e.target.value);
                  S(null);
                }}
              >
                {orgs.map((o) => (
                  <option key={o.id} value={o.id}>
                    {o.name}
                  </option>
                ))}
              </select>
            </label>
            )}
          </div>
        </header>

        <main className="work-content">
          {demo && (
            <div className="demo-banner" role="status">
              <span>

                Mode démonstration · deux organisations et deux comptes fictifs, conservés
                uniquement dans cette page. Rien n’est envoyé à l’API ni écrit en base. L’OCR
                n’est pas actif.
              </span>
              <div className="demo-actions">
                {demoAccounts.map((account) => (
                  <button
                    key={account.id}
                    type="button"
                    className="btn"
                    aria-pressed={demoAccount === account.id}
                    onClick={() => setDemoAccount(account.id)}
                  >
                    {account.full_name}
                  </button>
                ))}
                <button
                  type="button"
                  className="btn"
                  onClick={() => {
                    setDemoAccount(DEMO_NADIA_ID);
                    setDemoEpoch((value) => value + 1);
                  }}
                >
                  Réinitialiser la démonstration
                </button>
                <a href="/connexion?inscription=1">Créer un vrai compte →</a>
              </div>

            </div>
          )}

          {message && !selected && (
            <div className={boot === "error" ? "notice alert" : "notice"} role={boot === "error" ? "alert" : "status"}>
              {message}
              {boot === "error" && !demo && (
                <button type="button" className="btn" onClick={() => void action(load)}>
                  Réessayer le chargement
                </button>
              )}
            </div>
          )}

          {busy && (
            <p role="status" className="loading">
              {boot === "loading" ? "Chargement de votre espace…" : "Traitement en cours…"}
            </p>
          )}

          <div className="page-title">
            <div>
              <span className="eyebrow">
                {tab === "dashboard"
                  ? "UNE VUE CLAIRE SUR VOTRE ACTIVITÉ"
                  : "VOTRE GESTION AU QUOTIDIEN"}
              </span>

              <h1>{nav.find((n) => n[0] === tab)?.[1]}</h1>

              <p>
                {tab === "dashboard"
                  ? `Bonjour ${name.split(" ")[0] || ""}, voici où en sont vos finances.`
                  : "Retrouvez chaque pièce, chaque détail, chaque action."}
              </p>
            </div>

            {orgId && (
              <button
                disabled={busy}
                className="btn primary"
                onClick={newInvoice}
              >
                <Plus size={18} /> Nouvelle facture
              </button>
            )}
          </div>

          {boot === "ready" && !orgId && (

            <section className="panel">
              <h2>Créons votre espace de travail</h2>

              <form
                className="inline-form"
                onSubmit={(e) => {
                  e.preventDefault();

                  const f = new FormData(e.currentTarget);

                  void action(async () => {
                    await module1.createOrganization({
                      name: String(f.get("org")),
                      kind: String(f.get("kind")) as
                        | "company"
                        | "accounting_firm",
                    });

                    await load();
                  });
                }}
              >
                <label>
                  Nom de l’organisation
                  <input name="org" required />
                </label>

                <label>
                  Type
                  <select name="kind">
                    <option value="company">Entreprise</option>
                    <option value="accounting_firm">Cabinet comptable</option>
                  </select>
                </label>

                <button className="btn primary" disabled={busy}>
                  Créer mon espace
                </button>
              </form>
            </section>
          )}

          {orgId && tab === "dashboard" && (
            <>
              <CabinetDashboard
                demo={demo}
                organizationName={org?.name || "Organisation"}
                dossiersReady={dossiersReady}
                pending={dossiersPending}
                corrections={dossiersCorrection}
                dossierError={
                  !demo && supervisionState === "error"
                    ? "L’API de supervision n’a pas renvoyé les compteurs."
                    : ""
                }
                onRetryDossiers={() => void action(load)}
                membersState={membersState}
                members={members}
                onRetryMembers={() => setMembersAttempt((value) => value + 1)}
              />
              {(demo || figuresReady) && (
              <>
              <p className="micro">
                {demo
                  ? "Montants fictifs de cette session, calculés sur les factures affichées."
                  : "Montants calculés à partir des factures renvoyées par l’API. Ils ne s’affichent qu’après une réponse réussie."}
              </p>
              <div className="stat-grid">
                {[
                  [
                    "Chiffre d’affaires HT",
                    money(stats.revenue),
                    "Ventes validées ou émises",
                  ],
                  [
                    "Montants encaissés",
                    money(stats.collected),
                    "Paiements enregistrés",
                  ],
                  [
                    "Reste à encaisser TTC",
                    money(stats.outstanding),
                    "Sur les factures de vente",
                  ],
                  ["Achats HT", money(stats.purchases), "Pièces validées"],
                ].map(([t, v, s], j) => (
                  <article className="stat-card" key={t}>
                    <span>{t}</span>

                    <div className={"stat-symbol s" + j}>
                      {j === 0
                        ? "↗"
                        : j === 1
                          ? "↓"
                          : j === 2
                            ? "◷"
                            : "↙"}
                    </div>

                    <strong>{v}</strong>
                    <small>{s}</small>
                  </article>
                ))}
              </div>

              <div className="dashboard-middle">
                <section className="panel">
                  <div className="section-top">
                    <div>
                      <h2>Ventes & achats</h2>
                      <p>
                        Montants HT par mois · {new Date().getFullYear()}
                      </p>
                    </div>

                    <span className="legend">
                      ● Ventes <b>● Achats</b>
                    </span>
                  </div>

                  <div
                    className="bar-chart"
                    role="img"
                    aria-label="Ventes et achats HT par mois"
                  >
                    {Array.from({ length: 12 }, (_, m) => {
                      const prefix =
                        new Date().getFullYear() +
                        "-" +
                        String(m + 1).padStart(2, "0");

                      const value = metrics(
                        scoped.filter((i) =>
                          i.invoice_date?.startsWith(prefix),
                        ),
                      );

                      const max = Math.max(
                        stats.revenue,
                        stats.purchases,
                        1,
                      );

                      return (
                        <div className="bar-group" key={m}>
                          <div className="bars">
                            <i
                              title={"Ventes : " + money(value.revenue)}
                              style={{
                                height:
                                  Math.max(
                                    2,
                                    (value.revenue / max) * 150,
                                  ) + "px",
                              }}
                            />

                            <i
                              title={"Achats : " + money(value.purchases)}
                              style={{
                                height:
                                  Math.max(
                                    2,
                                    (value.purchases / max) * 150,
                                  ) + "px",
                              }}
                            />
                          </div>

                          <small>
                            {
                              [
                                "Jan",
                                "Fév",
                                "Mar",
                                "Avr",
                                "Mai",
                                "Juin",
                                "Juil",
                                "Août",
                                "Sep",
                                "Oct",
                                "Nov",
                                "Déc",
                              ][m]
                            }
                          </small>
                        </div>
                      );
                    })}
                  </div>
                </section>

                <section className="review-card">
                  <span className="round-icon">
                    <Check size={24} />
                  </span>

                  <h2>Un regard sur vos pièces</h2>

                  <p>

                    {dossiersReady && dossiersPending != null && dossiersCorrection != null ? (
                      <>
                        <strong>{dossiersPending}</strong> dossier(s) à traiter, dont{" "}
                        <strong>{dossiersCorrection}</strong> correction(s) attendue(s).
                      </>
                    ) : (
                      "Les compteurs de dossiers seront affichés lorsque l’API de supervision aura répondu."
                    )}

                  </p>

                  <button className="btn" onClick={() => T("import")}>
                    Voir les pièces <ArrowUpRight size={16} />
                  </button>
                </section>
              </div>

              <section className="panel">
                <div className="section-top">
                  <div>
                    <h2>Dernières factures</h2>
                    <p>Vos pièces les plus récentes</p>
                  </div>

                  <button
                    className="text-btn"
                    onClick={() => T("invoices")}
                  >
                    Tout voir →
                  </button>
                </div>

                {table(scoped.slice(0, 5))}
              </section>
              </>
              )}
            </>
          )}

          {orgId && ["import", "invoices", "history"].includes(tab) && (
            <>
              {tab === "import" && (
                <>
                  <section className="panel import-box">
                    <FileUp size={34} />

                    <h2>Vos pièces, au même endroit.</h2>

                    <p>
                      PDF, images, Word, Excel, ODS, CSV, TXT et XML ·
                      10 Mo maximum par fichier
                    </p>

                    <p className="micro">
                      Extraction automatique par OCR. Vérifiez les champs
                      reconnus et complétez les informations manquantes.
                    </p>

                    <label>
                      Type de document
                      <select
                        value={importKind}
                        onChange={(e) =>
                          IK(e.target.value as Invoice["kind"])
                        }
                      >
                        <option value="purchase">Facture d’achat</option>
                        <option value="sale">Facture de vente</option>
                      </select>
                    </label>

                    <label className="btn primary upload-label">
                      Choisir des fichiers

                      <input
                        aria-label="Importer des factures"
                        type="file"
                        multiple
                        accept=".pdf,.jpg,.jpeg,.png,.tif,.tiff,.bmp,.webp,.docx,.xlsx,.xls,.xlsm,.xlsb,.ods,.csv,.txt,.odt,.xml"
                        disabled={busy}
                        onChange={(e) => {
                          void upload(e.target.files);
                          e.target.value = "";
                        }}
                      />
                    </label>
                  </section>

                  {/* M2 : uniquement les nouveaux dépôts de la session en cours. */}
                  {!demo && (
                    <section className="panel">
                      <div className="section-top">
                        <div>
                          <h2>Documents déposés (M2)</h2>
                          <p>
                            Documents reçus et informations extraites par OCR.
                          </p>
                        </div>

                        <strong>{recentDocuments.length} document(s)</strong>
                      </div>

                      {recentDocuments.length > 0 ? (
                        <div className="table-scroll">
                          <table>
                            <thead>
                              <tr>
                                <th>Document</th>
                                <th>Fournisseur</th>
                                <th>Numéro</th>
                                <th>Date</th>
                                <th>HT</th>
                                <th>TVA</th>
                                <th>TTC</th>
                                <th>Statut</th>
                              </tr>
                            </thead>

                            <tbody>
                              {recentDocuments.map((doc) => (
                                <tr key={doc.document_id}>
                                  <td>{doc.filename}</td>

                                  <td>
                                    {doc.extraction.supplier_name ||
                                      "Non identifié"}
                                  </td>

                                  <td>
                                    {doc.extraction.invoice_number ||
                                      "Non identifié"}
                                  </td>

                                  <td>
                                    {doc.extraction.invoice_date
                                      ? doc.extraction.invoice_date.slice(0, 10).split("-").reverse().join("/")
                                      : "—"}
                                  </td>

                                  <td>
                                    {doc.extraction.total_ht != null
                                      ? money(doc.extraction.total_ht)
                                      : "—"}
                                  </td>

                                  <td>
                                    {doc.extraction.vat_amount != null
                                      ? money(doc.extraction.vat_amount)
                                      : "—"}
                                  </td>

                                  <td>
                                    {doc.extraction.total_ttc != null
                                      ? money(doc.extraction.total_ttc)
                                      : "—"}
                                  </td>

                                  <td>
                                    <span className={"badge " + doc.status}>
                                      {doc.status}
                                    </span>
                                  </td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      ) : (
                        <div className="empty">
                          <ReceiptText />

                          <h3>
                            Aucun document déposé pendant cette session
                          </h3>

                          <p>Les documents importés apparaîtront ici.</p>
                        </div>
                      )}
                    </section>
                  )}
                </>
              )}

              {tab === "invoices" && (
                <section className="panel">
                  <div className="filters">
                    <label className="search">
                      <Search size={17} />
                      <input
                        aria-label="Rechercher une facture"
                        placeholder="Rechercher un numéro, un tiers, un document…"
                        value={query}
                        onChange={(e) => Q(e.target.value)}
                      />
                    </label>

                    <select
                      aria-label="Filtrer par statut"
                      value={status}
                      onChange={(e) => ST(e.target.value)}
                    >
                      <option value="">Tous les statuts</option>
                      {Object.entries(labels).map(([v, l]) => (
                        <option key={v} value={v}>
                          {l}
                        </option>
                      ))}
                    </select>

                    <select
                      aria-label="Type de facture"
                      value={kind}
                      onChange={(e) => K(e.target.value)}
                    >
                      <option value="">Tous les types</option>
                      <option value="sale">Ventes</option>
                      <option value="purchase">Achats</option>
                    </select>

                    <input
                      aria-label="Filtrer par mois"
                      type="month"
                      value={period}
                      onChange={(e) => PE(e.target.value)}
                    />
                  </div>

                  {table(filtered)}
                </section>
              )}

              {tab === "history" && !demo && (
                <section className="panel">
                  <div className="section-top">
                    <div>
                      <h2>Historique des documents (M2)</h2>
                      <p>
                        Tous les documents enregistrés dans PostgreSQL
                        pour l'organisation active.
                      </p>
                    </div>

                    <strong>{documents.length} document(s)</strong>
                  </div>

                  <div className="filters">
                    <label className="search">
                      <Search size={17} />
                      <input
                        aria-label="Rechercher un document"
                        placeholder="Rechercher un fournisseur, numéro ou fichier…"
                        value={query}
                        onChange={(e) => Q(e.target.value)}
                      />
                    </label>
                  </div>

                  <div className="table-scroll">
                    <table>
                      <thead>
                        <tr>
                          <th>Document</th>
                          <th>Fournisseur</th>
                          <th>Numéro</th>
                          <th>Date</th>
                          <th>HT</th>
                          <th>TVA</th>
                          <th>TTC</th>
                          <th>Statut</th>
                        </tr>
                      </thead>

                      <tbody>
                        {documents
                          .filter((doc) =>
                            `${doc.filename} ${doc.extraction.supplier_name || ""} ${
                              doc.extraction.invoice_number || ""
                            }`
                              .toLowerCase()
                              .includes(query.toLowerCase()),
                          )
                          .map((doc) => (
                            <tr key={doc.document_id}>
                              <td>{doc.filename}</td>
                              <td>{doc.extraction.supplier_name || "Non identifié"}</td>
                              <td>{doc.extraction.invoice_number || "Non identifié"}</td>
                              <td>
                                {doc.extraction.invoice_date
                                  ? doc.extraction.invoice_date
                                      .slice(0, 10)
                                      .split("-")
                                      .reverse()
                                      .join("/")
                                  : "—"}
                              </td>
                              <td>
                                {doc.extraction.total_ht != null
                                  ? money(Number(doc.extraction.total_ht))
                                  : "—"}
                              </td>
                              <td>
                                {doc.extraction.vat_amount != null
                                  ? money(Number(doc.extraction.vat_amount))
                                  : "—"}
                              </td>
                              <td>
                                {doc.extraction.total_ttc != null
                                  ? money(Number(doc.extraction.total_ttc))
                                  : "—"}
                              </td>
                              <td>
                                <span className={"badge " + doc.status}>
                                  {doc.status}
                                </span>
                              </td>
                            </tr>
                          ))}
                      </tbody>
                    </table>

                    {documents.length === 0 && (
                      <div className="empty">
                        <ReceiptText />
                        <h3>Aucun document déposé</h3>
                        <p>Les documents importés apparaîtront ici.</p>
                      </div>
                    )}
                  </div>
                </section>
              )}
            </>
          )}

          {tab === "clients" && (
            <section className="panel">
              <h2>Vos entreprises accessibles</h2>

              <p>
                Les accès sont limités aux organisations auxquelles vous êtes
                rattaché.
              </p>

              <div className="client-grid">
                {orgs.map((o) => {
                  const a = invoices.filter(
                    (i) => i.organization_id === o.id,
                  );

                  const summary = supervision.find(
                    (entry) => entry.organization_id === o.id,
                  );

                  return (
                    <button
                      className="client-card"
                      key={o.id}
                      onClick={() => {
                        OI(o.id);
                        T("import");
                      }}
                    >
                      <Building2 />

                      <h3>{o.name}</h3>

                      <p>
                        {demo
                          ? metrics(a).pending
                          : (summary?.pending ?? "—")}{" "}
                        pièces à traiter ·{" "}
                        {demo
                          ? a.filter(
                              (i) => i.status === "needs_correction",
                            ).length
                          : (summary?.needs_correction ?? "—")}{" "}
                        à corriger
                      </p>

                      <span>Ouvrir le dossier →</span>
                    </button>
                  );
                })}
              </div>

              <h3>Rejoindre une entreprise</h3>

              <form
                className="inline-form"
                onSubmit={(e) => {
                  e.preventDefault();

                  const token = String(
                    new FormData(e.currentTarget).get("token"),
                  );

                  void action(async () => {
                    if (demo)
                      throw new Error(
                        "Les invitations nécessitent un vrai compte.",
                      );

                    const accepted = await module1.accept(token);

                    await load();

                    OI(accepted.organization_id);

                    M("Invitation acceptée.");
                  });
                }}
              >
                <label>
                  Code d’invitation
                  <input
                    name="token"
                    required
                    placeholder="Code transmis par l’entreprise"
                  />
                </label>

                <button disabled={busy} className="btn">
                  Accepter l’invitation
                </button>
              </form>

              {manager && (
                <>
                  <h3>Donner accès à un comptable</h3>

                  <p>
                    Ce code donne un accès comptable à l’entreprise active.
                    Transmettez-le uniquement à votre comptable.
                  </p>

                  <button
                    className="btn"
                    disabled={busy || demo}
                    onClick={() =>
                      void action(async () => {
                        const invitation = await module1.invite(orgId);
                        IN(invitation.token);
                      })
                    }
                  >
                    Créer un code d’invitation
                  </button>

                  {invite && (
                    <p className="notice">
                      Code (valable 7 jours) : <code>{invite}</code>
                    </p>
                  )}
                </>
              )}
            </section>
          )}

          {tab === "profile" && (
            <section className="panel">
              <h2>Informations personnelles</h2>

              <form
                className="profile-form"
                onSubmit={(e) => {
                  e.preventDefault();

                  void action(async () => {
                    if (!demo) {
                      await module1.saveProfile(name, avatar || null);
                    }

                    M(
                      "Profil enregistré" +
                        (demo ? " pour cette session." : "."),
                    );
                  });
                }}
              >
                <label>
                  Nom complet
                  <input
                    required
                    value={name}
                    onChange={(e) => N(e.target.value)}
                  />
                </label>

                <label>
                  URL de l’avatar
                  <input
                    type="url"
                    value={avatar}
                    onChange={(e) => AV(e.target.value)}
                  />
                </label>

                <label>
                  Langue
                  <select>
                    <option>Français</option>
                  </select>
                </label>

                <p>Rôle : {role} · Devise : MAD</p>

                <button className="btn primary" disabled={busy}>
                  Enregistrer le profil
                </button>
              </form>
            </section>
          )}
        </main>
      </div>

      {current && (
        <div className="modal-backdrop">
          <section
            role="dialog"
            onKeyDown={(e) => {
              if (e.key === "Escape") {
                S(null);
                return;
              }

              if (e.key !== "Tab") return;

              const nodes = Array.from(
                e.currentTarget.querySelectorAll<HTMLElement>(
                  "button:not(:disabled), input:not(:disabled), select:not(:disabled), textarea:not(:disabled), summary, iframe",
                ),
              ).filter((n) => !n.closest("fieldset:disabled"));

              const first = nodes[0],
                last = nodes[nodes.length - 1];

              if (e.shiftKey && document.activeElement === first) {
                e.preventDefault();
                last?.focus();
              } else if (
                !e.shiftKey &&
                document.activeElement === last
              ) {
                e.preventDefault();
                first?.focus();
              }
            }}
            aria-modal="true"
            aria-labelledby="invoice-title"
            className="invoice-modal"
          >
            <header>
              <div>
                <span className="eyebrow">
                  {current.kind === "sale" ? "VENTE" : "ACHAT"} ·{" "}
                  {labels[current.status]}
                </span>

                <h2 id="invoice-title">
                  {current.invoice_number || "Vérifier la facture"}
                </h2>
              </div>

              <button
                autoFocus
                className="icon-btn"
                aria-label="Fermer la facture"
                onClick={() => S(null)}
              >
                <X />
              </button>
            </header>

            <div className="invoice-columns">
              <div className="document-preview">
                {preview ? (
                  current.document_name?.toLowerCase().endsWith(".pdf") ? (
                    <iframe title="Document original" src={preview} />
                  ) : (
                    <img
                      src={preview}
                      alt="Document original importé"
                    />
                  )
                ) : (
                  <div className="paper">
                    <span className="brand">{org?.name}</span>

                    <h2>FACTURE</h2>

                    <p>
                      {current.invoice_number || "Brouillon"} ·{" "}
                      {current.invoice_date}
                    </p>

                    <hr />

                    <h3>
                      {current.counterparty_name || "Client à renseigner"}
                    </h3>

                    {lines.map((l, i) => (
                      <p key={i}>
                        {l.description || "Ligne à compléter"}
                        <strong>
                          {money(l.quantity * l.unit_price)}
                        </strong>
                      </p>
                    ))}

                    <hr />

                    <p>
                      HT <strong>{money(current.subtotal)}</strong>
                    </p>

                    <p>
                      Taxes <strong>{money(current.tax_amount)}</strong>
                    </p>

                    <h3>
                      Total TTC <strong>{money(current.total)}</strong>
                    </h3>

                    <small>
                      {current.document_name
                        ? "Aperçu indisponible : réimportez le fichier dans cette session de démonstration."
                        : "Aperçu de la facture · Ne constitue pas une certification comptable."}
                    </small>
                  </div>
                )}
              </div>

              <div className="invoice-editor">
                {message && (
                  <p className="notice" role="status">
                    {message}
                  </p>
                )}

                <p className="notice subtle">
                  Saisie guidée · Aucun champ n’a été extrait automatiquement.
                </p>

                {problems.length > 0 && (
                  <div className="validation-alert">
                    <strong>Points à vérifier</strong>

                    {problems.map((p) => (
                      <p key={p}>• {p}</p>
                    ))}
                  </div>
                )}

                <fieldset disabled={busy || locked}>
                  <div className="form-grid">
                    <label>
                      Numéro
                      <input
                        required
                        value={current.invoice_number}
                        onChange={(e) =>
                          S({
                            ...current,
                            invoice_number: e.target.value,
                          })
                        }
                      />
                    </label>

                    <label>
                      {current.kind === "sale" ? "Client" : "Fournisseur"}
                      <input
                        required
                        value={current.counterparty_name}
                        onChange={(e) =>
                          S({
                            ...current,
                            counterparty_name: e.target.value,
                          })
                        }
                      />
                    </label>

                    <label>
                      Date
                      <input
                        type="date"
                        required
                        value={current.invoice_date || ""}
                        onChange={(e) =>
                          S({
                            ...current,
                            invoice_date: e.target.value,
                          })
                        }
                      />
                    </label>

                    <label>
                      Échéance
                      <input
                        type="date"
                        required
                        value={current.due_date || ""}
                        onChange={(e) =>
                          S({
                            ...current,
                            due_date: e.target.value,
                          })
                        }
                      />
                    </label>
                  </div>

                  <h3>Lignes de la facture</h3>

                  {lines.map((l, i) => (
                    <div className="line-item" key={i}>
                      <label>
                        Désignation
                        <input
                          value={l.description}
                          onChange={(e) =>
                            L((a) =>
                              a.map((x, j) =>
                                j === i
                                  ? {
                                      ...x,
                                      description: e.target.value,
                                    }
                                  : x,
                              ),
                            )
                          }
                        />
                      </label>

                      <div className="form-grid three">
                        {[
                          ["quantity", "Qté"],
                          ["unit_price", "Prix HT"],
                          ["tax_rate", "TVA %"],
                        ].map(([key, label]) => (
                          <label key={key}>
                            {label}

                            <input
                              type="number"
                              min="0"
                              step="0.01"
                              value={l[key as keyof Line]}
                              onChange={(e) =>
                                L((a) =>
                                  a.map((x, j) =>
                                    j === i
                                      ? {
                                          ...x,
                                          [key!]: Number(e.target.value),
                                        }
                                      : x,
                                  ),
                                )
                              }
                            />
                          </label>
                        ))}
                      </div>

                      <button
                        className="text-btn danger"
                        onClick={() =>
                          L((a) => a.filter((_, j) => j !== i))
                        }
                      >
                        Supprimer la ligne
                      </button>
                    </div>
                  ))}

                  <button
                    className="btn"
                    onClick={() => L((a) => [...a, newLine()])}
                  >
                    <Plus size={16} /> Ajouter une ligne
                  </button>

                  <label>
                    Notes / correction demandée
                    <textarea
                      value={current.notes}
                      onChange={(e) =>
                        S({ ...current, notes: e.target.value })
                      }
                    />
                  </label>
                </fieldset>

                <div className="total-strip">
                  <span>HT {money(current.subtotal)}</span>
                  <span>TVA {money(current.tax_amount)}</span>
                  <strong>TTC {money(current.total)}</strong>
                </div>

                {!locked && (
                  <div className="actions">
                    <button
                      className="btn"
                      disabled={busy}
                      onClick={() => void save(current.status)}
                    >
                      Enregistrer
                    </button>

                    <button
                      className="btn"
                      disabled={busy}
                      onClick={() => void save("needs_correction")}
                    >
                      Demander une correction
                    </button>

                    {processor && (
                      <button
                        className="btn primary"
                        disabled={busy || problems.length > 0}
                        onClick={() => void save("validated")}
                      >
                        Valider
                      </button>
                    )}

                    {current.kind === "sale" && (
                      <button
                        className="btn primary"
                        disabled={busy || problems.length > 0}
                        onClick={() => void save("issued")}
                      >
                        Émettre la facture
                      </button>
                    )}
                  </div>
                )}

                {current.kind === "sale" &&
                  current.status === "validated" && (
                    <button
                      className="btn primary"
                      disabled={busy}
                      onClick={() => void save("issued")}
                    >
                      Émettre pour encaissement
                    </button>
                  )}

                {locked && (
                  <p className="micro">
                    Facture finalisée : les champs sont verrouillés.
                  </p>
                )}

                {current.validated_at && (
                  <p className="notice">
                    Validée le{" "}
                    {new Date(current.validated_at).toLocaleString("fr-FR")}{" "}
                    · Auteur : {current.validated_by}
                  </p>
                )}

                {current.kind === "sale" &&
                  ["issued", "partially_paid"].includes(current.status) && (
                    <form
                      onSubmit={payment}
                      className="payment-form"
                    >
                      <h3>Enregistrer un paiement</h3>

                      <p>
                        Solde TTC :{" "}
                        {money(current.total - current.paid_amount)}
                      </p>

                      <div className="form-grid">
                        <label>
                          Montant MAD
                          <input
                            name="amount"
                            required
                            type="number"
                            min="0.01"
                            max={current.total - current.paid_amount}
                            step="0.01"
                          />
                        </label>

                        <label>
                          Date
                          <input
                            name="date"
                            required
                            type="date"
                            defaultValue={today()}
                          />
                        </label>
                      </div>

                      <label>
                        Moyen
                        <select name="method">
                          <option>Virement</option>
                          <option>Chèque</option>
                          <option>Espèces</option>
                        </select>
                      </label>

                      <button
                        disabled={busy}
                        className="btn primary"
                      >
                        Enregistrer le paiement
                      </button>
                    </form>
                  )}

                <h3>Historique des actions</h3>

                {events.length ? (
                  events.map((a, i) => (
                    <details key={i}>
                      <summary>
                        {a.action} ·{" "}
                        {new Date(a.created_at).toLocaleString("fr-FR")}
                      </summary>

                      <small>Auteur : {a.user_id}</small>

                      <pre>{JSON.stringify(a.details, null, 2)}</pre>
                    </details>
                  ))
                ) : (
                  <p className="micro">
                    Aucune modification enregistrée.
                  </p>
                )}
              </div>
            </div>
          </section>
        </div>
      )}
    </div>
  );
}

function errorText(e: unknown) {
  return e instanceof Error
    ? e.message
    : typeof e === "object" && e && "message" in e
      ? String(e.message)
      : "Une erreur est survenue. Réessayez.";
}
