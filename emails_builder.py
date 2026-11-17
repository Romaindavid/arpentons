"""Génère les emails d'un arpentage à partir de sa config (sessions/AAAA-MM-JJ.json).

Usage : python3 emails_builder.py sessions/2026-11-13.json
Écrit emails/AAAA-MM-JJ/{confirmation,invitation,relance,rappel}.html
"""
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent

FONTS = "https://fonts.googleapis.com/css2?family=Libre+Caslon+Text:wght@400;700&family=Hanken+Grotesk:wght@300;400;600;700&display=swap"

SENDER = {"name": "Collectif Arpentons !", "email": "collectif@arpentons.fr"}

# Couleurs
C = {
    "bg": "#fbf9f4",
    "primary": "#182232",
    "secondary": "#9d4400",
    "secondary_fixed": "#ffdbca",
    "surface": "#f0eee9",
    "outline": "#c5c6cd",
    "muted": "#45474c",
    "white": "#ffffff",
}

JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
        "septembre", "octobre", "novembre", "décembre"]

HEADER = f"""
<tr>
  <td align="center" style="padding:40px 24px 32px; background:{C['primary']}; border-bottom:3px solid {C['secondary']};">
    <p style="margin:0 0 8px; font-family:'Libre Caslon Text',Georgia,serif; font-size:28px; font-weight:700; letter-spacing:-0.5px; color:{C['white']};">ARPENTONS !</p>
    <span style="display:inline-block; background:{C['secondary']}; color:{C['white']}; font-family:'Hanken Grotesk',Arial,sans-serif; font-size:11px; font-weight:600; letter-spacing:0.12em; text-transform:uppercase; padding:4px 12px;">La Rochelle</span>
  </td>
</tr>"""

FOOTER = f"""
<tr>
  <td align="center" style="padding:28px 24px; background:{C['primary']};">
    <p style="margin:0 0 8px; font-family:'Libre Caslon Text',Georgia,serif; font-size:16px; color:{C['white']}; font-weight:700;">Arpentons !</p>
    <p style="margin:0; font-family:'Hanken Grotesk',Arial,sans-serif; font-size:12px; color:{C['secondary_fixed']}; opacity:0.8;">
      <a href="https://arpentons.fr" style="color:{C['secondary_fixed']}; text-decoration:none;">www.arpentons.fr</a>
      &nbsp;·&nbsp; collectif@arpentons.fr
    </p>
  </td>
</tr>"""


def wrap(body_rows):
    return f"""<!DOCTYPE html PUBLIC "-//W3C//DTD XHTML 1.0 Transitional//EN" "http://www.w3.org/TR/xhtml1/DTD/xhtml1-transitional.dtd">
<html xmlns="http://www.w3.org/1999/xhtml">
<head>
  <meta http-equiv="Content-Type" content="text/html; charset=utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <link href="{FONTS}" rel="stylesheet">
  <style>
    body,table,td {{ font-family:'Hanken Grotesk',Arial,sans-serif; }}
    a {{ color:{C['secondary']}; }}
  </style>
</head>
<body style="margin:0;padding:0;background:{C['bg']};">
<table width="100%" border="0" cellspacing="0" cellpadding="0" bgcolor="{C['bg']}">
  <tr><td align="center" style="padding:24px 0;">
    <table width="600" border="0" cellspacing="0" cellpadding="0" style="background:{C['white']};border:1px solid {C['outline']};border-collapse:collapse;">
      {HEADER}
      {body_rows}
      {FOOTER}
    </table>
  </td></tr>
</table>
</body>
</html>"""


# ── Blocs communs ────────────────────────────────────────────────────────────

def bloc_livre(s, resume, italique=False):
    style = f"margin:0; font-size:14px; line-height:1.6; color:{C['muted']};" + (" font-style:italic;" if italique else "")
    return f"""<table width="100%" border="0" cellspacing="0" cellpadding="0" style="margin-bottom:24px;">
      <tr>
        <td style="background:{C['bg']};border-left:4px solid {C['secondary_fixed']};padding:20px 24px;">
          <p style="margin:0 0 4px; font-family:'Hanken Grotesk',Arial,sans-serif; font-size:11px; font-weight:600; letter-spacing:0.12em; text-transform:uppercase; color:{C['secondary']};">Le livre à l'honneur</p>
          <p style="margin:0 0 8px; font-family:'Libre Caslon Text',Georgia,serif; font-size:17px; font-weight:700; color:{C['primary']}; font-style:italic;">« {s['titre']} » — {s['auteur']}</p>
          <p style="{style}">
            {resume}
          </p>
        </td>
      </tr>
    </table>"""


