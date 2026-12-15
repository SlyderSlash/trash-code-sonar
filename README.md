# TrashCode Python

> ⚠️ **Application VOLONTAIREMENT vulnérable et de mauvaise qualité.**
> Support de démonstration pour **SonarCloud** (analyse statique) et **OWASP ZAP** (analyse dynamique).
> Ne jamais l'exposer sur Internet, ne jamais y mettre de vraies données. Tous les secrets du dépôt sont factices.

## Lancer l'application

```bash
# Python 3.11 à 3.13 (Flask 2.2 ancien, volontairement)
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
python -m app.main        # http://localhost:5000
```

Ou avec Docker :

```bash
docker build -t trashcode . && docker run --rm -p 5000:5000 trashcode
```

## Démo 1 : SonarCloud (SAST)

1. Poussez le dépôt sur GitHub.
2. Sur [sonarcloud.io](https://sonarcloud.io) : *Analyze new project* → importez le dépôt.
3. Mettez à jour `sonar.organization` et `sonar.projectKey` dans `sonar-project.properties`.
4. Ajoutez le secret GitHub `SONAR_TOKEN` (Settings → Secrets → Actions). Désactivez l'« Automatic Analysis » dans SonarCloud (la CI s'en charge, avec la couverture).
5. Un push sur `main` déclenche `.github/workflows/sonarcloud.yml`.

Ce que SonarCloud devrait remonter : secrets en dur, injections SQL / commande, XSS, `eval`, désérialisation, SSRF, `verify=False`, MD5, `random`, `debug=True`, ReDoS, complexité cognitive, duplication, code mort, `except` nu, couverture très faible, Quality Gate en échec.

## Démo 2 : OWASP ZAP (DAST)

Application lancée sur le port 5000, puis (macOS/Windows) :

```bash
docker run --rm -v "$(pwd):/zap/wrk" -t ghcr.io/zaproxy/zaproxy:stable \
  zap-baseline.py -t http://host.docker.internal:5000 -r zap-report.html
```

**En CI** : `.github/workflows/zap.yml` démarre l'application puis lance le scan baseline à chaque push sur `main` ou à la demande (*Actions → OWASP ZAP → Run workflow*). Le rapport (HTML, JSON, MD) est téléchargeable dans les artefacts du run, nommé `zap-report`.

Pour un scan plus agressif (actif) : remplacez `zap-baseline.py` par `zap-full-scan.py`.
Sous Linux, ajoutez `--add-host=host.docker.internal:host-gateway`.
Vous pouvez aussi utiliser l'interface graphique de ZAP (*Automated Scan* sur `http://localhost:5000`).

Ce que ZAP devrait remonter : en-têtes de sécurité manquants (CSP, X-Frame-Options, X-Content-Type-Options), cookies sans `HttpOnly`/`Secure`/`SameSite`, XSS, injection SQL, injection de commande, path traversal, redirection ouverte, fuite d'informations (stack trace).

## Guide formateur : cartographie des failles

| Route | Faille | OWASP Top 10 | Outil |
|---|---|---|---|
| `/hello?name=` | XSS réfléchi | A03 Injection | Sonar + ZAP |
| `/guestbook` | XSS stocké, pas de CSRF | A03 / A01 | Sonar + ZAP |
| `/search?q=` · `/login` | Injection SQL (`' OR '1'='1`) | A03 | Sonar + ZAP |
| `/ping?host=` | Injection de commande (`;id`) | A03 | Sonar + ZAP |
| `/download?file=` | Path traversal (`/etc/passwd`) | A01 | Sonar + ZAP |
| `/fetch?url=` | SSRF, TLS non vérifié | A10 | Sonar |
| `/calc?expr=` | `eval` → exécution de code | A03 | Sonar |
| `/load` | Désérialisation pickle / yaml | A08 | Sonar |
| `/redirect?url=` | Redirection ouverte | A01 | Sonar + ZAP |
| `/upload` | Upload sans contrôle | A04 | Sonar |
| `/reset-token` | PRNG non cryptographique | A02 | Sonar |
| `/admin/users` | Aucun contrôle d'accès | A01 | ZAP / revue manuelle |
| `/login` | MD5, énumération d'utilisateurs, pas de rate limit | A07 / A02 | Sonar |
| toute erreur | Stack trace + secret dans la réponse | A05 | ZAP |
| `app/main.py` | Secrets en dur, `debug=True`, `0.0.0.0` | A05 / A02 | Sonar |
| `requirements.txt` | Dépendances anciennes | A06 | Dependabot / `pip-audit` |
| `app/helpers.py` | Complexité, duplication, code mort, ReDoS | Qualité | Sonar |

### Suite pédagogique suggérée

1. Lancer les deux analyses, lire les rapports ensemble.
2. Comparer ce que voit le SAST (code) et le DAST (app en fonctionnement).
3. Faire corriger une faille (ex. requête paramétrée pour `/search`), relancer, constater la disparition dans Sonar.
4. Montrer la Quality Gate et la notion de « nouveau code » via une Pull Request.
# trash-code-sonar
