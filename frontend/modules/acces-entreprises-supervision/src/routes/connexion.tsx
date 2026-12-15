import { createFileRoute } from "@tanstack/react-router";
import { useState, useEffect } from "react";
import { getAccessToken, module1 } from "@/lib/module1-api";
export const Route = createFileRoute("/connexion")({ component: ConnexionPage });
function ConnexionPage() {
  const [isSigningUp, setIsSigningUp] = useState(false),
    [isSubmitting, setIsSubmitting] = useState(false),
    [message, setMessage] = useState("");
  useEffect(() => setIsSigningUp(location.search.includes("inscription")), []);
  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setIsSubmitting(true);
    setMessage("");
    const formData = new FormData(event.currentTarget);
    try {
      const email = String(formData.get("email")),
        password = String(formData.get("password"));
      if (isSigningUp) {
        const kind = String(formData.get("kind"));
        await module1.auth.register({
          email,
          password,
          full_name: String(formData.get("name")),
        });
        await module1.createOrganization({
          name: String(formData.get("organization")),
          kind: kind === "accounting_firm" ? "accounting_firm" : "company",
        });
      } else {
        await module1.auth.login({ email, password });
      }
      location.assign("/espace");
    } catch (e) {
      if (getAccessToken()) {
        location.assign("/espace");
        return;
      }
      setMessage(e instanceof Error ? e.message : "Connexion impossible.");
    } finally {
      setIsSubmitting(false);
    }
  }
  return (
    <main className="finance auth-page">
      <a className="brand" href="/">
        ◈ mizane
      </a>
      <section className="panel auth-card">
        <span className="eyebrow">VOTRE ESPACE FINANCIER</span>
        <h1>{isSigningUp ? "Bienvenue chez vous." : "Heureux de vous retrouver."}</h1>
        <p>Entreprises et comptables, avançons ensemble.</p>
        <div className="tabs">
          <button onClick={() => setIsSigningUp(false)} className={!isSigningUp ? "active" : ""}>
            Connexion
          </button>
          <button onClick={() => setIsSigningUp(true)} className={isSigningUp ? "active" : ""}>
            Inscription
          </button>
        </div>
        <form onSubmit={handleSubmit}>
          {isSigningUp && (
            <>
              <label>
                Nom complet
                <input name="name" required autoComplete="name" />
              </label>
              <label>
                Type d’espace
                <select
                  name="kind"
                  defaultValue={
                    typeof window !== "undefined" && location.search.includes("cabinet")
                      ? "accounting_firm"
                      : "company"
                  }
                >
                  <option value="company">Entreprise</option>
                  <option value="accounting_firm">Cabinet comptable</option>
                </select>
              </label>
              <label>
                Nom de l’organisation
                <input name="organization" required autoComplete="organization" />
              </label>
            </>
          )}
          <label>
            E-mail
            <input name="email" type="email" required autoComplete="email" />
          </label>
          <label>
            Mot de passe
            <input
              name="password"
              type="password"
              minLength={8}
              required
              autoComplete={isSigningUp ? "new-password" : "current-password"}
            />
          </label>
          <button className="btn primary" disabled={isSubmitting}>
            {isSubmitting
              ? "Veuillez patienter…"
              : isSigningUp
                ? "Créer mon compte"
                : "Se connecter"}
          </button>
        </form>
        {message && (
          <p role="status" className="notice">
            {message}
          </p>
        )}
        <a href="/demo">Découvrir sans créer de compte →</a>
      </section>
    </main>
  );
}
