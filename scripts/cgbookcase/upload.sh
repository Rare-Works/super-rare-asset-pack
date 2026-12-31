#!/bin/bash
# Puts the zips of clean.py on the two releases, slowly, and goes on where it stopped. Run: scripts/cgbookcase/upload.sh <out> 2k|1k
repo=Rare-Works/super-rare-asset-pack; tag=cgbookcase-$2; cd "$1/$2" || exit 1
for round in 1 2 3; do
  gh api --paginate "repos/$repo/releases/$(gh api repos/$repo/releases/tags/$tag --jq .id)/assets?per_page=100" --jq '.[]|select(.state=="uploaded")|"\(.name) \(.digest)"' | sort > ../there-$2.txt
  left=0
  while read -r sum name; do
    name=${name#\*}; grep -qxF "$name sha256:$sum" ../there-$2.txt && continue
    left=$((left + 1)); gh release upload "$tag" "$name" --repo $repo --clobber >/dev/null 2>../upload-error-$2.txt || { echo "$name: $(head -c 300 ../upload-error-$2.txt)"; sleep 90; }
    sleep 4
  done < <(sha256sum -- *.zip)
  echo "round $round: $left sent"; [ $left = 0 ] && exit 0
done
exit 1
