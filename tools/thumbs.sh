#!/bin/sh
# 公開用の原図と記事写真はそのまま保持し、一覧表示だけ軽い WebP を使う。
# 実行例　sh tools/thumbs.sh static/img/article-*.jpg static/img/article-*.png
set -eu
mkdir -p static/thumbs
for source in "$@"; do
  [ -f "$source" ] || continue
  hash=$(shasum -a 256 "$source" | cut -c 1-12)
  name=$(basename "$source")
  dest="static/thumbs/${name%.*}-$hash.webp"
  [ -s "$dest" ] && continue
  case "$source" in
    *.png) quality=90 ;;
    *.jpg|*.jpeg) quality=76 ;;
    *) continue ;;
  esac
  cwebp -quiet -q "$quality" -m 6 -sharp_yuv -resize 640 0 "$source" -o "$dest.tmp"
  if [ "$(wc -c < "$dest.tmp")" -lt "$(wc -c < "$source")" ]; then
    mv "$dest.tmp" "$dest"
  else
    rm "$dest.tmp"
  fi
done
