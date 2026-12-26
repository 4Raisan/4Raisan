"""Validate a snapshot, then publish with recoverable file replacements."""
from pathlib import Path
import json
import os
import re
import tempfile
import xml.etree.ElementTree as ET
from activity import ROOT, validate_data
from snake import prepare as prepare_snake

NS = '{http://www.w3.org/2000/svg}'


def atomic_write(path, content):
    fd, temporary = tempfile.mkstemp(dir=path.parent, prefix='.' + path.name)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='') as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def recover(root):
    journal = root / '.generated/publish-backup.json'
    if journal.exists():
        for relative, content in json.loads(journal.read_text(encoding='utf-8')).items():
            if content is None:
                (root / relative).unlink(missing_ok=True)
            else:
                atomic_write(root / relative, content)
        journal.unlink()


def quantity(count, label):
    return f'{count:,} {label}' + ('' if count == 1 else 's')


def publish(root=ROOT):
    # An interrupted multi-file update is rolled back before trying another snapshot.
    recover(root)
    calendar = json.loads((root / '.generated/calendar.json').read_text(encoding='utf-8'))
    validate_data({**calendar['statistics'], 'contributionCalendar': calendar})
    days = [day for week in calendar['weeks'] for day in week['contributionDays']]
    staged = {}
    for name in ('calendar.svg', 'snake.svg'):
        source = (root / '.generated' / name).read_text(encoding='utf-8')
        doc = ET.fromstring(source)
        if doc.tag != NS + 'svg':
            raise ValueError('Invalid SVG')
        if name == 'snake.svg':
            staged['assets/' + name] = prepare_snake(source, calendar)
            continue
        if any(node.tag.startswith(NS + 'animate') or node.tag == NS + 'set' for node in doc.iter()):
            raise ValueError('Activity graphics must be static')
        expected = [f'{d["date"]}: {d["contributionCount"]} contributions' for d in days]
        actual = [n.text for n in doc.iter(NS + 'title')][1:]
        if actual != expected:
            raise ValueError('Calendar cells mismatch')
        texts = [n.text for n in doc.iter(NS + 'text')]
        if f'{calendar["totalContributions"]:,} contributions' not in texts:
            raise ValueError('Calendar heading mismatch')
        staged['assets/' + name] = source
    counts = calendar['statistics']
    summary = (
        f'**{quantity(calendar["totalContributions"], "contribution")}** · {days[0]["date"]} to {days[-1]["date"]}\n\n'
        f'{quantity(counts["totalCommitContributions"], "commit")} · '
        f'{quantity(counts["totalPullRequestContributions"], "pull request")} · '
        f'{quantity(counts["totalIssueContributions"], "issue")} · '
        f'{quantity(counts["totalPullRequestReviewContributions"], "code review")}'
    )
    readme, count = re.subn(r'<!-- activity-summary -->.*?<!-- /activity-summary -->',
                            f'<!-- activity-summary -->\n{summary}\n<!-- /activity-summary -->',
                            (root / 'README.md').read_text(encoding='utf-8'), flags=re.DOTALL)
    if count != 1:
        raise ValueError('Expected one activity summary')
    dated_readme, count = re.subn(
        r'<!-- activity-date -->.*?<!-- /activity-date -->',
        lambda _: '<!-- activity-date -->Updated ' + calendar['refreshedAt'] + '<!-- /activity-date -->',
        readme)
    if count != 1:
        raise ValueError('Expected one date marker')
    staged['README.md'] = readme
    backup = {name: (root / name).read_text(encoding='utf-8') if (root / name).exists() else None for name in staged}
    # Compare the entire calendar, including historical days, before advancing the timestamp.
    if staged == backup:
        print('Activity unchanged; keeping the previous snapshot timestamp.')
        return
    staged['README.md'] = dated_readme
    journal = root / '.generated/publish-backup.json'
    atomic_write(journal, json.dumps(backup))
    try:
        for name, source in staged.items():
            atomic_write(root / name, source)
    except BaseException:
        recover(root)
        raise
    journal.unlink()
    print('Validated activity assets:', calendar['totalContributions'], 'contributions')


if __name__ == '__main__':
    publish()
