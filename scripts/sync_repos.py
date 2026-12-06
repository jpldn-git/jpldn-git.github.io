import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

# Configuration

GITHUB_USERNAME = "jpldn-git"
PUBLISH_TOPIC = "github-pages"

CATEGORIES = {
    "trading-and-execution": "Trading & Execution",
    "quant-research-ml-analytics": "Quantitative Research, ML & Analytics",
    "automation": "Automation",
}

# Only explicitly approved technical topics are published.
PUBLIC_TOPICS = {
    "machine-learning",
    "deep-learning",
    "backtesting",
    "trading",
    "execution",
    "time-series",
    "analytics",
}

OUTPUT_FILE = Path(__file__).resolve().parents[1] / "_data" / "projects.json"


def fetch_repositories():
    token = os.environ["REPO_METADATA_TOKEN"]

    repositories = []
    page = 1

    while True:
        url = (
            "https://api.github.com/user/repos"
            "?visibility=private"
            "&affiliation=owner"
            "&per_page=100"
            f"&page={page}"
        )

        request = Request(
            url,
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            },
        )

        with urlopen(request, timeout=30) as response:
            batch = json.load(response)

        repositories.extend(batch)

        if len(batch) < 100:
            break

        page += 1

    return repositories


def build_catalogue(repositories):
    catalogue = [{"title": title, "projects": []} for title in CATEGORIES.values()]

    for repo in repositories:
        topics = set(repo.get("topics") or [])

        if not repo.get("private"):
            continue

        if repo["owner"]["login"].lower() != GITHUB_USERNAME.lower():
            continue

        if PUBLISH_TOPIC not in topics:
            continue

        project = {
            "name": repo["name"],
            "description": repo.get("description") or "",
            "language": repo.get("language"),
            "topics": sorted(topics & PUBLIC_TOPICS),
        }

        for index, category_topic in enumerate(CATEGORIES):
            if category_topic in topics:
                catalogue[index]["projects"].append(project)
                break

    for category in catalogue:
        category["projects"].sort(key=lambda project: project["name"].lower())

    return catalogue


def main():
    repositories = fetch_repositories()
    catalogue = build_catalogue(repositories)

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    OUTPUT_FILE.write_text(
        json.dumps(catalogue, indent=4, ensure_ascii=False),
        encoding="utf-8",
    )

    count = sum(len(category["projects"]) for category in catalogue)

    print(f"Catalogue generated: {count} repositories.")


if __name__ == "__main__":
    main()
