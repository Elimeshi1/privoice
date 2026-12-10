#!/bin/bash
# Publishes the current app version as a GitHub release with a signed APK.
# Runs automatically from .githooks/pre-push when a push to main carries a version that has no release yet,
# or by hand: tools/release.sh            (the version's commit must already be on GitHub)
# Bump versionCode + versionName in app/build.gradle.kts to publish a new version.
set -euo pipefail
cd "$(dirname "$0")/.."
REPO=Elimeshi1/privoice
name=$(sed -n 's/.*versionName = "\(.*\)".*/\1/p' app/build.gradle.kts)
code=$(sed -n 's/.*versionCode = \([0-9]*\).*/\1/p' app/build.gradle.kts)
tag="v$name"
sha=${1:-$(git rev-parse HEAD)}

if gh release view "$tag" -R $REPO >/dev/null 2>&1; then echo "$tag already released"; exit 0; fi

# Wait until the pushed commit is on GitHub (the hook starts us before the push finishes).
for _ in $(seq 60); do
  gh api "repos/$REPO/commits/$sha" >/dev/null 2>&1 && break; sleep 5
done
gh api "repos/$REPO/commits/$sha" >/dev/null 2>&1 || { echo "commit $sha is not on GitHub"; exit 1; }

# Build from exactly that commit, in a clean worktree, so local uncommitted changes never ship.
# Next to the project, so the build finds ../privoice-signing like the main checkout does.
wt="$(dirname "$PWD")/.privoice-release-$$"; trap 'git worktree remove --force "$wt" >/dev/null 2>&1 || true' EXIT
git worktree add --detach "$wt" "$sha" >/dev/null
export JAVA_HOME=${JAVA_HOME:-$(ls -d ~/.local/jdk/jdk-21*/Contents/Home | head -1)}
export PATH="$JAVA_HOME/bin:$PATH"
cp local.properties "$wt/" 2>/dev/null || true
(cd "$wt" && ./gradlew -q assembleRelease)
apk="$wt/app/build/outputs/apk/release/app-release.apk"

# Refuse to publish a build signed with the debug key (signing key missing).
apksigner=$(ls -d ~/Library/Android/sdk/build-tools/*/apksigner | sort -V | tail -1)
signer=$("$apksigner" verify --print-certs "$apk" | sed -n 's/^.*[Ss]igner.*certificate DN: //p' | head -1)
[[ "$signer" == *"CN=Privoice"* ]] || { echo "APK not signed with the Privoice key ($signer)"; exit 1; }

out=$(mktemp -d)/Privoice-$name.apk; cp "$apk" "$out"
sum=$(shasum -a 256 "$out" | cut -d' ' -f1)
prev=$(git describe --tags --abbrev=0 "$sha^" 2>/dev/null || true)
{
  echo "Privoice $name (build $code)"
  echo
  if [ -n "$prev" ]; then echo "## Changes since $prev"; git log --format='- %s' "$prev..$sha" -- app native; else echo "First public release."; fi
  echo
  echo "## Install"
  echo "Download **Privoice-$name.apk** below and open it on your phone (Android 10 or newer, 64-bit ARM)."
  echo "Builds here are signed with a different key than the Google Play version, so switching between them needs an uninstall first."
  echo
  echo "SHA-256: \`$sum\`"
} > "$out.notes"
gh release create "$tag" "$out" -R $REPO --target "$sha" --title "Privoice $name" --notes-file "$out.notes"
git fetch -q --tags origin
echo "released $tag"
