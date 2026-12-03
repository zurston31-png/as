#!/usr/bin/env bash
# Verify one acceptance-rules revision against its own archived files, with its own verifier.
# The revision's commit is checked out in a separate scratch checkout; the current files are
# never used. Stored data (gitignored) is linked by path; the verifiers open the databases
# read-only, and regenerating the test set rewrites the 100 sample bars with identical bytes.
#
#   research/results/phase1m/scripts/verify_archived.sh REVISION COMMIT VERIFIER OUT
#   e.g. ... 4.1 c8a1b9d research/results/phase1m/scripts/verify_package_v2.py OUT.txt
set -euo pipefail
rev=$1 commit=$2 verifier=$3 out=$4
here=$(cd "$(dirname "$0")/../../../.." && pwd) # the signaliq folder
repo=$(git -C "$here" rev-parse --show-toplevel)
sub=${here#"$repo"/}
full=$(git -C "$repo" rev-parse "$commit^{commit}")
work=$(mktemp -d "${TMPDIR:-/tmp}/verify_${rev}_XXXX")
git -C "$repo" worktree add --detach -q "$work/wt" "$full"
trap 'git -C "$repo" worktree remove --force "$work/wt"; rm -rf "$work"' EXIT
rm -r "$work/wt/$sub/data" # the checkout holds only the tracked data/.gitkeep
ln -s "$here/data" "$work/wt/$sub/data"
set +e
result=$(cd "$work/wt/$sub" && "$here/.venv/bin/python" "$verifier" "$work/scratch" 2>&1)
code=$?
set -e
{
    echo "revision: $rev"
    echo "commit: $full"
    echo "verifier: $verifier (sha256 $(sha256sum "$work/wt/$sub/$verifier" | cut -d' ' -f1), as archived at that commit)"
    echo "run: $(date -u +%Y-%m-%dT%H:%M:%SZ) in a separate checkout of that commit"
    echo "exit code: $code"
    echo
    echo "$result"
} >"$out"
tail -1 "$out"
exit "$code"
