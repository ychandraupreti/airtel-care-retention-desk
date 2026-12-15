"""Part A task 2: offline pagination, retry, deduplication and measurement."""
import json
import os
import time
from pathlib import Path
import requests
from mock_api import MockTicketAPI


def fetch_all(api, per_page=50, sleep=time.sleep):
    headers = {"Authorization": "Bearer " + os.environ.get("CARE_API_TOKEN", "demo-key")}
    raw = []
    stats = dict(api_calls=0, pages_with_data=0, rate_limited_429=0,
                 timeouts=0, simulated_wait_seconds=0)
    page = 1
    while True:
        failures = 0
        while True:
            stats['api_calls'] += 1
            try:
                response = api.get(page=page, per_page=per_page, headers=headers)
            except requests.exceptions.Timeout:
                stats['timeouts'] += 1
                wait = 2 ** failures
            else:
                if response.status_code == 429:
                    stats['rate_limited_429'] += 1
                    retry_after = response.headers.get('Retry-After')
                    wait = float(retry_after) if retry_after is not None else 2 ** failures
                elif not response.ok:
                    raise RuntimeError(f'HTTP {response.status_code}')
                else:
                    break
            failures += 1
            if failures >= 5:
                raise RuntimeError(f'Five consecutive failures on page {page}')
            stats['simulated_wait_seconds'] += wait
            sleep(wait)
        rows = response.json()
        if not rows:
            break
        raw.extend(rows)
        stats['pages_with_data'] += 1
        page += 1
    unique = {}
    for row in raw:
        unique.setdefault(row['ticket_id'], row)
    stats.update(raw_rows_fetched=len(raw), unique_tickets=len(unique),
                 duplicates_removed=len(raw)-len(unique))
    return list(unique.values()), stats


def ingest():
    rows, stats = fetch_all(MockTicketAPI(), sleep=lambda _: None)
    class NoAuthAPI(MockTicketAPI):
        def get(self, page=1, per_page=50, headers=None):
            return super().get(page=page, per_page=per_page, headers=None)
    api = NoAuthAPI()
    try:
        fetch_all(api, sleep=lambda _: None)
    except RuntimeError as exc:
        stats['auth_failure_status'] = int(str(exc).split()[-1])
        stats['auth_failure_retried'] = api.calls > 1
    else:
        raise AssertionError('Unauthenticated call unexpectedly succeeded')
    Path('outputs').mkdir(exist_ok=True)
    Path('outputs/ingest_report.json').write_text(json.dumps(stats, indent=2)+'\n')
    return rows, stats


if __name__ == '__main__':
    _, stats = ingest()
    print(json.dumps(stats, indent=2))
