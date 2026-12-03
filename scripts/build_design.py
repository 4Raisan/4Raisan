"""Build self-contained profile headers with a reduced-motion alternative."""
from pathlib import Path
from html import escape
from activity import load_config

CONFIG = load_config()
OUT = Path(__file__).resolve().parents[1] / 'assets'
BG, PANEL, BORDER = '#090F0D', '#101D17', '#294536'
GREEN, MINT, WHITE, MUTED = '#34D399', '#B4D7C4', '#F4F7F5', '#A5B8AD'


def text(x, y, value, size=24, color=WHITE, extra=''):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" {extra}>{escape(value)}</text>'


def rect(x, y, w, h, fill=PANEL, radius=14):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}" stroke="{BORDER}"/>'


def svg(width, height, body, animated=False):
    title = CONFIG['display_name'] + ' — ' + CONFIG['headline']
    motion = '.flow{animation:flow 9s linear infinite}@keyframes flow{to{stroke-dashoffset:-96}}' if animated else ''
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">
<title id="title">{escape(title)}</title>
<desc id="desc">{escape(CONFIG['tagline'])} An emerald forest beneath a cloud linked to three infrastructure nodes.</desc>
<defs><linearGradient id="surface" x2="1" y2="1"><stop stop-color="#0B1510"/><stop offset="1" stop-color="#111F19"/></linearGradient><pattern id="grid" width="24" height="24" patternUnits="userSpaceOnUse"><path d="M24 0H0V24" fill="none" stroke="#294536" stroke-opacity=".25"/></pattern></defs>
<style>text{{font-family:Arial,Helvetica,sans-serif}}.mono{{font-family:Consolas,monospace}}{motion}@media(prefers-reduced-motion:reduce){{.flow{{animation:none}}}}</style>
{rect(1, 1, width-2, height-2, 'url(#surface)', 20)}
{body}</svg>'''


def landscape():
    art = '<g><path d="M0 202 88 113 150 165 225 92 320 156 410 108 460 151V258H0Z" fill="#142f28"/>'
    art += '<path d="M0 242 91 185 166 215 263 160 337 207 460 163V258H0Z" fill="#1a4033"/>'
    for x, y, scale in ((29, 145, 1.1), (67, 181, .74), (128, 176, .88),
                        (331, 168, .89), (379, 142, 1.15), (429, 181, .78)):
        art += f'<g transform="translate({x} {y}) scale({scale})"><path d="M0 0-16 24h8l-14 18h10l-15 19h54L12 42h10L8 24h8Z" fill="#205840"/><path d="M0 24v48" stroke="#4cb68b" stroke-opacity=".6"/></g>'
    art += '<path d="M173 87a22 22 0 0 1-2-44 43 43 0 0 1 81-7 26 26 0 0 1 28 51Z" fill="#102c2a" stroke="#9ee8d0" stroke-width="2"/>'
    route = 'M225 87v40m-68 24v-24h136v24m-68-24v24'
    art += f'<path d="{route}" fill="none" stroke="#376f61" stroke-width="2"/><path class="flow" d="{route}" fill="none" stroke="#a8f5d7" stroke-width="2" stroke-dasharray="7 41"/>'
    for x in (157, 225, 293):
        art += f'<rect x="{x-19}" y="151" width="38" height="24" rx="6" fill="#102c2a" stroke="#78c8ae"/><circle cx="{x-10}" cy="163" r="2.5" fill="#91f9c7"/><path d="M{x-3} 163h12" stroke="#78c8ae"/>'
    return art + '</g>'


def desktop():
    body = '<rect x="716" y="20" width="460" height="258" rx="16" fill="url(#grid)"/>'
    body += '<g transform="translate(715 19)">' + landscape() + '</g>'
    body += text(48, 63, CONFIG['username'].upper(), 14, GREEN, 'class="mono" letter-spacing="2"')
    body += text(46, 139, CONFIG['display_name'], 56, WHITE, 'font-weight="700" letter-spacing="-1.5"')
    body += text(48, 190, CONFIG['headline'], 29, MINT)
    body += '<path d="M48 231h150" stroke="#34D399" stroke-width="2"/>'
    return body


def mobile():
    body = '<g transform="translate(250 143) scale(.45)">' + landscape() + '</g>'
    body += text(28, 40, CONFIG['username'].upper(), 12, GREEN, 'class="mono" letter-spacing="1"')
    body += text(26, 99, CONFIG['display_name'], 42, WHITE, 'font-weight="700" letter-spacing="-1"')
    body += text(28, 139, CONFIG['headline'], 24, MINT)
    body += '<path d="M28 172h90" stroke="#34D399" stroke-width="2"/>'
    return body


def main():
    OUT.mkdir(exist_ok=True)
    for name, content in (
        ('header.svg', svg(1200, 300, desktop(), animated=True)),
        ('header-static.svg', svg(1200, 300, desktop())),
        ('header-mobile.svg', svg(480, 274, mobile())),
    ):
        (OUT / name).write_text(content, encoding='utf-8')
    print('Built desktop, static and mobile profile headers.')


if __name__ == '__main__':
    main()
