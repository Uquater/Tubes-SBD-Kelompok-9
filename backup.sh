#!/bin/sh
set -eu
umask 077
: "${MYSQL_UNIX_PORT:?Tentukan socket MySQL uji}"
base="${BACKUP_DIR:-$PWD/salinan}"
mkdir -p "$base/utama" "$base/media" "$base/lokasi" "$base/binlog"
file="full_$(date +%Y%m%d_%H%M%S).sql"
mysqldump --no-defaults -S "$MYSQL_UNIX_PORT" -u root --single-transaction \
 --routines --triggers --source-data=2 --set-gtid-purged=OFF \
 --databases db_ecommerce > "$base/utama/$file.tmp"
mv "$base/utama/$file.tmp" "$base/utama/$file"
for dest in media lokasi; do
 cp "$base/utama/$file" "$base/$dest/$file"
 cmp "$base/utama/$file" "$base/$dest/$file"
done
find "$base/utama" "$base/media" "$base/lokasi" -name 'full_*.sql' -type f -mtime +14 -delete
