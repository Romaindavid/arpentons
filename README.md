# Arpentons !

Site du collectif de lecture « Arpentons ! » à La Rochelle : une page statique (`index.html`)
et deux fonctions Vercel qui parlent à Brevo (`api/register.js` pour les inscriptions,
`api/newsletter.js` pour la liste de diffusion). Le site est déployé par Vercel à chaque push sur `main`.

## Nouvel arpentage

1. **Config** : copier la session précédente dans `sessions/AAAA-MM-JJ.json` et changer date, horaires, lieu,
   titre, auteur·ice, couverture, résumés, contact. Retirer `listes.inscrits` et le bloc `brevo`.
   Les noms, objets et aperçus des campagnes ont des valeurs par défaut ; on peut les remplacer dans `campagnes`.
2. **Liste des inscrit·es** : `python3 brevo_campaign.py liste sessions/AAAA-MM-JJ.json --appliquer`
   crée la liste « jour mois - Auteur·ice » et note son numéro dans le JSON.
3. **Site** : mettre ce numéro dans `listIds` de `api/register.js`, mettre à jour l'arpentage dans `index.html`
   (date, livre, couverture) et faire passer le précédent dans « Déjà arpentés ».
4. **Emails** : `python3 brevo_campaign.py brouillons sessions/AAAA-MM-JJ.json --appliquer`
   met à jour la confirmation (modèle transactionnel n°5) et crée ou met à jour les brouillons
   invitation, relance et rappel. Le HTML est aussi écrit dans `emails/AAAA-MM-JJ/`.
5. **Test puis envoi**, pour chaque campagne au bon moment :
   ```
   python3 brevo_campaign.py test    sessions/AAAA-MM-JJ.json invitation --appliquer
   python3 brevo_campaign.py envoyer sessions/AAAA-MM-JJ.json invitation --appliquer
   python3 brevo_campaign.py envoyer sessions/AAAA-MM-JJ.json invitation --le 2026-12-01T10:00:00+01:00 --appliquer
   ```
6. Commit et push.

| Campagne | Destinataires | Quand |
|---|---|---|
| invitation | `listes.diffusion` | 1 à 2 semaines avant |
| relance | `listes.diffusion` sauf `listes.inscrits` | quelques jours avant |
| rappel | `listes.inscrits` | la veille |

## Garde-fous

- Sans `--appliquer`, chaque commande montre ce qu'elle ferait, sans rien changer dans Brevo.
- `envoyer` refuse si le brouillon dans Brevo ne correspond plus à la config (modifié à la main dans Brevo,
  ou JSON changé depuis) et s'il n'y a pas eu d'envoi test sur cette version exacte.
- `python3 brevo_campaign.py verifier` lit le compte et les listes, pour contrôler l'accès à l'API.

## Clé API Brevo

Jamais dans le code ni dans un fichier versionné. Le script la prend dans la variable `BREVO_API_KEY`,
sinon dans `.env.local` (ignoré par git), sinon n'en envoie aucune : dans un environnement cloud Claude Code,
elle est stockée en « network secret » pour `api.brevo.com` (en-tête `api-key`, sans préfixe) et ajoutée par le proxy.
Sur Vercel, elle est dans la variable d'environnement `BREVO_API_KEY` du projet.

## Pièges connus

- Les fonctions Vercel doivent **attendre** chaque appel à Brevo avant de répondre : sinon l'appel ne part jamais.
- Brevo refuse deux contacts avec le même numéro (`SMS`) : `api/register.js` se rabat alors sur l'attribut `TELEPHONE`.
- Hotmail/Outlook classent parfois nos mails en spam, malgré DKIM et DMARC en place.
- Brevo refuse de créer une campagne vers une liste vide : le brouillon `rappel` n'est créé qu'une fois
  qu'il y a au moins un·e inscrit·e. Relancer `brouillons … rappel --appliquer` après les premières inscriptions.
