#!/usr/bin/env bash
set -euo pipefail
trivy image --quiet --scanners vuln --severity HIGH,CRITICAL --exit-code 42 "${1:?local image required}"
