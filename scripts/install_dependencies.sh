#!/usr/bin/env bash
# BeforeInstall: Amazon Linux 2023 ships dnf, Amazon Linux 2 has yum.
set -euo pipefail

if command -v dnf >/dev/null 2>&1; then
    dnf install -y httpd
else
    yum install -y httpd
fi
