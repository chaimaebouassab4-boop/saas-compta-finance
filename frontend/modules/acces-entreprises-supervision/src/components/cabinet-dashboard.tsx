import type { Member } from "@/lib/module1-api";
import { roleLabel } from "@/lib/demo-cabinet";

type MembersState = "loading" | "ready" | "error" | "forbidden" | "idle";

export function CabinetDashboard({
  demo,
  organizationName,
  dossiersReady,
  pending,
  corrections,
  dossierError,
  onRetryDossiers,
  membersState,
  members,
  onRetryMembers,
}: {
  demo: boolean;
  organizationName: string;
  dossiersReady: boolean;
  pending: number | null;
  corrections: number | null;
  dossierError: string;
  onRetryDossiers: () => void;
  membersState: MembersState;
  members: Member[];
  onRetryMembers: () => void;
}) {
  const emptyQueue = dossiersReady && pending === 0 && corrections === 0;
  const accountants = members.filter((member) => member.role === "accountant");
  return (
    <section className="panel supervision-panel" role="region" aria-labelledby="supervision-title">
      <div className="section-top">
        <div>
          <h2 id="supervision-title">Dossiers à superviser</h2>
          <p>
            Organisation affichée : <strong>{organizationName}</strong>. Le choix se fait dans la
            liste Organisation, aussi au clavier.
          </p>
        </div>
      </div>
      <p className="micro">
        {demo
          ? "Chiffres du jeu fictif de cette session. Ils ne viennent pas d’une base réelle."
          : "Dossiers à traiter et corrections attendues : compteurs renvoyés par l’API de supervision. Aucun chiffre de remplacement n’est affiché si cette API ne répond pas."}
      </p>
      {!dossiersReady && !dossierError && (
        <p role="status" className="loading">
          Chargement des dossiers…
        </p>
      )}
      {dossierError && (
        <div className="notice alert" role="alert">
          <p>Les compteurs de dossiers sont indisponibles. {dossierError}</p>
          <button type="button" className="btn" onClick={onRetryDossiers}>
            Réessayer le chargement
          </button>
        </div>
      )}
      {dossiersReady && pending != null && corrections != null && (
        <div className="stat-grid supervision-stats">
          <article className="stat-card">
            <span>Dossiers à traiter</span>
            <strong>{pending}</strong>
            <small>Importés, à vérifier ou à corriger</small>
          </article>
          <article className="stat-card">
            <span>Corrections attendues</span>
            <strong>{corrections}</strong>
            <small>Statut « à corriger » uniquement</small>
          </article>
        </div>
      )}
      {emptyQueue && (
        <div className="empty compact">
          <h3>Aucun dossier en attente</h3>
          <p>Cette organisation n’a ni pièce à traiter ni correction attendue.</p>
        </div>
      )}
      <h3>Membres et comptables affectés</h3>
      {membersState === "loading" && (
        <p role="status" className="loading">
          Chargement des membres…
        </p>
      )}
      {membersState === "forbidden" && (
        <p>La liste des membres est réservée au responsable de cette organisation.</p>
      )}
      {membersState === "error" && (
        <div className="notice alert" role="alert">
          <p>Impossible de charger les membres.</p>
          <button type="button" className="btn" onClick={onRetryMembers}>
            Réessayer les membres
          </button>
        </div>
      )}
      {membersState === "ready" && members.length === 0 && (
        <div className="empty compact">
          <h3>Aucun membre</h3>
          <p>Cette organisation n’a pas encore d’autre accès à afficher.</p>
        </div>
      )}
      {membersState === "ready" && members.length > 0 && (
        <>
          <p className="micro">
            {accountants.length} comptable{accountants.length > 1 ? "s" : ""} affecté
            {accountants.length > 1 ? "s" : ""} à cette organisation.
          </p>
          <div className="table-scroll">
            <table className="member-table">
              <caption>Membres de {organizationName}</caption>
              <thead>
                <tr>
                  <th scope="col">Nom</th>
                  <th scope="col">Rôle</th>
                  <th scope="col">Adresse fictive ou de compte</th>
                </tr>
              </thead>
              <tbody>
                {members.map((member) => (
                  <tr key={member.id}>
                    <td>{member.full_name}</td>
                    <td>
                      <span className={member.role === "accountant" ? "badge accountant" : "badge"}>
                        {roleLabel(member.role)}
                      </span>
                    </td>
                    <td>{member.email}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </section>
  );
}
