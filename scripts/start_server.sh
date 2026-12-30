#!/usr/bin/env bash
# ApplicationStart: start Apache now and after every reboot.
set -euo pipefail

systemctl enable --now httpd
