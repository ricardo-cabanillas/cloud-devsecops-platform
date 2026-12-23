#!/usr/bin/env bash
set -euo pipefail
umask 077
D=$(mktemp -d)
trap 'rm -rf "$D"' EXIT
mkdir -p evidence
start=$(date +%s%3N)
if [[ -z ${CANDIDATE:-} ]]; then docker build -t local/reader:probe .; fi
id=$(docker inspect -f '{{.Id}}' "${CANDIDATE:-local/reader:probe}")
tag=local/reader:${id#sha256:}
docker tag "$id" "$tag"
docker save "$tag" -o "$D/image.tar"
built=$(date +%s%3N)
trivy image --quiet --scanners vuln --format cyclonedx -o "$D/sbom.json" "$tag"
trivy sbom --quiet --severity CRITICAL --exit-code 1 "$D/sbom.json"
cp "$D/sbom.json" evidence/sbom.json
export COSIGN_PASSWORD=$(openssl rand -hex 24)
cosign generate-key-pair --output-key-prefix "$D/key"
cosign sign-blob --key "$D/key.key" --bundle "$D/proof" --tlog-upload=false --yes "$D/image.tar"
verify(){
  cosign verify-blob --key "$D/key.pub" --bundle "$1" --insecure-ignore-tlog "$D/image.tar"
}
verify "$D/proof"
if verify "$D/missing" 2>/dev/null; then exit 1; fi
echo 'Unsigned archive blocked'
verified=$(date +%s%3N)
kind load image-archive "$D/image.tar" --name rc-sec
printf '%s\n' "$tag" >evidence/image.txt
printf '{"build_export_ms":%d,"scan_sign_verify_ms":%d}\n' "$((built-start))" "$((verified-built))" >evidence/timing.json
