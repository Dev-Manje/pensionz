#!/usr/bin/env bash
# Run during UAT sessions (e.g. as a Claude Code Monitor): prints API errors and tracebacks, 4xx worth a look,
# outages of web/API/Mailpit (checked every 30 s) and emails that failed to send. Logs come from uat-local.ps1.
# Streams UAT problems: API errors/tracebacks, 4xx/5xx worth a look, worker failures, outages, failed emails.
L="$(cygpath -u "$TEMP")/pensionz-uat"

tail -n0 -F "$L/api.log" "$L/api.err.log" "$L/worker.err.log" "$L/web.err.log" 2>/dev/null \
  | grep -E --line-buffered '" (5[0-9][0-9]|422|409|403|404) |Traceback|Error|Exception|ERROR|CRITICAL|failed|Killed' \
  | grep -vE --line-buffered '/api/v1/health|tail: ' &

down=""
lastfail=0
while true; do
  for u in "web http://localhost:5278/" "api http://localhost:8002/docs" "mailpit http://localhost:8026/"; do
    set -- $u
    code=$(curl -s -o /dev/null -m 10 -w "%{http_code}" "$2" || true)
    if [ "$code" != "200" ]; then
      case " $down " in *" $1 "*) ;; *) echo "DOWN: $1 ($2) returned $code"; down="$down $1";; esac
    else
      case " $down " in *" $1 "*) echo "UP again: $1"; down="${down/ $1/}";; esac
    fi
  done
  f=$(docker exec pensionz-db-1 psql -U pensionz -d pensionz_uat -tAc "select count(*) from notification_outbox where status not in ('sent','pending')" 2>/dev/null || echo "$lastfail")
  if [ -n "$f" ] && [ "$f" -gt "$lastfail" ] 2>/dev/null; then
    echo "OUTBOX: $f message(s) not sent:"
    docker exec pensionz-db-1 psql -U pensionz -d pensionz_uat -tAc "select status, event, channel, attempts, coalesce(left(last_error,150),'') from notification_outbox where status not in ('sent','pending') order by id desc limit $((f-lastfail))" 2>/dev/null
    lastfail=$f
  fi
  sleep 30
done
