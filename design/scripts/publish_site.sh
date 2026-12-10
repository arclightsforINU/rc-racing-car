#!/bin/sh
# Publishes the built page (design/index.html and design/photos) to the gh-pages branch, which GitHub Pages
# serves at https://arclightsforinu.github.io/rc-racing-car/. Run after build.sh and after the page's changes
# are committed on main. The page cannot be built on GitHub (build.sh reads inputs that are not in this
# repository), so the branch holds only the built files.
set -e
R=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
mkdir "$T/site"
cp "$R/design/index.html" "$T/site/"
cp -R "$R/design/photos" "$T/site/"
find "$T/site" -name .DS_Store -delete
touch "$T/site/.nojekyll"
# A separate index file, so main's index and working tree are not touched.
export GIT_INDEX_FILE="$T/index"
(cd "$T/site" && git --git-dir="$R/.git" --work-tree=. add -A .)
tree=$(git --git-dir="$R/.git" write-tree)
unset GIT_INDEX_FILE
parent=$(git -C "$R" rev-parse -q --verify refs/remotes/origin/gh-pages || true)
if [ -n "$parent" ] && [ "$(git -C "$R" rev-parse "$parent^{tree}")" = "$tree" ]; then
  echo "gh-pages already has this page"
  exit 0
fi
commit=$(git -C "$R" commit-tree "$tree" ${parent:+-p "$parent"} -m "Publish the design site from main $(git -C "$R" rev-parse --short HEAD)")
git -C "$R" push origin "$commit:refs/heads/gh-pages"
