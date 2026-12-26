"""Build the integration in a disposable checkout, then publish in a separate job."""

import json
from pathlib import Path
import re
import subprocess
import sys

FEATURE = "feat/assist-area-timers"
OUTPUT = "combined"
MANIFEST = "custom_components/voice_incubator/manifest.json"
LOCK = ".channel-lock.json"
TITLE = "Voice Incubator integration "


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def remote(branch):
    ref = "refs/remotes/origin/" + branch
    return git("for-each-ref", "--format=%(objectname)", ref)


def load_state(commit):
    state = json.loads(git("show", commit + ":" + LOCK))
    version = state["version"]
    require(re.fullmatch(r"[0-9]+(?:\.[0-9]+){3}", version), "Unexpected channel version")
    require(git("show", "-s", "--format=%s", commit) == TITLE + version, "Review edits to combined")
    manifest = json.loads(git("show", commit + ":" + MANIFEST))
    require(manifest["version"] == version and manifest["domain"] == "voice_incubator", "Unexpected manifest")
    return state


def next_version(upstream, previous):
    require(re.fullmatch(r"[0-9]+(?:\.[0-9]+){2}", upstream), "Review upstream version scheme")
    prefix, _, serial = previous.rpartition(".")
    new = upstream + "." + str(int(serial) + 1 if prefix == upstream else 1)
    require(tuple(map(int, new.split("."))) > tuple(map(int, previous.split("."))), "Refusing downgrade")
    return new


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    upstream = git("rev-parse", "refs/remotes/vendor/main")
    original, previous = remote(FEATURE), remote(OUTPUT)
    require(original, "Missing feature branch")
    state = load_state(previous) if previous else {}
    if previous:
        git("merge-base", "--is-ancestor", state["upstream"], upstream)
    tooling = git("rev-parse", "HEAD:.channel/publish.py")
    inputs = dict(upstream=upstream, feature=original, tooling=tooling)
    if all(state.get(key) == value for key, value in inputs.items()):
        print("Already current, checking release only")
        return

    git("switch", "--quiet", "--detach", original)
    git("rebase", upstream)
    feature = git("rev-parse", "HEAD")
    require(feature != upstream, "Feature already upstream. Review retiring the fork.")
    manifest = json.loads(Path(MANIFEST).read_text())
    require(manifest["domain"] == "voice_incubator", "Unexpected integration domain")
    version = next_version(manifest["version"], state.get("version", "0.0.0.0"))
    manifest["version"] = version
    Path(MANIFEST).write_text(json.dumps(manifest, indent=2) + "\n")
    inputs.update(feature=feature, version=version)
    Path(LOCK).write_text(json.dumps(inputs, indent=2) + "\n")
    git("add", LOCK, MANIFEST)
    git("commit", "-m", TITLE + version)
    combined = git("rev-parse", "HEAD")
    require(load_state(combined) == inputs, "Channel metadata mismatch")
    plan = {OUTPUT: [previous, combined], FEATURE: [original, feature]}
    refs = []
    for name, (_, tip) in plan.items():
        ref = "refs/heads/candidate/" + name
        git("update-ref", ref, tip)
        refs.append(ref)
    git("bundle", "create", str(out / "candidate.bundle"), *refs)
    (out / "plan.json").write_text(json.dumps(plan))
    print("Test candidate", version, combined)


def publish(out):
    plan = json.loads((out / "plan.json").read_text())
    require(set(plan) == {OUTPUT, FEATURE}, "Unexpected branch plan")
    git("fetch", "--no-tags", str(out / "candidate.bundle"),
        "refs/heads/candidate/*:refs/candidates/*")
    leases, refs = [], []
    for name, (before, tip) in plan.items():
        require(re.fullmatch("[0-9a-f]{40}", tip) and
                (not before or re.fullmatch("[0-9a-f]{40}", before)), "Unexpected SHA")
        require(tip == git("rev-parse", "refs/candidates/" + name), "Bundle differs from plan")
        require(before == remote(name), "Branch changed during build. Run again.")
        ref = "refs/heads/" + name
        leases.append(f"--force-with-lease={ref}:{before}")
        refs.append(tip + ":" + ref)
    combined = plan[OUTPUT][1]
    require(load_state(combined)["feature"] == plan[FEATURE][1] == git("rev-parse", combined + "^"),
            "Combined branch does not match the feature")
    git("push", "--atomic", *leases, "origin", *refs)


if __name__ == "__main__":
    {"build": build, "publish": publish}[sys.argv[1]](Path(sys.argv[2]).resolve())
