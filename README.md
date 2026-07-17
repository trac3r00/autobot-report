# autobot-report

[![Python](https://img.shields.io/badge/python-3.9%2B-blue)](https://www.python.org/)
[![discord.py](https://img.shields.io/badge/discord.py-2.3%2B-7289da)](https://discordpy.readthedocs.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

> A production-quality Discord bot that delivers on-demand and recurring reports for weather, crypto prices, news, and article summaries.

**autobot-report** is a cog-based Discord bot built with [`discord.py`](https://discordpy.readthedocs.io/). It integrates with OpenWeatherMap, CoinGecko, NewsAPI, and OpenAI to provide useful real-time information, and it uses APScheduler to deliver recurring reports in Discord channels.

---

## Features

- **Weather reports** — current conditions for any city via OpenWeatherMap.
- **Crypto prices** — real-time prices and 24h changes via CoinGecko (no API key required).
- **News headlines** — top 5 articles for any topic via NewsAPI.
- **Article summaries** — summarize any URL via OpenAI GPT-3.5, with a local heuristic fallback if no API key is configured.
- **Recurring scheduled reports** — schedule daily or weekly reports per channel, persisted in SQLite.
- **Health status** — check bot uptime, latency, guild count, and upstream API status.
- **Hybrid commands** — most commands work as both slash commands (`/`) and prefix commands (`!`).
- **Production-ready** — structured logging, graceful shutdown, Docker support, health checks, and 33 unit tests.

---

## Architecture

The project follows a **cog-based architecture** so each feature is isolated and easy to extend.

```
autobot_report/
├── bot.py                 # Main discord.py client, cog loader, command sync
├── config.py              # Environment-aware configuration
├── database.py            # SQLite persistence layer for schedules & preferences
├── http_client.py         # Shared aiohttp session and safe fetch helpers
├── scheduler.py           # APScheduler manager for recurring reports
├── report_engine.py       # Builds formatted reports for scheduled jobs
├── cogs/                  # Discord command groups (one per feature)
│   ├── weather.py
│   ├── crypto.py
│   ├── news.py
│   ├── summarize.py
│   ├── schedule.py
│   └── status.py
└── services/              # API integrations and business logic
    ├── weather.py         # OpenWeatherMap
    ├── crypto.py          # CoinGecko
    ├── news.py            # NewsAPI
    ├── summarizer.py      # OpenAI + fallback
    └── status.py          # Health checks
```

### How it works

1. `AutoBotReport` loads every cog from `autobot_report/cogs/` during `setup_hook()`.
2. Slash commands are synced to test guilds (if configured) or globally.
3. On `on_ready`, the `SchedulerManager` starts and restores persisted schedules from SQLite.
4. Each scheduled job dispatches a report built by `ReportEngine`, which reuses the service layer.
5. The shared `HTTPClient` provides a single `aiohttp.ClientSession` with timeout and user-agent handling.

---

## Setup

### Prerequisites

- Python 3.9+
- A Discord bot token ([Discord Developer Portal](https://discord.com/developers/applications))
- (Optional) API keys:
  - [OpenWeatherMap](https://openweathermap.org/api) — for `/weather`
  - [NewsAPI](https://newsapi.org/) — for `/news`
  - [OpenAI](https://platform.openai.com/) — for AI-powered `/summarize`

### Local installation

```bash
# 1. Clone the repository
git clone https://github.com/trac3r00/autobot-report.git
cd autobot-report

# 2. Create a virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment variables
cp .env.example .env
# Edit .env and fill in your tokens/keys

# 5. Run the bot
python -m autobot_report.bot
# Or use the convenience script:
# ./run.sh
```

### Environment variables

| Variable | Required | Description |
|----------|----------|-------------|
| `DISCORD_BOT_TOKEN` | **Yes** | Your Discord bot token. |
| `COMMAND_PREFIX` | No | Prefix for text commands. Default: `!` |
| `BOT_ACTIVITY` | No | Status activity text. Default: `/weather, /crypto, /news, /summarize` |
| `OPENWEATHERMAP_API_KEY` | No | OpenWeatherMap API key. |
| `NEWS_API_KEY` | No | NewsAPI key. |
| `OPENAI_API_KEY` | No | OpenAI API key for `/summarize`. |
| `TEST_GUILD_IDS` | No | Comma-separated guild IDs for fast command sync during development. |
| `DATABASE_PATH` | No | SQLite path. Default: `./data/autobot_report.db` |
| `HTTP_TIMEOUT` | No | Request timeout in seconds. Default: `10` |
| `LOG_LEVEL` | No | Logging level. Default: `INFO` |

### Running tests

```bash
python -m pytest -q
```

The project includes 33 tests covering configuration, database, HTTP client, services, cogs, scheduler, status, and summarizer logic.

---

## Slash Commands

| Command | Description | Parameters | API Key Required |
|---------|-------------|------------|------------------|
| `/weather <city>` | Current weather for a city. | `city` — e.g. `London`, `New York` | OpenWeatherMap |
| `/crypto <symbol>` | Real-time crypto price and 24h change. | `symbol` — e.g. `BTC`, `ETH`, `solana` | None |
| `/news <topic>` | Top 5 news headlines for a topic. | `topic` — e.g. `artificial intelligence`, `Tesla` | NewsAPI |
| `/summarize <url>` | Summarize an article by URL. | `url` — article URL | OpenAI (recommended) |
| `/schedule` | Create a recurring daily/weekly report in the current channel. | `report_type`, `payload`, `frequency` | Depends on report type |
| `/schedules` | List recurring reports for this server. | — | — |
| `/unschedule <id>` | Delete a recurring report by its ID. | `schedule_id` | — |
| `/status` | Show bot health, uptime, and API status. | — | — |

### Prefix command equivalents

All content commands also support the configured prefix (`!` by default):

- `!weather <city>`
- `!crypto <symbol>`
- `!news <topic>`
- `!summarize <url>`
- `!status`

### Scheduling reports

Use `/schedule` to create a recurring report:

```
/schedule report_type: Weather payload: London frequency: Daily
```

The bot will post the report every day at 09:00 UTC in the channel where the command was run. Available report types are `Weather`, `Crypto`, `News`, and `Summary`. Frequencies are `Daily` and `Weekly` (Mondays at 09:00 UTC).

List and remove schedules with `/schedules` and `/unschedule <id>`.

---

## Docker Deployment

### Build and run with Docker Compose

```bash
# 1. Make sure your .env file is populated
cp .env.example .env
# Edit .env

# 2. Build and start the container
docker compose up -d --build

# 3. View logs
docker compose logs -f autobot-report

# 4. Stop the bot
docker compose down
```

### Manual Docker build

```bash
docker build -t autobot-report:latest .
docker run -d \
  --name autobot-report \
  --env-file .env \
  -v ./data:/app/data \
  --restart unless-stopped \
  autobot-report:latest
```

### Notes

- The SQLite database is stored in `./data` and mounted into the container so schedules persist across restarts.
- The image runs as a non-root `bot` user (UID 1000) for security.
- The `docker-compose.yml` includes a health check and log rotation.

---

## Contributing

Contributions are welcome! Please follow the existing code style and keep the test suite green.

1. Fork the repository and create a feature branch.
2. Install development dependencies:
   ```bash
   pip install -e ".[dev]"
   ```
3. Add or update tests for any new behavior.
4. Run the full test suite:
   ```bash
   python -m pytest -q
   ```
5. Submit a pull request with a clear description of the change.

### Project guidelines

- **Cogs**: Put new Discord commands in `autobot_report/cogs/`. Add a matching `setup` coroutine.
- **Services**: Put API integrations in `autobot_report/services/`. Keep formatting separate from fetching.
- **Tests**: Cover services, cogs, database, and scheduler logic in `tests/`.
- **Configuration**: Add new environment variables to `config.py` and document them here.

---

## License

This project is licensed under the MIT License.

---

## Author

**Minseo-Choi** — <rt.cms012@gmail.com>
