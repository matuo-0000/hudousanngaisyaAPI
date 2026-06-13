#!/usr/bin/env bash
set -euo pipefail

cat >/etc/cron.d/takken-weekly-update <<'CRON'
SHELL=/bin/bash
PATH=/usr/local/bin:/usr/bin:/bin

0 18 * * 0 webapp cd /var/app/current && source /var/app/venv/*/bin/activate && python manage.py update_takken >> /var/log/takken-weekly-update.log 2>&1
CRON

chmod 0644 /etc/cron.d/takken-weekly-update
