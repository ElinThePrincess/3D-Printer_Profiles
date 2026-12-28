#!/bin/zsh
set -eu
exec "${0:A:h:h}/Install/macOS/Install.command" --update "$@"
