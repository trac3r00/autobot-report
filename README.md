# autobot-report

[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](#license)

A Discord bot for on-demand and scheduled weather, cryptocurrency, news, and article-summary reports.

## Overview

`autobot-report` is a Python 3.9+ Discord bot built with `discord.py`. It provides slash commands for current weather, cryptocurrency market data, news headlines, URL summaries, recurring report schedules, and service status. Weather data comes from OpenWeatherMap, cryptocurrency data from CoinGecko, and news from NewsAPI. URL summaries use OpenAI when configured and fall back to a local extractive summary otherwise.

Recurring schedules are managed by APScheduler, stored in SQLite, and restored when the bot starts.

## Features

- Current weather by city, including temperature, conditions, humidity, and wind speed
- Cryptocurrency prices, market capitalization, and 24-hour price changes from CoinGecko
- Up to five English-language news results for a topic
- Article extraction and summarization from a URL, with an OpenAI-backed or local fallback path
- Daily or weekly reports delivered to the Discord channel where they were scheduled
- Persistent schedules scoped to a Discord server
- Bot uptime, latency, guild count, and upstream service status
- Slash commands for all features and configurable prefix commands for weather, crypto, news, summaries, and status
- Local and Docker-based deployment

## Architecture

```text
Discord
  |
  v
Command cogs (autobot_report/cogs/)
  |                  |
  v                  v
Service layer     SchedulerManager
  |                  |
  v                  v
External APIs     ReportEngine ----> Discord channel
                     |
                     v
                  SQLite
```

`AutoBotReport` initializes the SQLite database, loads each cog, and synchronizes application commands. The cogs call focused service classes through a shared `aiohttp` session. `SchedulerManager` registers persisted daily or weekly jobs and uses `ReportEngine` to build their messages.

## Installation

### Prerequisites

- Python 3.9 or later
- A Discord application and bot token
- An OpenWeatherMap API key for weather reports
- A NewsAPI key for news reports
- An OpenAI API key for model-generated summaries; without one, summaries use the built-in fallback

CoinGecko does not require an API key in this project.

### Local installation

```bash
git clone https://github.com/trac3r00/autobot-report.git
cd autobot-report

python -m venv .venv
source .venv/bin/activate
python -m pip install -e .

cp .env.example .env
# Edit .env and set DISCORD_BOT_TOKEN and any feature-specific API keys.

autobot-report
```

On Windows PowerShell, activate the environment with `.venv\Scripts\Activate.ps1`. The bot can also be started with `python -m autobot_report.bot` or, on Unix-like systems, `./run.sh`.

Prefix commands require Discord's Message Content intent. The bot requests this intent in code; it must also be enabled for the application in the Discord Developer Portal.

## Configuration

Configuration is loaded from environment variables. `python-dotenv` loads values from a `.env` file in the working directory, and [`.env.example`](.env.example) provides a template.

| Variable | Required | Default | Purpose |
| --- | --- | --- | --- |
| `DISCORD_BOT_TOKEN` | Yes | None | Token used to connect the bot to Discord. Startup fails if it is unset. |
| `OPENWEATHERMAP_API_KEY` | For weather | None | Enables `/weather`, `!weather`, and scheduled weather reports. |
| `NEWS_API_KEY` | For news | None | Enables `/news`, `!news`, and scheduled news reports. |
| `OPENAI_API_KEY` | No | None | Enables OpenAI summaries. If omitted or the OpenAI request fails, the local fallback is used. |
| `TEST_GUILD_IDS` | No | Empty | Comma-separated Discord guild IDs for guild-scoped command synchronization. Without it, commands are synchronized globally. |
| `COMMAND_PREFIX` | No | `!` | Prefix used by text commands. |
| `BOT_ACTIVITY` | No | `/weather, /crypto, /news, /summarize` | Activity text displayed for the bot. |
| `DATABASE_PATH` | No | `./data/autobot_report.db` | SQLite database file. Its parent directory is created automatically. |
| `HTTP_TIMEOUT` | No | `10` | Total timeout, in seconds, for shared HTTP requests. Invalid integer values fall back to `10`. |
| `LOG_LEVEL` | No | `INFO` | Python logging level. |

Do not commit `.env`; it is excluded by the repository's `.gitignore`.

## Usage

### Slash commands

| Command | Parameters | Behavior |
| --- | --- | --- |
| `/weather` | `city` | Gets current weather for a city. |
| `/crypto` | `symbol` | Gets CoinGecko market data for a ticker or CoinGecko coin ID. Common tickers such as `BTC`, `ETH`, and `SOL` are mapped automatically. |
| `/news` | `topic` | Gets up to five relevant English-language articles. |
| `/summarize` | `url` | Fetches an HTML page and returns a short summary. |
| `/schedule` | `report_type`, `payload`, `frequency` | Creates a recurring report in the current server channel. |
| `/schedules` | None | Lists recurring reports for the current server. |
| `/unschedule` | `schedule_id` | Removes a schedule from the current server. |
| `/status` | None | Shows bot and upstream service status. |

`/schedule` supports `weather`, `crypto`, `news`, and `summary` report types. The payload is respectively a city, cryptocurrency symbol or coin ID, news topic, or URL. Daily reports run at 09:00 UTC; weekly reports run at 09:00 UTC on Monday.

Example values in Discord's slash-command interface:

```text
/weather city:London
/crypto symbol:BTC
/news topic:artificial intelligence
/summarize url:https://example.com/article
/schedule report_type:Weather payload:London frequency:Daily
```

### Prefix commands

The following text commands use `COMMAND_PREFIX`, which defaults to `!`:

```text
!weather London
!crypto BTC
!news artificial intelligence
!summarize https://example.com/article
!status
```

Scheduling commands are available only as slash commands.

## Docker

Create `.env` from the provided template, then build and start the service:

```bash
cp .env.example .env
# Edit .env before starting the container.

docker compose up -d --build
docker compose logs -f autobot-report
```

Stop and remove the container with:

```bash
docker compose down
```

The Compose configuration mounts `./data` at `/app/data`, preserving the default SQLite database across container replacements. The image runs the bot as the non-root `bot` user with UID 1000.

## Development

Install the project in editable mode with its test dependencies:

```bash
python -m pip install -e ".[dev]"
python -m pytest -q
```

Tests cover configuration, SQLite persistence, HTTP behavior, services, cogs, scheduling, status output, and summarization.

## Project structure

```text
autobot_report/
├── bot.py              # Bot lifecycle, cog loading, and command synchronization
├── config.py           # Environment-variable configuration
├── database.py         # SQLite schedules and user preferences
├── http_client.py      # Shared asynchronous HTTP client
├── report_engine.py    # Report generation for scheduled jobs
├── scheduler.py        # APScheduler integration and Discord delivery
├── cogs/               # Discord slash and prefix command handlers
└── services/           # Weather, crypto, news, summary, and status services
tests/                  # Pytest test suite
```

## License

The project metadata declares this project under the MIT License.

## Maintainer

[Minseo Choi](https://github.com/Trac3r00)
