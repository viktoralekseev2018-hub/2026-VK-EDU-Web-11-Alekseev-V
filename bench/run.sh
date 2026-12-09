#!/bin/sh
set -eu
cd "$(dirname "$0")"
export LC_ALL=C
nginx=${NGINX_URL:-http://127.0.0.1}
gunicorn=${GUNICORN_URL:-http://127.0.0.1:8080}
mkdir -p results
tmp=$(mktemp -d)
trap 'rm -f "$tmp/ref" "$tmp/body" "$tmp/headers"; rmdir "$tmp"' EXIT
curl -fsS "$nginx/sample.html" -o "$tmp/ref"
run() {
    curl -fsS "$2" -o "$tmp/body"
    cmp "$tmp/ref" "$tmp/body"
    ab -q -n 1000 -c 10 "$2" > "results/$1.txt"
    grep -E "Failed requests: +0$" "results/$1.txt"
    if grep -q "Non-2xx" "results/$1.txt"; then exit 1; fi
    grep "Requests per second" "results/$1.txt"
}
run 1-nginx-static "$nginx/sample.html"
run 2-gunicorn-static "$gunicorn/sample.html"
run 3-gunicorn-dynamic "$gunicorn/bench/"
run 4-proxy "$nginx/bench/"
url="$nginx/bench/cached/?run=$(date +%s)"
curl -fsS -D "$tmp/headers" "$url" -o /dev/null
curl -fsS -D - "$url" -o /dev/null >> "$tmp/headers"
grep -i "X-Cache: HIT" "$tmp/headers"
grep -i "X-Cache:" "$tmp/headers" > results/cache.txt
run 5-cache "$url"
