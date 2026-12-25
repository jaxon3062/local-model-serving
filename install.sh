#!/bin/bash
# Install or update everything on this Mac. Safe to run again. README.md lists how to remove it.
set -euo pipefail
cd "$(dirname "$0")"
repo=$PWD
version=286
sha256=e6711fbe1731db39bba6758acbcdf06b67c81b1b1702bc81a73e62f9248063c5
label=local.model-gateway
plist=~/Library/LaunchAgents/$label.plist

uv sync --quiet --locked --project services/asr

if ! ~/.local/bin/llama-swap -version 2>/dev/null | grep -q "v$version "; then
  tmp=$(mktemp -d)
  trap 'rm -rf "$tmp"' EXIT
  curl -fsSL -o "$tmp/llama-swap.tar.gz" \
    "https://github.com/mostlygeek/llama-swap/releases/download/v$version/llama-swap_${version}_darwin_arm64.tar.gz"
  echo "$sha256  $tmp/llama-swap.tar.gz" | shasum -a 256 -c - >/dev/null
  tar xzf "$tmp/llama-swap.tar.gz" -C "$tmp" llama-swap
  install -m 755 "$tmp/llama-swap" ~/.local/bin/llama-swap
fi
~/.local/bin/llama-swap -config models.yaml -validate

ln -sfn "$repo/bin/transcribe" ~/.local/bin/transcribe
ln -sfn "$repo/skills/transcribe" ~/.agents/skills/transcribe      # Codex and omp
ln -sfn ../../.agents/skills/transcribe ~/.claude/skills/transcribe

sed -e "s#@HOME@#$HOME#g" -e "s#@REPO@#$repo#g" launchd/$label.plist >"$plist"
launchctl bootout "gui/$UID/$label" 2>/dev/null && sleep 2
launchctl bootstrap "gui/$UID" "$plist"
curl -fsS --retry 20 --retry-delay 1 --retry-connrefused -o /dev/null http://127.0.0.1:9292/health
echo "The gateway is running: http://127.0.0.1:9292/ui/"
