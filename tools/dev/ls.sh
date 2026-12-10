#!/bin/sh
# Elenca il contenuto di una cartella/plugin di Kodi via JSON-RPC.
# Uso: tools/dev/ls.sh "<plugin://...>" [timeout_secondi]
S=$(dirname "$0")
python3 "$S/rpc.py" Files.GetDirectory "{\"directory\":\"$1\",\"media\":\"files\",\"properties\":[\"title\",\"year\",\"season\",\"episode\",\"thumbnail\"]}" "${2:-90}"
