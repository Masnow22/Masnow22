"""Refresh both profile cards from Masnow22's public GitHub profile and avatar."""

import json
from io import BytesIO
from itertools import count
from pathlib import Path
from tempfile import TemporaryDirectory
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from xml.etree import ElementTree

from PIL import Image

from profile_card import render_card


ACCOUNT = "Masnow22"
PROFILE_URL = f"https://api.github.com/users/{ACCOUNT}"
ASSETS = Path(__file__).resolve().parents[1] / "assets"


def fetch(url, accept):
    # Public stats requests intentionally have no GitHub token.
    request = Request(url, headers={"User-Agent": "Masnow22-profile", "Accept": accept})
    for attempt in range(3):
        try:
            with urlopen(request, timeout=25) as response:
                return response.read()
        except HTTPError as error:
            if error.code not in {500, 502, 503, 504} or attempt == 2:
                raise
        except (URLError, TimeoutError):
            if attempt == 2:
                raise
        sleep(2 ** attempt)


def public_repo_stats():
    """Count owned public repositories, including forks, and the stars on them."""
    stars_by_repo = {}
    for page in count(1):
        url = f"{PROFILE_URL}/repos?type=owner&sort=created&direction=asc&per_page=100&page={page}"
        repos = json.loads(fetch(url, "application/vnd.github+json"))
        for repo in repos:
            if repo["private"] is False and repo["owner"]["login"].casefold() == ACCOUNT.casefold():
                stars_by_repo[repo["id"]] = repo["stargazers_count"]
        if len(repos) < 100:
            return len(stars_by_repo), sum(stars_by_repo.values())


def main():
    profile = json.loads(fetch(PROFILE_URL, "application/vnd.github+json"))
    repositories, stars = public_repo_stats()
    with Image.open(BytesIO(fetch(profile["avatar_url"], "image/*"))) as avatar:
        # Stage and validate both renders before replacing any existing cards.
        ASSETS.mkdir(exist_ok=True)
        with TemporaryDirectory(dir=ASSETS) as tempdir:
            staged = []
            for theme in ("light", "dark"):
                svg = render_card(avatar, repositories=repositories, followers=profile["followers"],
                                  stars=stars, dark=theme == "dark")
                ElementTree.fromstring(svg)
                path = Path(tempdir) / f"neofetch-{theme}.svg"
                path.write_bytes(svg.encode("utf-8"))
                staged.append(path)
            for path in staged:
                path.replace(ASSETS / path.name)
    print(f"Public repositories: {repositories}; stars received: {stars}; followers: {profile['followers']}")


if __name__ == "__main__":
    main()
