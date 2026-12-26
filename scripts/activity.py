"""Shared configuration, bounded API retries, and snapshot validation."""
from calendar import month_abbr
import json
import os
import time
from datetime import date, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
COUNTS = ('totalCommitContributions', 'totalPullRequestContributions',
          'totalIssueContributions', 'totalPullRequestReviewContributions')
LEVELS = ('NONE', 'FIRST_QUARTILE', 'SECOND_QUARTILE', 'THIRD_QUARTILE', 'FOURTH_QUARTILE')

# GitHub's default contribution colors in the light and dark themes.
CALENDAR_THEME = """
:root{--surface:#ffffff;--border:#d1d9e0;--text:#1f2328;--muted:#59636e;
--ce:#eff2f5;--c0:#eff2f5;--c1:#aceebb;--c2:#4ac26b;--c3:#2da44e;--c4:#116329;--cs:#08784d}
@media(prefers-color-scheme:dark){:root{--surface:#0d1117;--border:#3d444d;--text:#f0f6fc;--muted:#9198a1;
--ce:#151b23;--c0:#151b23;--c1:#033a16;--c2:#196c2e;--c3:#2ea043;--c4:#56d364;--cs:#40ff9a}}
.s{stroke:var(--surface);stroke-width:2px}
@media(max-width:600px){
  text{font-size:26px}
  .month:nth-of-type(odd){display:none}
}
"""


def month_labels(weeks, columns, right_edge, label_width):
    """Keep the newest month visible and leave space between labels."""
    starts = []
    for index, (week, x) in enumerate(zip(weeks, columns)):
        days = week['contributionDays']
        first = next((day for day in days if day['date'].endswith('-01')), None)
        if first is not None or index == 0:
            month = (first or days[0])['date'][5:7]
            starts.append((x, month_abbr[int(month)]))
    labels = []
    next_x = right_edge
    for x, label in reversed(starts):
        x = min(x, right_edge - label_width)
        if x + label_width <= next_x:
            labels.append((x, label))
            next_x = x
    return reversed(labels)


def load_config():
    config = json.loads((ROOT / 'profile.json').read_text(encoding='utf-8'))
    config['timezone'] = timezone(timedelta(minutes=config['timezone_offset_minutes']))
    return config

def fetch(query, variables, opener=urlopen, sleep=time.sleep):
    token = os.environ.get('GITHUB_TOKEN')
    if not token:
        raise RuntimeError('Set GITHUB_TOKEN before refreshing activity')
    request = Request('https://api.github.com/graphql',
                      data=json.dumps({'query': query, 'variables': variables}).encode(),
                      headers={'Authorization': 'Bearer ' + token,
                               'Content-Type': 'application/json', 'User-Agent': 'profile-activity'})
    for attempt in range(4):
        delay = 2 ** attempt
        try:
            with opener(request, timeout=45) as response:
                result = json.load(response)
            if result.get('errors'):
                retryable = all(e.get('type') in ('RATE_LIMITED', 'INTERNAL', 'SERVICE_UNAVAILABLE')
                                for e in result['errors'])
                if retryable and attempt < 3:
                    sleep(delay)
                    continue
                raise RuntimeError('GitHub GraphQL request failed; check token permissions and API status')
            if not result.get('data', {}).get('user'):
                raise ValueError('GitHub returned no profile data')
            return result
        except HTTPError as error:
            error.close()
            limited = error.code == 403 and (error.headers.get('X-RateLimit-Remaining') == '0'
                                             or error.headers.get('Retry-After') is not None)
            if attempt == 3 or not (limited or error.code in (429, 500, 502, 503, 504)):
                raise RuntimeError(f'GitHub request failed (HTTP {error.code})') from None
            retry_after = error.headers.get('Retry-After', '')
            if retry_after.isdigit():
                delay = min(60, max(delay, int(retry_after)))
        except (URLError, TimeoutError, ConnectionError):
            if attempt == 3:
                raise RuntimeError('GitHub request failed after four network attempts') from None
        sleep(delay)

def validate_data(data):
    for key in COUNTS:
        if type(data.get(key)) is not int or data[key] < 0:
            raise ValueError('Invalid statistic: ' + key)
    validate_calendar(data['contributionCalendar'])

def validate_calendar(calendar):
    days = [day for week in calendar['weeks'] for day in week['contributionDays']]
    if not days:
        raise ValueError('Empty contribution calendar')
    previous = None
    for day in days:
        current = date.fromisoformat(day['date'])
        if previous is not None and current != previous + timedelta(days=1):
            raise ValueError('Calendar dates must be consecutive and unique')
        if type(day['weekday']) is not int or day['weekday'] != (current.weekday() + 1) % 7:
            raise ValueError('Calendar weekday mismatch')
        if type(day['contributionCount']) is not int or day['contributionCount'] < 0:
            raise ValueError('Invalid daily contribution count')
        if day['contributionLevel'] not in LEVELS:
            raise ValueError('Invalid contribution level')
        previous = current
    if type(calendar['totalContributions']) is not int or sum(d['contributionCount'] for d in days) != calendar['totalContributions']:
        raise ValueError('Calendar total mismatch')
