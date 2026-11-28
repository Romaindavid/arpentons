"""Prépare et envoie les emails Brevo d'un arpentage à partir de sa config.

Sans --appliquer, chaque commande montre seulement ce qu'elle ferait.

  python3 brevo_campaign.py verifier
  python3 brevo_campaign.py liste      sessions/AAAA-MM-JJ.json [--appliquer]
  python3 brevo_campaign.py brouillons sessions/AAAA-MM-JJ.json [confirmation invitation relance rappel] [--appliquer]
  python3 brevo_campaign.py test       sessions/AAAA-MM-JJ.json <campagne> [--a email] [--appliquer]
  python3 brevo_campaign.py envoyer    sessions/AAAA-MM-JJ.json <campagne> [--le 2026-11-12T18:00:00+01:00] [--appliquer]

Clé API : variable BREVO_API_KEY, sinon fichier .env.local, sinon aucune
(dans un environnement cloud Claude Code, le proxy l'ajoute pour api.brevo.com).
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import emails_builder as eb

ROOT = Path(__file__).resolve().parent
API = "https://api.brevo.com/v3"
TEMPLATE_CONFIRMATION = 5
ADRESSE_TEST = "collectif@arpentons.fr"
DOSSIER_LISTES = 1
CAMPAGNES = ("invitation", "relance", "rappel")


# ── Accès à l'API ────────────────────────────────────────────────────────────

def _cle():
    cle = os.environ.get("BREVO_API_KEY", "")
    env = ROOT / ".env.local"
    if not cle and env.exists():
        cle = env.read_text(encoding="utf-8")
    m = re.search(r"xkeysib-[0-9a-f]{64}-[A-Za-z0-9]{16}", cle)
    return m.group(0) if m else None


def api(methode, chemin, corps=None):
    """Appelle Brevo via curl (fonctionne aussi derrière le proxy cloud). Renvoie (code, json)."""
    cle = _cle()
    config = f'header = "api-key: {cle}"\n' if cle else ""
    args = ["curl", "-sS", "-K", "-", "-X", methode,
            "-H", "accept: application/json", "-H", "content-type: application/json",
            "-w", "\n%{http_code}", API + chemin]
    if corps is not None:
        args += ["--data-binary", json.dumps(corps)]
    sortie = subprocess.run(args, input=config, capture_output=True, text=True)
    if sortie.returncode:
        sys.exit(f"curl a échoué : {sortie.stderr.strip()}")
    texte, code = sortie.stdout.rsplit("\n", 1)
    try:
        return int(code), (json.loads(texte) if texte.strip() else None)
    except ValueError:
        return int(code), texte


def exiger(code, reponse, action):
    if code >= 300:
        sys.exit(f"Échec — {action} : HTTP {code} {reponse}")
    return reponse


# ── Config ───────────────────────────────────────────────────────────────────

def sauver(s):
    """Réécrit la config en ne gardant que les champs saisis (pas les champs dérivés)."""
    brut = json.loads(s["_chemin"].read_text(encoding="utf-8"))
    brut["listes"] = s["listes"]
    brut["brevo"] = s.get("brevo", {})
    s["_chemin"].write_text(json.dumps(brut, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def etat(s, nom):
    return s.setdefault("brevo", {}).setdefault("campagnes", {}).setdefault(nom, {})


def empreinte(payload):
    """Empreinte du contenu qui compte : HTML, objet, aperçu, destinataires."""
    cles = ("htmlContent", "subject", "previewText", "recipients")
    contenu = {k: payload.get(k) for k in cles}
    contenu["recipients"] = {k: sorted(v) for k, v in (payload.get("recipients") or {}).items() if v}
    return hashlib.sha256(json.dumps(contenu, sort_keys=True,
                                     ensure_ascii=False).encode()).hexdigest()[:16]


def version_brevo(c):
    """Même empreinte, calculée sur une campagne lue dans Brevo."""
    r = c.get("recipients", {})
    return empreinte({"htmlContent": c.get("htmlContent"), "subject": c.get("subject"),
                      "previewText": c.get("previewText") or "",
                      "recipients": {k: v for k, v in (("listIds", r.get("lists", [])),
                                                       ("exclusionListIds", r.get("exclusionLists", [])))
                                     if v or k == "listIds"}})


def payloads(s):
    htmls = eb.generer(s)
    out = eb.campagnes(s)
    for nom in out:
        out[nom]["htmlContent"] = htmls[nom]
        if not out[nom]["recipients"].get("exclusionListIds"):
            out[nom]["recipients"].pop("exclusionListIds", None)
    return htmls, out


# ── Commandes ────────────────────────────────────────────────────────────────

def cmd_verifier(_):
    compte = exiger(*api("GET", "/account"), "lire le compte")
    print(f"Compte : {compte.get('companyName')} — {[p.get('type') for p in compte.get('plan', [])]}")
    listes = exiger(*api("GET", "/contacts/lists?limit=50&sort=desc"), "lire les listes")
    for l in listes.get("lists", []):
        print(f"  liste {l['id']:>3} : {l['name']} ({l.get('uniqueSubscribers')} contacts)")


def cmd_liste(a):
    s = eb.charger(a.session)
    nom = f"{s['date_courte']} - {s['auteur']}"
    if s["listes"].get("inscrits"):
        print(f"La config a déjà une liste d'inscrit·es : n°{s['listes']['inscrits']}. Rien à faire.")
        return
    print(f"Créer la liste « {nom} » (dossier {DOSSIER_LISTES}) et l'enregistrer dans {a.session}.")
    if not a.appliquer:
        return print("(simulation — ajouter --appliquer)")
    r = exiger(*api("POST", "/contacts/lists", {"name": nom, "folderId": DOSSIER_LISTES}), "créer la liste")
    s["listes"]["inscrits"] = r["id"]
    sauver(s)
    print(f"Liste n°{r['id']} créée. Pense à mettre listIds: [{r['id']}] dans api/register.js.")


def cmd_brouillons(a):
    s = eb.charger(a.session)
    htmls, p = payloads(s)
    noms = a.campagnes or ["confirmation", *CAMPAGNES]
    inconnues = set(noms) - {"confirmation", *CAMPAGNES}
    if inconnues:
        sys.exit(f"Campagne inconnue : {', '.join(sorted(inconnues))}")
    for nom in noms:
        if nom == "confirmation":
            print(f"• Modèle transactionnel n°{TEMPLATE_CONFIRMATION} (confirmation d'inscription) : mise à jour du HTML")
            if a.appliquer:
                exiger(*api("PUT", f"/smtp/templates/{TEMPLATE_CONFIRMATION}", {"htmlContent": htmls[nom]}),
                       "mettre à jour la confirmation")
            continue
        if nom == "rappel":
            inscrits = s["listes"].get("inscrits")
            if not inscrits:
                print("• rappel : ignoré, pas encore de liste d'inscrit·es (commande liste)")
                continue
            liste = exiger(*api("GET", f"/contacts/lists/{inscrits}"), "lire la liste des inscrit·es")
            if not liste.get("uniqueSubscribers", liste.get("totalSubscribers")):
                print(f"• rappel : ignoré, la liste n°{inscrits} est encore vide "
                      "(Brevo refuse une campagne sans destinataire) — relancer quand il y aura des inscrit·es")
                continue
        e = etat(s, nom)
        payload = p[nom]
        dest = payload["recipients"]
        print(f"• {nom} : « {payload['subject']} » → listes {dest['listIds']}"
              + (f", sauf {dest['exclusionListIds']}" if dest.get("exclusionListIds") else ""))
        if e.get("id"):
            code, c = api("GET", f"/emailCampaigns/{e['id']}")
            statut = exiger(code, c, "lire la campagne")["status"]
            if statut != "draft":
                print(f"  campagne n°{e['id']} déjà « {statut} » : non modifiée")
                e["statut"] = statut
                continue
            print(f"  mise à jour du brouillon n°{e['id']}")
            if a.appliquer:
                exiger(*api("PUT", f"/emailCampaigns/{e['id']}", payload), "mettre à jour la campagne")
        else:
            print("  création d'un brouillon")
            if a.appliquer:
                r = exiger(*api("POST", "/emailCampaigns", payload), "créer la campagne")
                e["id"] = r["id"]
                print(f"  brouillon n°{r['id']} créé")
        if a.appliquer:
            e.update(statut="draft", empreinte=empreinte(payload))
            e.pop("teste", None)
            sauver(s)  # à chaque campagne : un échec plus loin ne fait pas perdre les numéros créés
    if not a.appliquer:
        print(f"(simulation — HTML écrit dans emails/{s['date']}/ ; ajouter --appliquer pour Brevo)")


def campagne_prete(s, nom, p):
    """Vérifie que le brouillon Brevo est bien celui généré localement. Renvoie (id, empreinte)."""
    e = etat(s, nom)
    if not e.get("id"):
        sys.exit(f"Pas de brouillon « {nom} » : lancer d'abord la commande brouillons.")
    c = exiger(*api("GET", f"/emailCampaigns/{e['id']}"), "lire la campagne")
    if c["status"] != "draft":
        sys.exit(f"La campagne n°{e['id']} est « {c['status']} », plus un brouillon.")
    locale = empreinte(p[nom])
    if version_brevo(c) != locale:
        sys.exit(f"Le brouillon n°{e['id']} dans Brevo ne correspond plus à la config "
                 "(modifié dans Brevo, ou config changée). Relancer brouillons --appliquer, "
                 "ou reporter la modification dans le JSON.")
    return e["id"], locale


def cmd_test(a):
    s = eb.charger(a.session)
    _, p = payloads(s)
    id_, locale = campagne_prete(s, a.campagne, p)
    print(f"Envoi test du brouillon n°{id_} ({a.campagne}) à {a.a}.")
    if not a.appliquer:
        return print("(simulation — ajouter --appliquer)")
    exiger(*api("POST", f"/emailCampaigns/{id_}/sendTest", {"emailTo": [a.a]}), "envoyer le test")
    etat(s, a.campagne)["teste"] = {"empreinte": locale, "a": a.a, "le": datetime.now().isoformat(timespec="minutes")}
    sauver(s)
    print("Test envoyé. Vérifie la boîte de réception (et les spams) avant d'envoyer.")


def cmd_envoyer(a):
    s = eb.charger(a.session)
    _, p = payloads(s)
    id_, locale = campagne_prete(s, a.campagne, p)
    teste = etat(s, a.campagne).get("teste", {})
    if teste.get("empreinte") != locale:
        sys.exit("Pas d'envoi test sur cette version exacte : lancer d'abord la commande test.")
    dest = p[a.campagne]["recipients"]
    quand = f"programmé le {a.le}" if a.le else "envoyé MAINTENANT"
    print(f"Brouillon n°{id_} ({a.campagne}, testé le {teste['le']}) {quand} → listes {dest['listIds']}"
          + (f", sauf {dest['exclusionListIds']}" if dest.get("exclusionListIds") else ""))
    if not a.appliquer:
        return print("(simulation — ajouter --appliquer)")
    if a.le:
        exiger(*api("PUT", f"/emailCampaigns/{id_}", {"scheduledAt": a.le}), "programmer la campagne")
    else:
        exiger(*api("POST", f"/emailCampaigns/{id_}/sendNow"), "envoyer la campagne")
    etat(s, a.campagne)["statut"] = "programmée" if a.le else "envoyée"
    sauver(s)
    print("Fait.")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("verifier").set_defaults(f=cmd_verifier)
    for nom, f in (("liste", cmd_liste), ("brouillons", cmd_brouillons), ("test", cmd_test), ("envoyer", cmd_envoyer)):
        sp = sub.add_parser(nom)
        sp.add_argument("session")
        if nom == "brouillons":
            sp.add_argument("campagnes", nargs="*", help="confirmation, invitation, relance, rappel (défaut : toutes)")
        if nom in ("test", "envoyer"):
            sp.add_argument("campagne", choices=CAMPAGNES)
        if nom == "test":
            sp.add_argument("--a", default=ADRESSE_TEST, help="adresse de l'envoi test")
        if nom == "envoyer":
            sp.add_argument("--le", help="programmer à cette date ISO 8601 au lieu d'envoyer tout de suite")
        sp.add_argument("--appliquer", action="store_true", help="agir vraiment (sinon simulation)")
        sp.set_defaults(f=f)
    a = p.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
