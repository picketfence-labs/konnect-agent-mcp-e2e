#!/bin/zsh
export PATH="$PATH:/opt/homebrew/bin:/usr/local/bin"
cd -- "${0:A:h}/.." || exit 1
exec python3 -B scripts/presentation.py restore
