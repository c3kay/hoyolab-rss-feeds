from datetime import datetime
from enum import Enum, IntEnum, unique
from pathlib import Path
from typing import Self

from pydantic import BaseModel, ConfigDict, HttpUrl

# --- ENUMS ---


@unique
class FeedItemCategory(IntEnum):
    NOTICES = 1
    EVENTS = 2
    INFO = 3

    @classmethod
    def from_str(cls, category_str: str) -> Self:
        try:
            return cls[category_str.upper()]
        except KeyError as err:
            raise ValueError(f'Unknown category "{category_str}"!') from err


@unique
class Game(IntEnum):
    # 3 = unused, 5 = hoyolab, 7 = unused
    HONKAI = 1
    GENSHIN = 2
    THEMIS = 4
    STARRAIL = 6
    ZENLESS = 8
    NEXUS = 9
    PLANET = 10

    @classmethod
    def from_str(cls, game_str: str) -> Self:
        try:
            return cls[game_str.upper()]
        except KeyError as err:
            raise ValueError(f'Unknown game "{game_str}"!') from err


@unique
class FeedType(str, Enum):
    JSON = "json"
    ATOM = "atom"

    def __str__(self) -> str:  # pragma: no cover
        return self.value


@unique
class Language(str, Enum):
    GERMAN = "de-de"
    ENGLISH = "en-us"
    SPANISH = "es-es"
    FRENCH = "fr-fr"
    INDONESIAN = "id-id"
    ITALIAN = "it-it"
    JAPANESE = "ja-jp"
    KOREAN = "ko-kr"
    PORTUGUESE = "pt-pt"
    RUSSIAN = "ru-ru"
    THAI = "th-th"
    TURKISH = "tr-tr"
    VIETNAMESE = "vi-vn"
    CHINESE_CN = "zh-cn"
    CHINESE_TW = "zh-tw"

    def __str__(self) -> str:  # pragma: no cover
        return self.value


# --- PYDANTIC MODELS ---


class MyBaseModel(BaseModel):
    # https://pydantic.dev/docs/validation/latest/api/pydantic/config/#pydantic.config.ConfigDict
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
        str_min_length=1,
    )


class FeedMeta(MyBaseModel):
    game: Game
    category_size: int = 5
    categories: list[FeedItemCategory] = [c for c in FeedItemCategory]
    language: Language = Language.ENGLISH
    title: str | None = None
    icon: HttpUrl | None = None


class FeedItem(MyBaseModel):
    id: int
    title: str
    author: str
    content: str
    category: FeedItemCategory
    published: datetime
    updated: datetime | None = None
    image: HttpUrl | None = None
    summary: str | None = None


class FeedItemMeta(MyBaseModel):
    id: int
    last_modified: datetime


class FeedFileConfig(MyBaseModel):
    feed_type: FeedType
    path: Path


class FeedFileWriterConfig(FeedFileConfig):
    url: HttpUrl | None = None


class FeedConfig(MyBaseModel):
    feed_meta: FeedMeta
    writer_configs: list[FeedFileWriterConfig]
    loader_config: FeedFileConfig | None = None
