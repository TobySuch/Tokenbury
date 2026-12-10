#!/bin/bash
set -e
export DJANGO_SETTINGS_MODULE=config.settings.production
# This process is long-lived, so without this the commands' output sits in a buffer.
export PYTHONUNBUFFERED=1

if [ "${TOWN_TICKER_ENABLED,,}" != "true" ] && [ "${WEREWOLF_TICKER_ENABLED,,}" != "true" ]; then
  echo "Ticker: both modes are off (TOWN_TICKER_ENABLED, WEREWOLF_TICKER_ENABLED). Idling."
  # Idle without loading Django, and still stop promptly when asked.
  trap 'exit 0' TERM INT
  sleep infinity &
  wait
fi

uv run python manage.py migrate --noinput
exec uv run python manage.py run_scheduler
