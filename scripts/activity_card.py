"""Draws assets/activity.svg from GitHub's contribution data.

Totals only: private work is included as a count when the profile owner shares
private contributions, and no repository names are read or written.
"""
import datetime as dt
import json
import os
import urllib.request

LOGIN = os.environ.get("LOGIN", "vijayaprm")
OUT = "assets/activity.svg"
NIGHT, VIOLET, GOLD, MIST = "#1d1647", "#5f7bff", "#ffc63a", "#e9ecff"
FONT = "'Avenir Next','Segoe UI',Ubuntu,'Helvetica Neue',Arial,sans-serif"


def query(text, **variables):
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": text, "variables": variables}).encode(),
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        body = json.load(response)
    if body.get("errors"):
        raise SystemExit(f"GitHub API error: {body['errors']}")
    return body["data"]["user"]


def fetch():
    years = query(
        "query($l:String!){user(login:$l){contributionsCollection{contributionYears}}}", l=LOGIN
    )["contributionsCollection"]["contributionYears"]
    total = 0
    for year in years:
        total += query(
            "query($l:String!,$f:DateTime!,$t:DateTime!){user(login:$l){"
            "contributionsCollection(from:$f,to:$t){contributionCalendar{totalContributions}}}}",
            l=LOGIN, f=f"{year}-01-01T00:00:00Z", t=f"{year}-12-31T23:59:59Z",
        )["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    calendar = query(
        "query($l:String!){user(login:$l){contributionsCollection{contributionCalendar{"
        "totalContributions weeks{contributionDays{contributionCount}}}}}}", l=LOGIN
    )["contributionsCollection"]["contributionCalendar"]
    weeks = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in calendar["weeks"]]
    return total, calendar["totalContributions"], weeks


def draw(total, year, weeks, today):
    peak = max(weeks) or 1
    step = 580 / len(weeks)
    bars = "".join(
        f'<rect x="{560 + i * step:.1f}" y="{150 - max(3, n / peak * 104):.1f}" '
        f'width="{step - 3:.1f}" height="{max(3, n / peak * 104):.1f}" rx="2" '
        f'fill="{GOLD if n == peak else VIOLET}"/>'
        for i, n in enumerate(weeks)
    )
    # The API can count slightly fewer than the profile page, so round down.
    total, year = (f"{n // 100 * 100:,}+" if n >= 100 else str(n) for n in (total, year))
    label = f"{total} GitHub contributions in total and {year} in the last year"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 200" width="1200" height="200" '
        f'role="img" aria-label="{label}"><title>{label}</title>'
        f'<rect width="1200" height="200" rx="18" fill="{NIGHT}"/><g font-family="{FONT}" fill="{MIST}">'
        f'<text x="61" y="108" font-size="42" font-weight="700" letter-spacing="-1.5">{total}</text>'
        f'<text x="62" y="146" font-size="21">contributions in total</text>'
        f'<text x="300" y="108" font-size="42" font-weight="700" letter-spacing="-1.5" fill="{GOLD}">{year}</text>'
        f'<text x="302" y="146" font-size="21">in the last year</text>'
        f'<text x="560" y="178" font-size="17">Each bar is one week</text>'
        f'<text x="1140" y="178" font-size="17" text-anchor="end">Updated {today:%d %b %Y}</text></g>{bars}</svg>\n'
    )


if __name__ == "__main__":
    svg = draw(*fetch(), dt.datetime.now(dt.timezone.utc).date())
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(svg)
