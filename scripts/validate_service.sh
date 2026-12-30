#!/usr/bin/env bash
# ValidateService: fail the deployment if the site does not answer.
set -euo pipefail

curl --fail --silent --show-error --retry 5 --retry-delay 2 --retry-connrefused \
    --output /dev/null "${SITE_URL:-http://localhost/}"