def bloc_infos(s, horaires, marge):
    return f"""<table width="100%" border="0" cellspacing="0" cellpadding="0" style="margin-bottom:{marge}px;">
      <tr>
        <td style="background:{C['surface']};border:1px solid {C['outline']};padding:20px 24px;">
          <p style="margin:0; font-size:15px; line-height:1.9; color:{C['primary']};">
            📍 <strong>Lieu :</strong> {s['lieu']}.<br>
            📅 <strong>Date :</strong> {s['date_longue']}.<br>
            🕒 <strong>Horaires :</strong> {horaires}.
          </p>
        </td>
      </tr>
    </table>"""


def bloc_bouton(libelle):
    return f"""<table width="100%" border="0" cellspacing="0" cellpadding="0" style="margin-bottom:32px;">
      <tr>
        <td align="center">
          <a href="https://arpentons.fr" style="display:inline-block; background:{C['secondary']}; color:{C['white']}; font-family:'Hanken Grotesk',Arial,sans-serif; font-size:13px; font-weight:700; letter-spacing:0.1em; text-transform:uppercase; text-decoration:none; padding:14px 32px; border:2px solid {C['primary']};">
            {libelle}
          </a>
        </td>
      </tr>
    </table>"""


def bloc_alerte(texte):
    return f"""<table width="100%" border="0" cellspacing="0" cellpadding="0" style="margin-bottom:32px;">
      <tr>
        <td style="background:{C['secondary']};padding:20px 24px;">
          <p style="margin:0; font-size:14px; line-height:1.6; color:{C['white']};">
            {texte}
          </p>
        </td>
      </tr>
    </table>"""


def entete(surtitre, titre):
    return f"""<p style="margin:0 0 6px; font-family:'Hanken Grotesk',Arial,sans-serif; font-size:11px; font-weight:600; letter-spacing:0.12em; text-transform:uppercase; color:{C['secondary']};">{surtitre}</p>
    <p style="margin:0 0 24px; font-family:'Libre Caslon Text',Georgia,serif; font-size:26px; font-weight:700; color:{C['primary']}; line-height:1.2;">{titre}</p>"""


def intro(texte):
    return f"""<p style="margin:0 0 28px; font-size:15px; line-height:1.7; color:{C['muted']};">
      {texte}
    </p>"""


def signature(salut, equipe="Le collectif Arpentons !"):
    return f"""<p style="margin:0; font-size:15px; line-height:1.7; color:{C['muted']}; font-style:italic;">
      {salut}<br>
      <strong style="font-style:normal; color:{C['primary']};">{equipe}</strong>
    </p>"""


def corps(*blocs):
    contenu = "\n\n    ".join(blocs)
    return f"""
<tr>
  <td style="padding:40px 36px 32px;">

    {contenu}

  </td>
</tr>"""


# ── Les quatre emails ────────────────────────────────────────────────────────

