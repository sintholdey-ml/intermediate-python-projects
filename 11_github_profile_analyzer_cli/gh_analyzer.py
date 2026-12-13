import argparse
from collections import Counter
import json
import os
import sys
import requests

GITHUB_API_BASE = "https://api.github.com"

DEMO_DATA = {
    "octocat": {
        "profile": {
            "login": "octocat",
            "name": "The Octocat",
            "bio": "GitHub mascot & sample profile (Demo Fallback)",
            "public_repos": 8,
            "followers": 15000,
            "following": 9
        },
        "repos": [
            {
                "name": "Spoon-Knife",
                "fork": False,
                "language": "HTML",
                "stargazers_count": 12500,
                "forks_count": 53000,
                "html_url": "https://github.com/octocat/Spoon-Knife",
                "updated_at": "2025-01-10T12:00:00Z"
            },
            {
                "name": "Hello-World",
                "fork": False,
                "language": "Python",
                "stargazers_count": 2800,
                "forks_count": 1900,
                "html_url": "https://github.com/octocat/Hello-World",
                "updated_at": "2025-02-01T10:30:00Z"
            },
            {
                "name": "boysenberry-repo-1",
                "fork": False,
                "language": "JavaScript",
                "stargazers_count": 420,
                "forks_count": 110,
                "html_url": "https://github.com/octocat/boysenberry-repo-1",
                "updated_at": "2024-11-20T08:15:00Z"
            }
        ]
    }
}

def get_headers(token=None):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "Python-CLI-GitHub-Analyzer"
    }
    auth_token = token or os.getenv("GITHUB_TOKEN")
    if auth_token:
        headers["Authorization"] = f"Bearer {auth_token}"
    return headers

def fetch_user_profile(username, token=None, allow_demo=True):
    url = f"{GITHUB_API_BASE}/users/{username}"
    try:
        response = requests.get(url, headers=get_headers(token), timeout=15)
        if response.status_code == 404:
            print(f"❌ Error: GitHub user '{username}' not found.")
            sys.exit(1)
        if response.status_code == 403:
            reset_ts = response.headers.get("X-RateLimit-Reset")
            print("⚠️ GitHub API rate limit exceeded (403).")
            if reset_ts:
                print(f"   RateLimit-Reset timestamp: {reset_ts}")
            print("   Tip: Pass a token via '--token <PAT>' or set 'GITHUB_TOKEN' in environment.")
            if allow_demo and username.lower() in DEMO_DATA:
                print("   ℹ️ Switching to built-in demo dataset for testing...")
                return DEMO_DATA[username.lower()]["profile"], True
            sys.exit(1)
        response.raise_for_status()
        return response.json(), False
    except requests.RequestException as e:
        print(f"❌ Connection Error: {e}")
        sys.exit(1)

def fetch_user_repos(username, token=None, is_demo=False):
    if is_demo and username.lower() in DEMO_DATA:
        return DEMO_DATA[username.lower()]["repos"]

    url = f"{GITHUB_API_BASE}/users/{username}/repos"
    params = {"per_page": 100, "sort": "updated"}
    try:
        response = requests.get(url, headers=get_headers(token), params=params, timeout=15)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        print(f"⚠️ Warning: Could not fetch repositories ({e})")
        return []

def analyze_repos(repos):
    total_stars = 0
    total_forks = 0
    language_counter = Counter()
    repo_summaries = []

    for repo in repos:
        if repo.get("fork"):
            continue

        stars = repo.get("stargazers_count", 0)
        forks = repo.get("forks_count", 0)
        lang = repo.get("language") or "Unspecified"

        total_stars += stars
        total_forks += forks
        language_counter[lang] += 1

        repo_summaries.append({
            "name": repo.get("name"),
            "language": lang,
            "stars": stars,
            "forks": forks,
            "url": repo.get("html_url"),
            "updated_at": repo.get("updated_at")
        })

    top_repos = sorted(repo_summaries, key=lambda r: r["stars"], reverse=True)[:5]

    return {
        "original_repos_count": len(repo_summaries),
        "total_stars": total_stars,
        "total_forks": total_forks,
        "languages": dict(language_counter.most_common()),
        "top_starred_repos": top_repos
    }

def display_report(profile, analysis, is_demo=False):
    mode_tag = " [DEMO MODE]" if is_demo else ""
    print("\n" + "=" * 60)
    print(f"🐙 GITHUB PROFILE ANALYZER: @{profile.get('login')}{mode_tag}")
    print("=" * 60)
    print(f"  Name             : {profile.get('name') or 'N/A'}")
    print(f"  Bio              : {profile.get('bio') or 'N/A'}")
    print(f"  Public Repos     : {profile.get('public_repos', 0)} (Original: {analysis['original_repos_count']})")
    print(f"  Followers        : {profile.get('followers', 0)} | Following: {profile.get('following', 0)}")
    print(f"  Total Stars      : ⭐ {analysis['total_stars']} | Total Forks: 🍴 {analysis['total_forks']}")

    print("\n💻 Top Languages (Original Repos):")
    if analysis["languages"]:
        for lang, count in list(analysis["languages"].items())[:5]:
            print(f"   - {lang}: {count} repos")
    else:
        print("   - No language data available")

    print("\n🌟 Top Starred Original Repositories:")
    if analysis["top_starred_repos"]:
        for idx, r in enumerate(analysis["top_starred_repos"], start=1):
            print(f"   {idx}. {r['name']} ({r['language']}) — ⭐ {r['stars']}")
    else:
        print("   - No repositories found")

    print("=" * 60 + "\n")

def main():
    parser = argparse.ArgumentParser(description="GitHub Profile & Repository Analyzer CLI")
    parser.add_argument("-u", "--username", default="torvalds", help="GitHub username to analyze (default: torvalds)")
    parser.add_argument("-t", "--token", help="Optional GitHub Personal Access Token (or set GITHUB_TOKEN)")
    parser.add_argument("-o", "--output", help="Optional JSON file path to save the analysis report")
    parser.add_argument("--no-demo", action="store_true", help="Disable demo fallback on rate limit")

    args = parser.parse_args()

    print(f"🔍 Fetching GitHub data for '{args.username}'...")
    profile, is_demo = fetch_user_profile(args.username, token=args.token, allow_demo=not args.no_demo)
    repos = fetch_user_repos(args.username, token=args.token, is_demo=is_demo)
    analysis = analyze_repos(repos)

    display_report(profile, analysis, is_demo=is_demo)

    if args.output:
        report_data = {
            "username": profile.get("login"),
            "name": profile.get("name"),
            "public_repos": profile.get("public_repos"),
            "followers": profile.get("followers"),
            "demo_mode": is_demo,
            "analysis": analysis
        }
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(report_data, f, indent=4, ensure_ascii=False)
        print(f"💾 Analysis report saved to: {args.output}")

if __name__ == "__main__":
    main()
