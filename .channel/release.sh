#!/usr/bin/env bash
set -euo pipefail
git fetch --no-tags origin +refs/heads/combined:refs/remotes/origin/combined
sha=$(git rev-parse refs/remotes/origin/combined)
version=$(git show "$sha:.channel-lock.json" | jq -er '.version | select(test("^[0-9]+([.][0-9]+){3}$"))')
test "$(git show "$sha:custom_components/voice_incubator/manifest.json" | jq -er '.version')" = "$version"
if git show-ref --verify --quiet "refs/tags/$version"; then
    test "$(git rev-parse "refs/tags/$version^{}")" = "$sha"
fi
if gh release view "$version" >/dev/null 2>&1; then
    test "$(git rev-parse "refs/tags/$version^{}")" = "$sha"
    echo "Already released $version"
    exit 0
fi
base=$(git show "$sha:.channel-lock.json" | jq -er '.upstream')
gh release create "$version" --target "$sha" --latest \
    --title "Voice Incubator integration $version" \
    --notes "Voice Incubator with Assist timer tools in single-satellite areas. Upstream OHF-Voice/integration-voice-incubator@$base. Restart Home Assistant Core after installing."
