#!/bin/zsh
set -eu
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
exec python3 "${0:A:h:h}/profiles.py" "$@"