def confirmation(s):
    return wrap(corps(
        "<!-- Titre -->\n    " + entete("Inscription confirmée", "C'est confirmé !"),
        intro("Bonjour,<br><br>\n      Ton inscription pour la prochaine session d'arpentage est bien enregistrée. On a hâte de partager ce moment de lecture collective avec toi !"),
        "<!-- Infos pratiques -->\n    " + bloc_infos(s, f"{s['accueil']} (accueil/apéro) — {s['debut']} (début de l'atelier)", 24),
        "<!-- Livre -->\n    " + bloc_livre(s, s['resume_court']),
        f"""<!-- Note livre -->
    <table width="100%" border="0" cellspacing="0" cellpadding="0" style="margin-bottom:24px;">
      <tr>
        <td style="background:{C['surface']};border:1px solid {C['outline']};padding:20px 24px;">
          <p style="margin:0; font-size:14px; line-height:1.6; color:{C['muted']};">
            <strong style="color:{C['primary']};">Note sur le livre :</strong> Le collectif se charge de l'achat du livre pour toutes les sessions. Le jour J, une cagnotte sera disponible pour une contribution libre et consciente (entre une dizaine et une vingtaine d'euros).
          </p>
        </td>
      </tr>
    </table>""",
        f"""<!-- Programme -->
    <p style="margin:0 0 12px; font-family:'Libre Caslon Text',Georgia,serif; font-size:17px; font-weight:700; color:{C['primary']};">Au programme</p>
    <table width="100%" border="0" cellspacing="0" cellpadding="0" style="margin-bottom:28px;">
      <tr><td style="padding:8px 0; border-bottom:1px solid {C['outline']}; font-size:14px; color:{C['muted']}; line-height:1.5;">
        <strong style="color:{C['primary']};">{s['accueil']} — Accueil &amp; Apéro</strong><br>
        On grignote, on discute. N'hésite pas à apporter un petit truc à partager !
      </td></tr>
      <tr><td style="padding:8px 0; border-bottom:1px solid {C['outline']}; font-size:14px; color:{C['muted']}; line-height:1.5;">
        <strong style="color:{C['primary']};">{s['debut']} — Démarrage</strong><br>
        Début de la lecture (merci d'être ponctuel·le).
      </td></tr>
      <tr><td style="padding:8px 0; font-size:14px; color:{C['muted']}; line-height:1.5;">
        <strong style="color:{C['primary']};">{s['fin']} — Fin</strong><br>
        Clôture de l'atelier.
      </td></tr>
    </table>""",
        "<!-- Alerte -->\n    " + bloc_alerte(
            "<strong>⚠️ Important :</strong> L'arpentage est un puzzle humain. Si tu manques à l'appel, ta partie du livre manquera à tout le groupe !<br><br>\n"
            "            <strong>En cas de retard ou d'annulation de dernière minute :</strong><br>\n"
            f"            Prévenir {s['contact']['prenom']} au <strong>{s['contact']['tel']}</strong>."),
        signature("À très vite,", "L'équipe Arpentons !"),
    ))


def invitation(s):
    return wrap(corps(
        "<!-- Accroche -->\n    " + entete("Prochain rendez-vous", "Le prochain arpentage arrive..."),
        intro("Salut !<br><br>\n      C'est l'heure de se retrouver pour une nouvelle session de lecture collective."),
        "<!-- Livre -->\n    " + bloc_livre(s, s['resume_long'], italique=True),
        "<!-- Infos pratiques -->\n    " + bloc_infos(s, f"{s['debut']} — {s['fin']} (accueil dès {s['accueil_court']})", 28),
        "<!-- CTA -->\n    " + bloc_bouton("JE M'INSCRIS À LA SESSION"),
        f"""<!-- Méthode -->
    <p style="margin:0 0 12px; font-family:'Libre Caslon Text',Georgia,serif; font-size:17px; font-weight:700; color:{C['primary']};">Rappel de la méthode</p>
    <p style="margin:0 0 28px; font-size:14px; line-height:1.7; color:{C['muted']};">
      Pas besoin d'avoir lu le livre ! On le déchire sur place, on se partage les pages, on lit un peu et on met tout en commun. C'est simple, c'est convivial et on en ressort toujours moins bête.
    </p>""",
        "<!-- Alerte -->\n    " + bloc_alerte("<strong>⚠️ Important :</strong> L'arpentage est un puzzle humain. Si tu t'inscris, on compte vraiment sur toi car chaque partie du livre compte pour le groupe !"),
        signature("À très vite,"),
    ))


def relance(s):
    return wrap(corps(
        "<!-- Accroche -->\n    " + entete(s['date_courte_jour'], "Il reste des places !"),
        intro(f"Salut !<br><br>\n      {s['relance_accroche']} Pas besoin de l'avoir lu, ni d'y connaître quoi que ce soit : on le découvre ensemble."),
        "<!-- Livre -->\n    " + bloc_livre(s, s['resume_court']),
        "<!-- Infos pratiques -->\n    " + bloc_infos(s, f"{s['debut']} — {s['fin']} (accueil dès {s['accueil_court']})", 28),
        "<!-- CTA -->\n    " + bloc_bouton("JE M'INSCRIS"),
        signature(f"À {s['jour']}, on l'espère !"),
    ))


