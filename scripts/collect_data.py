"""
GitHub Data Collector - Starter Script
Collects popular repositories and their stargazers
"""

import requests
import pandas as pd
import time
import os
from dotenv import load_dotenv
from tqdm import tqdm

load_dotenv()


class GitHubCollector:
    def __init__(self, token=None):
        self.token = token or os.getenv('GITHUB_TOKEN')
        self.headers = {
            'Authorization': f'token {self.token}',
            'Accept': 'application/vnd.github.v3+json'
        }
        self.base_url = 'https://api.github.com'

    def check_rate_limit(self):
        """Check remaining API calls"""
        response = requests.get(
            f'{self.base_url}/rate_limit',
            headers=self.headers
        )
        data = response.json()
        remaining = data['resources']['core']['remaining']
        reset_time = data['resources']['core']['reset']
        print(f"Rate limit - Remaining: {remaining}, Resets at: {time.ctime(reset_time)}")
        return remaining

    def search_repositories(self, query, max_repos=100):
        """Search for repositories matching query"""
        repos = []
        page = 1
        per_page = 100

        print(f"Searching repositories: {query}")

        while len(repos) < max_repos:
            response = requests.get(
                f'{self.base_url}/search/repositories',
                headers=self.headers,
                params={
                    'q': query,
                    'sort': 'stars',
                    'order': 'desc',
                    'per_page': per_page,
                    'page': page
                }
            )

            if response.status_code != 200:
                print(f"Error: {response.status_code} - {response.text}")
                break

            data = response.json()
            items = data.get('items', [])

            if not items:
                break

            for repo in items:
                repos.append({
                    'repo_id': repo['id'],
                    'name': repo['name'],
                    'full_name': repo['full_name'],
                    'owner': repo['owner']['login'],
                    'description': repo.get('description', ''),
                    'language': repo.get('language', 'Unknown'),
                    'stars': repo['stargazers_count'],
                    'forks': repo['forks_count'],
                    'topics': repo.get('topics', []),
                    'created_at': repo['created_at'],
                    'updated_at': repo['updated_at'],
                    'url': repo['html_url']
                })

            page += 1
            time.sleep(1)

            if len(repos) >= max_repos:
                repos = repos[:max_repos]
                break

        return pd.DataFrame(repos)

    def get_stargazers(self, repo_full_name, max_users=100):
        """Get users who starred a repository"""
        stargazers = []
        page = 1
        per_page = 100

        while len(stargazers) < max_users:
            response = requests.get(
                f'{self.base_url}/repos/{repo_full_name}/stargazers',
                headers=self.headers,
                params={
                    'per_page': per_page,
                    'page': page
                }
            )

            if response.status_code != 200:
                break

            users = response.json()

            if not users:
                break

            for user in users:
                stargazers.append({
                    'username': user['login'],
                    'user_id': user['id']
                })

            if len(users) < per_page:
                break

            page += 1
            time.sleep(0.5)

        return stargazers


def collect_initial_dataset(languages=['Python', 'JavaScript'],
                            repos_per_language=50,
                            max_stargazers=50):
    """
    Collect initial dataset for experimentation
    """

    collector = GitHubCollector()

    collector.check_rate_limit()

    all_repos = []
    for lang in languages:
        print(f"\n{'=' * 50}")
        print(f"Collecting {lang} repositories...")
        print(f"{'=' * 50}")

        query = f"language:{lang} stars:>100"
        repos_df = collector.search_repositories(query, max_repos=repos_per_language)
        all_repos.append(repos_df)

        print(f"Collected {len(repos_df)} {lang} repositories")
        time.sleep(2)

    repos_df = pd.concat(all_repos, ignore_index=True)
    repos_df = repos_df.drop_duplicates(subset=['repo_id'])

    print(f"\nTotal unique repositories: {len(repos_df)}")

    repos_df.to_csv('data/raw/repositories.csv', index=False)
    print(f" Saved repositories to data/raw/repositories.csv")

    print(f"\n{'=' * 50}")
    print("Collecting stargazers (this may take a while)...")
    print(f"{'=' * 50}")

    interactions = []

    for idx, repo in tqdm(repos_df.iterrows(), total=len(repos_df)):
        stargazers = collector.get_stargazers(
            repo['full_name'],
            max_users=max_stargazers
        )

        for user in stargazers:
            interactions.append({
                'user_id': user['user_id'],
                'username': user['username'],
                'repo_id': repo['repo_id'],
                'repo_name': repo['full_name'],
                'interaction_type': 'star'
            })

        if idx % 10 == 0 and idx > 0:
            remaining = collector.check_rate_limit()
            if remaining < 100:
                print("️  Approaching rate limit. Consider pausing.")

        time.sleep(1)

    interactions_df = pd.DataFrame(interactions)

    print(f"\nTotal interactions collected: {len(interactions_df)}")
    print(f"Unique users: {interactions_df['user_id'].nunique()}")
    print(f"Unique repos: {interactions_df['repo_id'].nunique()}")

    interactions_df.to_csv('data/raw/interactions.csv', index=False)
    print(f" Saved interactions to data/raw/interactions.csv")

    print(f"\n{'=' * 50}")
    print("Dataset Statistics")
    print(f"{'=' * 50}")
    print(f"Repositories: {len(repos_df)}")
    print(f"Users: {interactions_df['user_id'].nunique()}")
    print(f"Interactions: {len(interactions_df)}")
    print(
        f"Sparsity: {100 * (1 - len(interactions_df) / (interactions_df['user_id'].nunique() * repos_df['repo_id'].nunique())):.2f}%")
    print(f"\nTop Languages:")
    print(repos_df['language'].value_counts().head())

    return repos_df, interactions_df


if __name__ == "__main__":
    print(" GitHub Recommender - Data Collection")
    print("=" * 60)

    if not os.getenv('GITHUB_TOKEN'):
        print("  Warning: No GITHUB_TOKEN found in .env file")
        print("You'll hit rate limits quickly without authentication")
        print("\nTo get a token:")
        print("1. Go to https://github.com/settings/tokens")
        print("2. Generate new token (classic)")
        print("3. Select 'public_repo' scope")
        print("4. Copy token to .env file as GITHUB_TOKEN=your_token")
        print("\nContinuing with unauthenticated requests (very limited)...")
        time.sleep(3)

    repos_df, interactions_df = collect_initial_dataset(
        languages=['Python', 'JavaScript'],
        repos_per_language=30,
        max_stargazers=50
    )

    print("\n Initial data collection complete!")
    print("\nNext steps:")
    print("1. Open notebooks/01_data_exploration.ipynb")
    print("2. Explore the data and understand patterns")
    print("3. Start building your first model!")