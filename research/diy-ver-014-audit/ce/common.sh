# Shared setup. Usage: source common.sh REPO WORK
# REPO: clean clone with fb8910a checked out and diy-d1-002 / diy-s1-002 fetched. Never modified.
set -u
REPO=$(cd "$1" && pwd); WORK=$(mkdir -p "$2" && cd "$2" && pwd)
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
IMPL=fb8910a334b1d4ef7da0202683def9a5f93e8ad3; TREE=29d6a6cd1dffd23ba92b1258924b7a1a92c2a261
[ "$(git -C "$REPO" rev-parse HEAD)" = "$IMPL" ] && [ "$(git -C "$REPO" rev-parse HEAD^{tree})" = "$TREE" ] || { echo "REPO not at frozen commit/tree"; exit 64; }
copy() { rm -rf "$WORK/$1"; cp -a "$REPO" "$WORK/$1"; echo "$WORK/$1"; }
verdict() { if [ "$1" = yes ]; then echo "$2: REPRODUCED"; else echo "$2: NOT REPRODUCED"; exit 1; fi; }
