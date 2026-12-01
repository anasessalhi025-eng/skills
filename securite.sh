#!/usr/bin/env bash
# Contrôle de sécurité du dépôt public. Bloque (exit 1) au moindre doute.
#
# Il contrôle ce que git enregistre vraiment, pas seulement le disque :
#   bash securite.sh               tout : disque, index, historique et messages (à lancer à la main)
#   bash securite.sh --index       avant chaque commit (hook pre-commit) : la version indexée
#   bash securite.sh --message F   message de commit (hook commit-msg)
#   bash securite.sh --historique  avant chaque push (hook pre-push) : tous les commits et messages
#
# Vérifie : identité git, noms de fichiers, types et tailles, binaires, mots interdits
# (liste privée mots-interdits.txt, jamais publiée), clés et jetons, emails, chemins du PC, IP.
cd "$(dirname "$0")" || exit 2
MODE="${1:-tout}"
ROUGE=0
bloque(){ echo "BLOQUÉ : $1"; [ -n "$2" ] && printf '%s\n' "$2" | head -20; ROUGE=1; }

LISTE=mots-interdits.txt
[ -f "$LISTE" ] || { echo "BLOQUÉ : $LISTE introuvable, contrôle impossible."; exit 1; }
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
MOTS="$TMP/mots"; grep -v '^[[:space:]]*$' "$LISTE" | tr -d '\r' > "$MOTS"
GIT=0; git rev-parse --git-dir >/dev/null 2>&1 && GIT=1

# Fichiers d'outillage : ils contiennent les motifs eux-mêmes, on n'y cherche que les mots interdits
OUTILS='^(securite\.sh|binaires-verifies\.txt|\.githooks/[^/]+)$'
# Binaires vérifiés à la main (image, police) : « empreinte-sha256  chemin », une ligne par fichier.
# Un binaire n'est accepté que si son empreinte ET son chemin y figurent : le moindre changement le rebloque.
VERIFIES="$PWD/binaires-verifies.txt"

# Motifs
NOMS_INTERDITS='(^|/)(regles\.md|voix-expediteurs\.md|bareme\.json|signaux\.json|regles-apprises\.md|registre-erreurs\.md|cas-de-test\.md|prospection-regles\.md|mots-interdits\.txt|\.env(\..*)?|id_rsa.*|credentials.*|secrets?\..*|.*\.(key|pem|p12|pfx|sqlite|db|csv|xlsx|log))$|(^|/)voix-[^/]*/voix\.md$'
TYPES_OK='\.(md|txt|py|js|sh|json|html|css|svg)$|(^|/)(LICENSE|\.gitignore|\.gitkeep|\.gitattributes)$|^\.githooks/(pre-commit|pre-push|commit-msg)$'
SECRETS='(^|[^A-Za-z0-9])sk-[A-Za-z0-9_-]{20,}|sk_(live|test)_|rk_live_|AIza[0-9A-Za-z_-]{30,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_|xox[abprs]-|eyJ[A-Za-z0-9_-]{20,}\.|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY|pat-(eu|na)[0-9]-|bearer[[:space:]]+[A-Za-z0-9._~+/-]{16,}|(^|[^A-Za-z0-9])[a-f0-9]{32,}([^A-Za-z0-9]|$)|(api[_-]?key|secret|token|password|passwd|pwd|mot[_ -]de[_ -]passe)[a-z_]*[[:space:]]*[=:][[:space:]]*["'"'"']?[^"'"'"'[:space:]<>]{8,}'
EMAILS='[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}'
TRACES='(^|[^A-Za-z0-9])[A-Za-z]:[\\/][A-Za-z]|/Users/[A-Za-z]|/home/[a-z]|~/(Desktop|Documents|Downloads|Bureau)|[\/]AppData[\/]|Mon Drive|My Drive|drive\.google\.com/|docs\.google\.com/|(^|[^0-9.])([0-9]{1,3}\.){3}[0-9]{1,3}([^0-9.]|$)'

