#!/usr/bin/env bash
set -euo pipefail

format=$1
site=$(cd "$2" && pwd)
release=$3
sdk=${OPENWRT_SDK_DIR:-/builder}
host_bin="$sdk/staging_dir/host/bin"
script_dir=$(cd "$(dirname "$0")" && pwd)

keys=$(mktemp -d)
trap 'rm -rf "$keys"' EXIT
umask 077

case "$format" in
    apk)
        if [[ ${PUBLISH_FEED:-false} == true ]]; then
            printf '%s\n' "${FEED_SIGNING_KEY:?Set the APK signing key}" > "$keys/private.pem"
        else
            openssl ecparam -name prime256v1 -genkey -noout -out "$keys/private.pem"
        fi
        openssl pkey -in "$keys/private.pem" -pubout -out "$keys/splify2-feed.pem"
        public_key=splify2-feed.pem
        ;;
    ipk)
        if [[ ${PUBLISH_FEED:-false} == true ]]; then
            printf '%s\n' "${FEED_SIGNING_KEY:?Set the usign signing key}" > "$keys/private.sec"
            printf '%s\n' "${FEED_PUBLIC_KEY:?Set the usign public key}" > "$keys/splify2-feed.pub"
        else
            "$host_bin/usign" -G -s "$keys/private.sec" -p "$keys/splify2-feed.pub" -c splify2-feed
        fi
        public_key=splify2-feed.pub
        ;;
    *) exit 2 ;;
esac
umask 022

for feed in "$site/$release/"*/; do
    arch=$(basename "$feed")
    echo "Indexing $release/$arch"
    (
        cd "$feed"
        if [[ "$format" == apk ]]; then
            apk="$host_bin/apk"
            "$apk" mkndx --allow-untrusted --output packages.adb ./*.apk
            "$apk" adbdump --format json packages.adb | \
                "$sdk/scripts/make-index-json.py" -f apk -a "$arch" - > index.json
            python3 "$script_dir/name-apks.py" "$arch"
            "$apk" mkndx --allow-untrusted --sign "$keys/private.pem" --output packages.adb ./*.apk
            "$apk" verify --keys-dir "$keys" packages.adb
        else
            MKHASH="$host_bin/mkhash" "$sdk/scripts/ipkg-make-index.sh" . > Packages
            grep -q '^Package: splify2$' Packages
            grep -q '^Package: steer-core$' Packages
            grep -q "^Architecture: $arch$" Packages
            gzip -9nc Packages > Packages.gz
            "$host_bin/usign" -S -m Packages -s "$keys/private.sec"
            "$host_bin/usign" -V -m Packages -p "$keys/$public_key" -x Packages.sig
        fi
    )
done

install -Dm644 "$keys/$public_key" "$site/keys/$public_key"
