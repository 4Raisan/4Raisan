"""Stage GitHub's public activity data and static contribution calendar."""
import json
from datetime import datetime
from activity import ROOT, COUNTS, LEVELS, CALENDAR_THEME, month_labels, load_config, fetch, validate_data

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
    days = [d for w in data['contributionCalendar']['weeks'] for d in w['contributionDays']]
    period = days[0]['date'] + ' — ' + days[-1]['date']
    out = root / '.generated'
    out.mkdir(exist_ok=True)
    print('Generated public contribution statistics and calendar for', period)

    calendar = data['contributionCalendar']
    weeks = calendar['weeks']
    colors = {level: f'var(--c{i})' for i, level in enumerate(LEVELS)}
    width = 36 + len(weeks)*14
    body = f'<rect x="2" y="2" width="{width-4}" height="204" rx="14" fill="var(--surface)" stroke="var(--border)" stroke-width="3"/><text x="18" y="34" fill="var(--text)" font-size="18">{calendar["totalContributions"]:,} contributions</text>'
    columns = [18 + i * 14 for i in range(len(weeks))]
    for x, label in month_labels(weeks, columns, columns[-1] + 11, 40):
        body += f'<text class="month" x="{x}" y="60" fill="var(--muted)" font-size="12">{label}</text>'
    for x, week in zip(columns, weeks):
        dates = week['contributionDays']
        for d in dates:
            body += f'<rect x="{x}" y="{72+d["weekday"]*14}" width="11" height="11" rx="2" fill="{colors[d["contributionLevel"]]}"><title>{d["date"]}: {d["contributionCount"]} contributions</title></rect>'
    body += f'<text x="18" y="192" fill="var(--muted)" font-size="12">{period} · GitHub calendar dates</text>'
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="208" viewBox="0 0 {width} 208" role="img"><title>GitHub contribution calendar</title><style>{CALENDAR_THEME}text{{font-family:Arial,Helvetica,sans-serif}}</style>{body}</svg>'
    (out/'calendar.svg').write_text(svg,encoding='utf-8')
    calendar['refreshedAt'] = local_now.strftime('%Y-%m-%d %H:%M ') + config['timezone_label']
    calendar['statistics'] = {key: data[key] for key in COUNTS}
    (out/'calendar.json').write_text(json.dumps(calendar),encoding='utf-8')


if __name__ == '__main__':
    generate()
