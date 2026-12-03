"""Public activity card using fields accessible to a repository GITHUB_TOKEN."""
import json
from html import escape
from datetime import datetime
from activity import ROOT, LEVELS, CALENDAR_THEME, month_labels, load_config, fetch, validate_data

query = '''query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar { totalContributions weeks { contributionDays { date weekday contributionCount contributionLevel } } }
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      totalPullRequestReviewContributions
    }
  }
}'''
def generate(root=ROOT, result=None, now=None):
    config = load_config()
    local_now = now or datetime.now(config['timezone'])
    # Match the default window used by the GitHub profile and the snake action.
    variables = {'login': config['username']}
    result = result if result is not None else fetch(query, variables)
    data = result['data']['user']['contributionsCollection']
    validate_data(data)
    rows = [('Commits', 'totalCommitContributions'), ('Pull requests', 'totalPullRequestContributions'),
            ('Issues', 'totalIssueContributions'), ('Code reviews', 'totalPullRequestReviewContributions')]
    days = [d for w in data['contributionCalendar']['weeks'] for d in w['contributionDays']]
    period = days[0]['date'] + ' — ' + days[-1]['date']
    total = data['contributionCalendar']['totalContributions']
    body = '<rect x="2" y="2" width="216" height="220" rx="14" fill="var(--surface)" stroke="var(--border)" stroke-width="3"/>'
    body += f'<text x="15" y="36" font-size="19" font-weight="bold" fill="var(--text)">{total:,} contributions</text>'
    for i, (label, key) in enumerate(rows):
        y = 67 + i * 32
        body += f'<text x="15" y="{y}" font-size="15" fill="var(--muted)">{label}</text>'
        body += f'<text x="205" y="{y}" text-anchor="end" data-statistic="{key}" font-size="19" font-weight="bold" fill="var(--text)">{data[key]:,}</text>'
    body += f'<text x="15" y="205" font-size="13" fill="var(--muted)">{period}</text>'
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="220" height="224" viewBox="0 0 220 224" role="img"><title>{escape(config["username"])} public GitHub activity</title><style>{CALENDAR_THEME}text{{font-family:Arial,Helvetica,sans-serif}}</style>{body}</svg>'
    out = root / '.generated'
    out.mkdir(exist_ok=True)
    (out/'stats.svg').write_text(svg,encoding='utf-8')
    print('Generated public contribution statistics and calendar for', period)

    calendar = data['contributionCalendar']
    weeks = calendar['weeks']
    colors = {level: f'var(--c{i})' for i, level in enumerate(LEVELS)}
    width = 36 + len(weeks)*14
    body = f'<rect x="2" y="2" width="{width-4}" height="194" rx="14" fill="var(--surface)" stroke="var(--border)" stroke-width="3"/><text x="18" y="34" fill="var(--text)" font-size="18">{calendar["totalContributions"]:,} contributions</text>'
    columns = [18 + i * 14 for i in range(len(weeks))]
    for x, label in month_labels(weeks, columns, columns[-1] + 11, 31):
        body += f'<text x="{x}" y="60" fill="var(--muted)" font-size="12">{label}</text>'
    for x, week in zip(columns, weeks):
        dates = week['contributionDays']
        for d in dates:
            body += f'<rect x="{x}" y="{72+d["weekday"]*14}" width="11" height="11" rx="2" fill="{colors[d["contributionLevel"]]}"><title>{d["date"]}: {d["contributionCount"]} contributions</title></rect>'
    body += f'<text x="18" y="182" fill="var(--muted)" font-size="12">{period} · GitHub calendar dates</text>'
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="198" viewBox="0 0 {width} 198" role="img"><title>GitHub contribution calendar</title><style>{CALENDAR_THEME}text{{font-family:Arial,Helvetica,sans-serif}}</style>{body}</svg>'
    (out/'calendar.svg').write_text(svg,encoding='utf-8')
    calendar['refreshedAt'] = local_now.strftime('%Y-%m-%d %H:%M ') + config['timezone_label']
    calendar['statistics'] = {key: data[key] for _, key in rows}
    (out/'calendar.json').write_text(json.dumps(calendar),encoding='utf-8')


if __name__ == '__main__':
    generate()
