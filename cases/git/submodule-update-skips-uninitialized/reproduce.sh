#!/bin/sh
# Usage: reproduce.sh failure|control
# POSIX sh on purpose: the pinned image (alpine/git) has no bash.
set -u
mode=${1:?usage: reproduce.sh failure|control}
work=$(mktemp -d)
cd "$work" || exit 1
trap 'cd /; rm -rf "$work"' EXIT
# Keep git away from the caller's configuration.
export HOME="$work" GIT_CONFIG_NOSYSTEM=1 LC_ALL=C
git config --global user.name silentfails
git config --global user.email silentfails@example.invalid
git config --global init.defaultBranch main
# Local paths stand in for remote URLs; git >= 2.38.1 refuses them for submodules by default.
git config --global protocol.file.allow always

# A library repository and an application that vendors it as a submodule.
git init -q lib && echo 'int lib_version = 3;' > lib/lib.c &&
  git -C lib add lib.c && git -C lib commit -qm lib || exit 1
git init -q app && git -C app submodule add -q ../lib vendor/lib &&
  git -C app commit -qm 'vendor lib' || exit 1

# A fresh clone, as in CI. Its .git/config has no submodule entries yet.
git clone -q app build || exit 1
cd build || exit 1
case $mode in
  failure) ;;
  # A working copy where someone ran "git submodule init" (or "update --init") before.
  control) git submodule init -q || exit 1 ;;
  *) echo "unknown mode: $mode"; exit 1 ;;
esac

script='git submodule update; echo "submodules ready"'
echo "\$ sh -eu -c '$script'"
sh -eu -c "$script" 2>&1
echo "[silentfails] exit=$?"
operation=ok
[ -f vendor/lib/lib.c ] || operation=failed
echo "[silentfails] operation=$operation"
echo "[silentfails] version=$(git --version | cut -d' ' -f3)"
