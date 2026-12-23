#!/bin/bash
set -eu
here=$(cd "$(dirname "$0")" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
for board in fm1 smk37; do
    flags=(-DGROOVE_HOST=1)
    src=tests/ui_test.c
    if [ "$board" = smk37 ]; then flags=(-DBOARD_SMK37=1); src=tests/smk_ui_test.c; fi
    sed 's/^int main(void)/int upstream_main(void)/' "$src" > "$tmp/host.inc"
    "${CC:-cc}" -std=gnu11 -w -g -fsanitize=address,undefined -fno-sanitize-recover=all -DFELUCCA_CDC=0 \
        -I"$tmp" -Itests -Igenerated -Ifirmware/src -Ifirmware/hal "${flags[@]}" "$here/check.c" -lm -o "$tmp/$board"
    "$tmp/$board" "$board" pattern
    "$tmp/$board" "$board" browse
    "$tmp/$board" "$board" stage
    "$tmp/$board" "$board"
done
