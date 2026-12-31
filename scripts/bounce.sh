#!/bin/sh
set -eu

root=static/bounce
mkdir -p "$root"
work=$(mktemp -d static/.bounce.XXXXXXXX)
trap 'rm -rf "$work"' EXIT

git init -q "$work/source"
git -C "$work/source" fetch -q --depth=1 -- https://github.com/chezbgone/bounce.git "${BOUNCE_REF:-main}"
commit=$(git -C "$work/source" rev-parse FETCH_HEAD)
git -C "$work/source" checkout -q "$commit" -- public
public=$work/source/public
links=$(find "$public" -type l -print -quit)
if [ -n "$links" ]; then
	echo "Refusing to serve symlinks from public/" >&2
	exit 1
fi
for file in index.html bounce.js; do
	if ! test -s "$public/$file"; then
		echo "Missing or empty public/$file at $commit" >&2
		exit 1
	fi
done

# Keep the bind mount stable and atomically change the release Caddy serves.
if [ ! -d "$root/$commit" ]; then
	mv -T "$public" "$root/$commit"
fi
ln -s "$commit" "$work/current"
mv -Tf "$work/current" "$root/current"
echo "Deployed Bounce $commit"