def rappel(s):
    return wrap(corps(
        "<!-- Accroche -->\n    " + entete("Rappel", "C'est demain !"),
        intro("Salut {{ contact.PRENOM }},<br><br>\n"
              f"      Petit rappel : on se retrouve demain soir pour arpenter ensemble <em>« {s['titre']} »</em> {s['de_auteur']}. On compte sur toi !"),
        "<!-- Infos pratiques -->\n    " + bloc_infos(s, f"{s['accueil']} (accueil/apéro) — {s['debut']} (début de l'atelier) — {s['fin']} (fin)", 24),
        f"""<p style="margin:0 0 24px; font-size:14px; line-height:1.6; color:{C['muted']};">
      N'hésite pas à apporter un petit truc à grignoter ou à boire pour l'apéro. Le livre est fourni : une cagnotte sera là pour une contribution libre et consciente.
    </p>""",
        "<!-- Alerte -->\n    " + bloc_alerte(f"<strong>⚠️ Important :</strong> L'arpentage est un puzzle humain. Si tu ne peux finalement pas venir, préviens {s['contact']['prenom']} au <strong>{s['contact']['tel']}</strong> le plus tôt possible !"),
        signature("À demain,"),
    ))


GABARITS = {"confirmation": confirmation, "invitation": invitation, "relance": relance, "rappel": rappel}


# ── Config d'un arpentage ────────────────────────────────────────────────────

def charger(chemin):
    """Lit la config et calcule les champs dérivés (dates en toutes lettres, élision…)."""
    chemin = Path(chemin)
    s = json.loads(chemin.read_text(encoding="utf-8"))
    s["_chemin"] = chemin
    d = date.fromisoformat(s["date"])
    s["jour"] = JOURS[d.weekday()]
    s["date_courte"] = f"{d.day} {MOIS[d.month - 1]}"
    s["date_courte_jour"] = f"{s['jour'].capitalize()} {s['date_courte']}"
    s["date_longue"] = f"{s['date_courte_jour']} {d.year}"
    s["accueil_court"] = s["accueil"].replace("h00", "h")
    s["de_auteur"] = ("d'" if s["auteur"][0] in "AEIOUYÉÈÊÀÂaeiouyéèêàâ" else "de ") + s["auteur"]
    s.setdefault("relance_accroche",
                 f"{s['jour'].capitalize()}, rejoins-nous pour arpenter <em>« {s['titre']} »</em> {s['de_auteur']}.")
    return s


def campagnes(s):
    """Nom, objet, aperçu et destinataires de chaque campagne (surchargés par la config)."""
    listes = s["listes"]
    inscrits = listes.get("inscrits")
    defauts = {
        "invitation": {
            "name": f"Invitation - arpentage du {s['date_courte']}",
            "subject": f"Le prochain arpentage — {s['date_courte']} !",
            "previewText": f"Inscris-toi à la prochaine session — {s['jour']} {s['date_courte']} à La Rochelle.",
            "recipients": {"listIds": listes["diffusion"]},
        },
        "relance": {
            "name": f"Relance - arpentage du {s['date_courte']}",
            "subject": f"Il reste des places — {s['date_courte']} !",
            "previewText": f"Il reste des places — {s['jour']} {s['date_courte']}, {s['debut']}, à La Rochelle.",
            "recipients": {"listIds": [i for i in listes["diffusion"] if i != inscrits],
                           "exclusionListIds": [inscrits] if inscrits else []},
        },
        "rappel": {
            "name": f"Rappel J-1 - arpentage du {s['date_courte']}",
            "subject": f"C'est demain - on vous attend dès {s['accueil_court']} !",
            "previewText": f"Rappel : on arpente « {s['titre']} » demain soir à {s['debut']}.",
            "recipients": {"listIds": [inscrits] if inscrits else []},
        },
    }
    out = {}
    for nom, d in defauts.items():
        d.update(s.get("campagnes", {}).get(nom, {}))
        d["sender"] = SENDER
        out[nom] = d
    return out


def generer(s):
    """Renvoie {nom: html} et écrit emails/<date>/<nom>.html."""
    dossier = ROOT / "emails" / s["date"]
    dossier.mkdir(parents=True, exist_ok=True)
    htmls = {}
    for nom, gabarit in GABARITS.items():
        htmls[nom] = gabarit(s)
        (dossier / f"{nom}.html").write_text(htmls[nom], encoding="utf-8")
    return htmls


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    session = charger(sys.argv[1])
    generer(session)
    print(f"OK — emails/{session['date']}/ généré")
