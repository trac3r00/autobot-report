"""Sanity check for cog loading."""
from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from autobot_report.cogs.crypto import CryptoCog
from autobot_report.cogs.news import NewsCog
from autobot_report.cogs.schedule import ScheduleCog
from autobot_report.cogs.status import StatusCog
from autobot_report.cogs.summarize import SummarizeCog
from autobot_report.cogs.weather import WeatherCog


@pytest.mark.parametrize(
    "cog_class",
    [WeatherCog, CryptoCog, NewsCog, SummarizeCog, StatusCog, ScheduleCog],
)
def test_cog_init(cog_class):
    bot = MagicMock()
    cog = cog_class(bot)
    assert cog.bot is bot
