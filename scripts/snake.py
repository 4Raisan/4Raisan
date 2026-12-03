"""Validate and frame the original Platane/snk SVG against the GitHub calendar."""
import re
from calendar import month_abbr
import xml.etree.ElementTree as ET
from activity import LEVELS, CALENDAR_THEME


def validate_cells(source, cells, weeks):
    # The pinned Platane renderer uses a 16px grid and one CSS class per occupied cell.
    levels = dict(re.findall(r'\.c\.(c[0-9a-z]+)\{fill:var\(--c([1-4])\)', source))
    actual = {}
    for cell in cells:
        x, y = int(cell.attrib['x']), int(cell.attrib['y'])
        position = ((x - 2) // 16, (y - 2) // 16)
        classes = cell.attrib['class'].split()
        level = 0 if classes == ['c'] else int(levels.get(classes[-1], -1))
        if (x - 2) % 16 or (y - 2) % 16 or position in actual or level < 0:
            raise ValueError('Invalid snake cell')
        actual[position] = level
    for x, week in enumerate(weeks):
        for day in week['contributionDays']:
            if actual.pop((x, day['weekday']), None) != LEVELS.index(day['contributionLevel']):
                raise ValueError('Snake and calendar differ on ' + day['date'])
    if any(actual.values()):
        raise ValueError('Snake has activity outside the calendar')


def prepare(source, calendar):
    doc = ET.fromstring(source)
    ns = '{http://www.w3.org/2000/svg}'
    if doc.tag != ns + 'svg' or 'Generated with https://github.com/Platane/snk' not in source:
        raise ValueError('Expected the original Platane contribution snake')
    if not any('s' in n.get('class', '').split() for n in doc) or '@keyframes' not in source:
        raise ValueError('Missing original snake animation')
    weeks = calendar['weeks']
    cells = [n for n in doc if 'c' in n.get('class', '').split()]
    columns = sorted({float(n.attrib['x']) for n in cells})
    if len(columns) != len(weeks):
        raise ValueError('Snake and calendar dates do not match; preserving previous assets')
    validate_cells(source, cells, weeks)
    first = weeks[0]['contributionDays'][0]['date']
    last = weeks[-1]['contributionDays'][-1]['date']
    years = first[:4] if first[:4] == last[:4] else first[:4] + '–' + last[:4]
    labels = f'<g font-family="Arial,Helvetica,sans-serif"><text x="2" y="-42" fill="var(--text)" font-size="18">Contributions · {years}</text>'
    previous_month = None
    for column, week in zip(columns, weeks):
        # A month starts at the column containing its first day, as on GitHub.
        days = week['contributionDays']
        boundary = next((d['date'] for d in days if d['date'].endswith('-01')), None)
        date = boundary or days[0]['date']
        month = date[:7]
        if month != previous_month:
            # Leave enough room for a three-letter month at the right edge.
            next_week = weeks[1]['contributionDays'] if len(weeks) > 1 else []
            short_first_month = column == columns[0] and any(
                day['date'].endswith('-01') for day in next_week)
            if not short_first_month and column <= columns[-1] - 28:
                labels += f'<text x="{column:g}" y="-10" fill="var(--muted)" font-size="16">{month_abbr[int(date[5:7])]}</text>'
            previous_month = month
    labels += '</g>'
    x, y, width, height = map(float, doc.attrib['viewBox'].split())
    y -= 32
    height += 32
    source = re.sub(r'viewBox="[^"]+"', f'viewBox="{x:g} {y:g} {width:g} {height:g}"', source, count=1)
    source = re.sub(r'height="[^"]+"', f'height="{height:g}"', source, count=1)
    background = f'<rect x="{x:g}" y="{y:g}" width="{width:g}" height="{height:g}" rx="14" fill="var(--surface)"/>'
    end = source.index('>') + 1
    source = source[:end] + background + source[end:]
    # Keep each day's intensity visible while the snake and collection bar animate.
    style = CALENDAR_THEME + '.c{animation:none!important}@media(prefers-reduced-motion:reduce){*{animation:none!important}}'
    source = source.replace('</svg>', labels + '<style>' + style + '</style></svg>')
    ET.fromstring(source)
    return source
