#!/bin/sh
# Local starter. Existing data and keys are never replaced.
set -eu
cd "$(dirname "$0")"
umask 077
command -v uv >/dev/null || { echo "Asenna uv ennen käynnistystä."; exit 1; }
if [ -n "${SUPPORT_DB:-}${SUPPORT_KEY_FILE:-}${SUPPORT_KMS_ARN:-}${SUPPORT_KMS_BLOB:-}${SUPPORT_ORIGIN:-}${SUPPORT_CONTAINER:-}${SUPPORT_RETENTION_DAYS:-}" ]; then
 echo "Pikakäynnistys on tarkoitettu paikallisille oletuspoluille. Katso palvelinohje."
 exit 1
fi
set -- --extra sharing
if [ "${SUPPORT_STRANDS:-0}" = 1 ]; then
 set -- "$@" --extra strands
 export SUPPORT_KEYWORD_ONLY="${SUPPORT_KEYWORD_ONLY:-0}"
fi
uv sync --locked --python 3.12 --no-build "$@"
if [ ! -e support.db ]; then
 if [ -e .private/database.key ] || [ -d .backups ]; then
  echo "Aiemman asennuksen tietoja löytyi. Tarkista palautus ennen alustusta."
  exit 1
 fi
 echo "Alustetaan paikallinen tietokanta. Valitse ylläpitäjälle oma salasana."
 .venv/bin/python manage.py init
fi
export SUPPORT_KEYWORD_ONLY="${SUPPORT_KEYWORD_ONLY:-1}"
exec .venv/bin/python app.py
