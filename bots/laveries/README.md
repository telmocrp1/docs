# Bot laveries automatiques (NAF 9601B)

Extrait depuis societe.com toutes les entreprises dont le code NAF est `9601B`
(Blanchisserie-teinturerie de détail), filtre pour ne garder que les probables
**laveries automatiques** (mot-clé dans la dénomination **ou** effectif salarié
= 0), puis récupère l'**historique du chiffre d'affaires** (N, N-1, N-2, N-3)
pour visualiser la tendance. Le tout est exporté dans un seul CSV propre.

## Installation

```bash
cd bots/laveries
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## Utilisation

Lancé depuis la racine du repo pour que l'import `bots.laveries` fonctionne :

```bash
# Depuis /home/user/docs
python -m bots.laveries.run --max-pages 2 --limit 20          # run de test
python -m bots.laveries.run --out bots/laveries/output/laveries_9601B.csv
python -m bots.laveries.run --refresh-list                    # ignore le cache
```

Options :
- `--max-pages N` : limite le nombre de pages de résultats parcourues (par
  défaut : tout).
- `--limit N` : n'enrichit que les N premières entreprises (utile en debug).
- `--refresh-list` : force la ré-extraction de la liste SIREN (ignore le cache
  `output/companies_list.json`).
- `--out PATH` : chemin du CSV final (par défaut `output/laveries_9601B.csv`).

## Colonnes du CSV

| Colonne | Description |
|---|---|
| `siren` | Numéro SIREN |
| `denomination` | Raison sociale |
| `adresse`, `code_postal`, `ville` | Adresse du siège |
| `effectif` | Tranche Insee (`NN`, `00`, `01`, …) |
| `date_creation` | Date de création de l'entreprise |
| `ca_dernier`, `annee_ca_dernier` | Dernier CA connu et exercice associé |
| `ca_n_1`, `ca_n_2`, `ca_n_3` | CA des exercices précédents |
| `variation_pct` | Variation % entre `ca_n_1` et `ca_dernier` |
| `tendance` | `hausse` / `baisse` / `stable` / `inconnue` |
| `url_fiche` | URL de la fiche societe.com |

Le CSV utilise `;` comme séparateur pour ouverture directe dans Excel FR.

## Test rapide du parseur

```bash
python -m bots.laveries.enrich_company 552032534
```

## Avertissement

Le scraping de societe.com est contraire aux CGU du site et peut déclencher
un blocage IP. Le bot applique un délai aléatoire (1,5–3,5 s) entre chaque
requête, fait tourner les User-Agents et effectue des retries exponentiels,
mais il reste à utiliser avec parcimonie (usage interne, volume modéré). Une
alternative plus propre à terme : API Sirene INSEE + comptes annuels INPI.
