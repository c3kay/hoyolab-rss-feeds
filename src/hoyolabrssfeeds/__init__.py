"""RSS feed generator for official game news from Hoyolab."""

from . import configs, errors, feeds, hoyolab, loaders, models, writers

# quick access
from .configs import FeedConfigLoader
from .feeds import GameFeed, GameFeedCollection
from .models import Game

__all__ = [
    "FeedConfigLoader",
    "Game",
    "GameFeed",
    "GameFeedCollection",
    "configs",
    "errors",
    "feeds",
    "hoyolab",
    "loaders",
    "models",
    "writers",
]