# Contrôle d'un arbre de fichiers (copie de ce qui partirait)
controle_arbre(){
  local D="$1" L="$2" FL GROS SCAN R
  FL=$(cd "$D" && find . -type f | sed 's|^\./||' | sort)
  [ -z "$FL" ] && return
  R=$(echo "$FL" | grep -iE "$NOMS_INTERDITS"); [ -n "$R" ] && bloque "[$L] fichier personnel ou sensible" "$R"
  local OKB FLT
  OKB=$(cd "$D" && echo "$FL" | grep -vE "$TYPES_OK" | while IFS= read -r f; do [ -f "$VERIFIES" ] && grep -qxF "$(sha256sum "$f" | cut -d' ' -f1)  $f" <(tr -d '\r' < "$VERIFIES") && echo "$f"; done)
  if [ -n "$OKB" ]; then FLT=$(echo "$FL" | grep -vxF -f <(echo "$OKB")); else FLT="$FL"; fi
  R=$(echo "$FLT" | grep -vE "$TYPES_OK"); [ -n "$R" ] && bloque "[$L] type de fichier non prévu (image, vidéo, binaire : à vérifier à la main, puis à inscrire dans binaires-verifies.txt)" "$R"
  R=$(echo "$FL" | grep -iF -f "$MOTS"); [ -n "$R" ] && bloque "[$L] mot interdit dans un nom de fichier ou de dossier" "$R"
  GROS=$(cd "$D" && echo "$FL" | while IFS= read -r f; do [ "$(wc -c <"$f")" -gt 1048576 ] && echo "$f"; done)
  [ -n "$GROS" ] && bloque "[$L] fichier de plus de 1 Mo" "$GROS"
  # Binaire déguisé : un octet nul, quel que soit le nom
  local BIN EXCL
  BIN=$(cd "$D" && echo "$FLT" | while IFS= read -r f; do [ "$(tr -d '\000' <"$f" | wc -c)" -ne "$(wc -c <"$f")" ] && echo "$f"; done)
  [ -n "$BIN" ] && bloque "[$L] contenu binaire" "$BIN"
  # Contenu (les gros fichiers sont bloqués et ne sont pas lus ; les binaires sont lus quand même, en texte)
  EXCL=$(printf '%s\n' "$GROS" | grep .)
  if [ -n "$EXCL" ]; then SCAN=$(echo "$FL" | grep -vxF -f <(echo "$EXCL")); else SCAN="$FL"; fi
  [ -z "$SCAN" ] && return
  ( cd "$D" && echo "$SCAN" | tr '\n' '\0' | xargs -0 grep -naiF -f "$MOTS" 2>/dev/null ) > "$TMP/r"; [ -s "$TMP/r" ] && bloque "[$L] mot interdit" "$(cat "$TMP/r")"
  SCAN=$(echo "$SCAN" | grep -vE "$OUTILS")
  [ -z "$SCAN" ] && return
  ( cd "$D" && echo "$SCAN" | tr '\n' '\0' | xargs -0 grep -naiE "$SECRETS" 2>/dev/null ) > "$TMP/r"; [ -s "$TMP/r" ] && bloque "[$L] possible clé, jeton ou mot de passe" "$(cat "$TMP/r")"
  ( cd "$D" && echo "$SCAN" | tr '\n' '\0' | xargs -0 grep -naoE "$EMAILS" 2>/dev/null | grep -viE '@users\.noreply\.github\.com$' ) > "$TMP/r"; [ -s "$TMP/r" ] && bloque "[$L] adresse email" "$(cat "$TMP/r")"
  ( cd "$D" && echo "$SCAN" | tr '\n' '\0' | xargs -0 grep -naiE "$TRACES" 2>/dev/null ) > "$TMP/r"; [ -s "$TMP/r" ] && bloque "[$L] trace d'un chemin du PC, d'un lien privé ou d'une adresse IP" "$(cat "$TMP/r")"
}

# Contrôle d'un texte (message de commit, auteurs)
controle_texte(){
  local F="$1" L="$2" R
  R=$(grep -naiF -f "$MOTS" "$F"); [ -n "$R" ] && bloque "[$L] mot interdit" "$R"
  R=$(grep -naiE "$SECRETS" "$F"); [ -n "$R" ] && bloque "[$L] possible clé ou jeton" "$R"
  R=$(grep -naoE "$EMAILS" "$F" | grep -viE '@users\.noreply\.github\.com$'); [ -n "$R" ] && bloque "[$L] adresse email" "$R"
}

identite(){
  local EMAIL NOM AUTRES
  EMAIL=$(git config --local user.email); NOM=$(git config --local user.name)
  case "$EMAIL" in *@users.noreply.github.com) ;; *) bloque "identité git locale absente ou pas en @users.noreply.github.com (actuelle : '${EMAIL:-aucune}')";; esac
  [ -z "$NOM" ] && bloque "nom git local absent"
  printf '%s\n' "$NOM" > "$TMP/nom"; controle_texte "$TMP/nom" "nom git"
}

historique(){
  git rev-parse --verify -q HEAD >/dev/null || return
  local c N=0
  for c in $(git rev-list --all); do
    mkdir -p "$TMP/h/$c"; git archive "$c" | tar -x -C "$TMP/h/$c"
    controle_arbre "$TMP/h/$c" "commit ${c:0:7}"; N=$((N+1))
  done
  git log --all --format='%an%n%cn%n%ae%n%ce%n%B' > "$TMP/journal"
  controle_texte "$TMP/journal" "auteurs et messages de commit"
  echo "  historique : $N commit(s) contrôlé(s)"
}

index(){
  mkdir -p "$TMP/index"; git checkout-index -a --prefix="$TMP/index/"
  controle_arbre "$TMP/index" "index"
}

disque(){
  mkdir -p "$TMP/disque"
  if [ "$GIT" = 1 ]; then
    git ls-files --cached --others --exclude-standard | while IFS= read -r f; do
      [ -f "$f" ] && mkdir -p "$TMP/disque/$(dirname "$f")" && cp "$f" "$TMP/disque/$f"; done
  else
    ( find . -type f -not -path './.git/*' -not -path './linkedin/*' | sed 's|^\./||' | grep -viE "$NOMS_INTERDITS" ) | while IFS= read -r f; do
      mkdir -p "$TMP/disque/$(dirname "$f")" && cp "$f" "$TMP/disque/$f"; done
  fi
  controle_arbre "$TMP/disque" "disque"
}

case "$MODE" in
  --index)
    [ "$GIT" = 1 ] || { echo "Pas de dépôt git."; exit 2; }
    identite
    git diff --quiet || bloque "des fichiers suivis ont des modifications non indexées : la version indexée, pas celle du disque, partirait. Fais git add -A (ou annule ces modifications) puis relance." "$(git diff --name-only)"
    index ;;
  --message)
    [ -f "$2" ] || { echo "Message introuvable."; exit 2; }
    controle_texte "$2" "message de commit" ;;
  --historique)
    [ "$GIT" = 1 ] || { echo "Pas de dépôt git."; exit 2; }
    identite; historique ;;
  tout)
    if [ "$GIT" = 1 ]; then identite; disque; index; historique; else disque; fi ;;
  *) echo "Option inconnue : $MODE"; exit 2 ;;
esac

if [ "$ROUGE" = 1 ]; then echo; echo "Rien n'est parti. Corrige puis relance."; exit 1; fi
echo "OK : contrôle « ${MODE#--} » sans aucune fuite trouvée."
