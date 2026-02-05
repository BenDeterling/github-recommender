# GitHub Repository Recommender System

A hybrid recommendation system that suggests relevant GitHub repositories based on user interests and starred repos.


## Setup
```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up GitHub API token
# 1. Go to https://github.com/settings/tokens
# 2. Generate new token (classic) with 'public_repo' scope
# 3. Create .env file:
echo "GITHUB_TOKEN=your_token_here" > .env
```

## Usage
```bash
# Collect data
python scripts/collect_data.py

# Explore data
jupyter lab  # Open notebooks/01_data_exploration.ipynb

# Train models
python scripts/train_model.py
```

```

**File 4: `.env`** (this will NOT be committed)
```
GITHUB_TOKEN=your_actual_token_here