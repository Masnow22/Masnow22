"""Render a self-contained Neofetch card from the account's public avatar."""

from html import escape
from itertools import groupby

from PIL import Image, ImageFilter, ImageOps


DARK = {
    "surface": "#151b1a", "bar": "#1c2422", "rule": "#35423d",
    "text": "#eff2e9", "muted": "#abc0b5", "accent": "#a8d9b0",
    "paper": "#cfceba", "ink": "#282b23", "olive": "#3f4129", "red": "#863729",
    "swatches": ("#53685a", "#799078", "#a8d9b0", "#c9c9ac", "#d5a58b", "#b16854"),
}
LIGHT = {
    "surface": "#fcfbf5", "bar": "#f1f1e8", "rule": "#d6dbce",
    "text": "#26332b", "muted": "#4d6455", "accent": "#366c4c",
    "paper": "#e5e3d3", "ink": "#2c3028", "olive": "#484a2e", "red": "#9e3b2e",
    "swatches": ("#435b4a", "#66836c", "#96ba9b", "#c5c7a7", "#c79576", "#a75e49"),
}
MONO = "ui-monospace, SFMono-Regular, Consolas, Liberation Mono, monospace"


def _portrait(avatar, theme):
    # Each glyph occupies a taller cell than it is wide. Sample accordingly to
    # keep the proportions of the original square GitHub avatar.
    columns, rows = 68, 41
    size = 254
    image = ImageOps.exif_transpose(avatar).convert("RGBA")
    white = Image.new("RGBA", image.size, "white")
    white.alpha_composite(image)
    side = min(white.size)
    square = ImageOps.fit(white.convert("RGB"), (side, side), method=Image.Resampling.LANCZOS)
    photo = square.resize((columns, rows), resample=Image.Resampling.LANCZOS)
    photo = photo.filter(ImageFilter.UnsharpMask(radius=1.0, percent=105, threshold=3))
    tone = ImageOps.autocontrast(photo.convert("L"), cutoff=(0.5, 1))
    ramp = " .,:;i+oxO%#@"
    lines = []
    for y in range(rows):
        cells = []
        for x in range(columns):
            r, g, b = photo.getpixel((x, y))
            darkness = (255 - tone.getpixel((x, y))) / 255
            if r - g > 20 and r - b > 25:
                pigment = "red"
                darkness = max(darkness, (r - g) / 135)
            elif min(r, g) - b > 16 and abs(r - g) < 23:
                pigment = "olive"
            else:
                pigment = "ink"
            index = round(min(1.0, darkness) ** 0.78 * (len(ramp) - 1))
            cells.append((pigment if index else "ink", ramp[index]))
        spans = []
        for pigment, run in groupby(cells, key=lambda cell: cell[0]):
            chars = escape("".join(cell[1] for cell in run))
            if pigment == "ink":
                spans.append(chars)
            else:
                spans.append(f'<tspan fill="{theme[pigment]}">{chars}</tspan>')
        baseline = 80 + (y + 0.83) * size / rows
        lines.append(f'<text x="37" y="{baseline:.2f}" textLength="{size}" '
                     f'lengthAdjust="spacingAndGlyphs">{"".join(spans)}</text>')
    return "\n".join(lines)


def render_card(avatar: Image.Image, *, repositories: int, followers: int,
                stars: int, dark: bool) -> str:
    """Return a deterministic light or dark SVG, with no external resources."""
    theme = DARK if dark else LIGHT
    portrait = _portrait(avatar, theme)
    swatches = "".join(
        f'<rect x="{748 + i * 18}" y="21" width="16" height="9" rx="1" fill="{color}"/>'
        for i, color in enumerate(theme["swatches"])
    )
    stats = []
    for left, number, label in (
        (328, repositories, "Public repos"), (510, followers, "Followers"),
        (685, stars, "Stars received"),
    ):
        stats.append(f'<text x="{left}" y="297" font-size="32" font-weight="700">{number:,}</text>')
        stats.append(f'<text x="{left}" y="322" font-size="15" fill="{theme["muted"]}">{label}</text>')

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="884" height="365" viewBox="0 0 884 365" role="img" aria-labelledby="title desc">
<title id="title">Masnow22's Neofetch profile</title>
<desc id="desc">ASCII portrait from Masnow22's GitHub avatar. Research interests: AI, operations research, optimization, LLM agents and VLM. {repositories:,} public repositories, {followers:,} followers, {stars:,} stars received.</desc>
<rect x=".5" y=".5" width="883" height="364" rx="14" fill="{theme["surface"]}" stroke="{theme["rule"]}"/>
<path d="M15 1h854q14 0 14 14v35H1V15Q1 1 15 1Z" fill="{theme["bar"]}"/>
<path d="M1 50.5h882" stroke="{theme["rule"]}"/>
<g font-family="{MONO}" fill="{theme["text"]}">
<text x="28" y="32" font-size="17"><tspan fill="{theme["accent"]}" font-weight="700">$</tspan> neofetch</text>
<g aria-hidden="true">{swatches}</g>
<rect x="26" y="69" width="276" height="276" rx="5" fill="{theme["paper"]}"/>
<g font-family="{MONO}" font-size="7.05" font-weight="700" fill="{theme["ink"]}" xml:space="preserve" aria-hidden="true">
{portrait}
</g>
<text x="326" y="117" font-size="38" font-weight="700">Masnow22<tspan fill="{theme["accent"]}">@</tspan>github</text>
<path d="M328 137.5h526" stroke="{theme["rule"]}"/>
<text x="328" y="170" font-size="15" font-weight="700" fill="{theme["accent"]}">Research interests</text>
<text x="328" y="201" font-size="19">AI · Operations research · Optimization</text>
<text x="328" y="227" font-size="19">LLM agents · VLM</text>
<path d="M328 248.5h526" stroke="{theme["rule"]}"/>
{"".join(stats)}
</g>
</svg>
"""
