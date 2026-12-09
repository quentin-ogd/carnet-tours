# Guide d'installation sur téléphone (zéro ligne de code à taper)

## 1. Qui contacter ?
Personne ! Tout est gratuit et autonome :
- **GitHub (gratuit)** : héberge l'appli web sur une URL privée/publique (`GitHub Pages`) et exécute le robot de mise à jour (`GitHub Actions`) chaque lundi matin tout seul.
- **Google AI Studio (optionnel, gratuit)** : si tu veux activer l'IA générative directement dans l'appli, tu récupères une clé gratuite sur `aistudio.google.com` et tu la colles dans l'onglet **Assistant** de l'appli sur ton téléphone. Sinon, l'appli fonctionne déjà toute seule avec son moteur intégré + bouton de copie de prompt.

## 2. Mise en ligne en 5 minutes (depuis un ordinateur ou téléphone)
1. Décompresse ce fichier ZIP (`carnet_tours_v4.zip`).
2. Crée un compte gratuit sur **github.com** (si tu n'en as pas).
3. Clique sur **New repository** (le `+` en haut à droite) -> nomme-le `carnet-tours` -> laisse en **Public** (obligatoire pour GitHub Pages gratuit) -> clique sur **Create repository**.
4. Clique sur **uploading an existing file** et glisse-dépose **tout le contenu** du dossier décompressé (`index.html`, `manifest.json`, `lieux.json`, et les dossiers `scripts` et `.github`). Clique sur **Commit changes**.
5. Va dans l'onglet **Settings** du dépôt -> menu **Pages** (à gauche) -> sous *Branch*, choisis `main` puis clique sur **Save**.
6. Attends 1 minute : ton lien s'affiche en haut (ex: `https://tonpseudo.github.io/carnet-tours/`).

## 3. L'installer comme une vraie appli sur ton téléphone (iPhone / Android)
- **Sur iPhone (Safari)** : ouvre ton lien `github.io` -> appuie sur l'icône **Partager** (carré avec flèche vers le haut) -> **Sur l'écran d'accueil** -> **Ajouter**.
- **Sur Android (Chrome)** : ouvre ton lien -> menu **⋮** -> **Ajouter à l'écran d'accueil** / **Installer l'application**.

## 4. Vérifier que la mise à jour automatique tourne toute seule
- Dans ton dépôt GitHub, va dans l'onglet **Actions** -> clique sur **Mise a jour hebdo Chateaux & Tours** -> clique sur **Run workflow** pour lancer une première synchronisation immédiate des événements OpenAgenda et des cafés/restos OpenStreetMap de Tours. Ensuite, il tournera tout seul chaque lundi matin.
