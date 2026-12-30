#!/usr/bin/env bash
# ApplicationStop: must succeed even if Apache is stopped or was never installed.
set -euo pipefail

if systemctl is-active --quiet httpd; then
    systemctl stop httpd
fi
