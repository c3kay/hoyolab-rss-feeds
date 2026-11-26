import json
from abc import ABCMeta, abstractmethod
from collections.abc import Iterable
from datetime import datetime
from typing import Any
from xml.etree import ElementTree

import aiofiles
import pydantic

from .errors import FeedFormatError, FeedIOError
from .models import FeedFileConfig, FeedItem, FeedItemCategory, FeedType
from .writers import AbstractFeedFileWriter, JSONFeedFileWriter


class AbstractFeedFileLoader(metaclass=ABCMeta):
    """ABC for feed file loading functionality."""

    def __init__(self, config: FeedFileConfig) -> None:
        self._config = config

    @property
    def config(self) -> FeedFileConfig:
        """Returns the config of the feed loader."""
        return self._config

    @abstractmethod
    async def get_feed_items(self) -> list[FeedItem]:
        """Get the items of the feed or an empty list if they do not exist."""


class FeedFileLoaderFactory:
    """Factory for creating specific feed loaders."""

    def __init__(self) -> None:
        self._loaders = {
            FeedType.JSON: JSONFeedFileLoader,
            FeedType.ATOM: AtomFeedFileLoader,
        }

    @property
    def feed_types(self) -> set[FeedType]:
        """Set of feed types for which writers are registered."""
        return set(self._loaders.keys())

    def create_loader(self, config: FeedFileConfig) -> AbstractFeedFileLoader:
        """Create feed loader for the specified feed type."""
        return self._loaders[config.feed_type](config)

    def create_any_loader(
        self, writers: Iterable[AbstractFeedFileWriter]
    ) -> AbstractFeedFileLoader:
        """Create a suitable loader from given writers."""

        # prefer json loader if available
        for writer in writers:
            if isinstance(writer, JSONFeedFileWriter):
                json_config = FeedFileConfig.model_validate(writer.config)
                return self.create_loader(json_config)

        for writer in writers:
            if writer.config.feed_type in self._loaders:
                loader_config = FeedFileConfig.model_validate(writer.config)
                return self.create_loader(loader_config)

        raise ValueError("Could not create loader from given writers!")


class JSONFeedFileLoader(AbstractFeedFileLoader):
    """Load feed from JSON-Feed format (https://www.jsonfeed.org/version/1.1/)."""

    async def get_feed_items(self) -> list[FeedItem]:
        """Returns feed items of JSON-Feed if feed exists."""

        if not self.config.path.exists():
            return []

        feed_items = []
        feed = await self._load_from_file()

        try:
            for item in feed["items"]:
                category = FeedItemCategory.from_str(item["tags"][0])

                item_dict = {
                    "id": item["id"],
                    "title": item["title"],
                    "author": item["authors"][0]["name"],
                    "content": item["content_html"],
                    "category": category,
                    "published": item["date_published"],
                }

                if "summary" in item:
                    item_dict["summary"] = item["summary"]

                if "date_modified" in item:
                    item_dict["updated"] = item["date_modified"]

                if "image" in item:
                    item_dict["image"] = item["image"]

                feed_items.append(FeedItem.model_validate(item_dict))
        except pydantic.ValidationError as err:
            raise FeedFormatError("Invalid format of JSON-Feed items!") from err
        except KeyError as err:
            raise FeedFormatError("Could not find required key in JSON feed!") from err
        except ValueError as err:
            raise FeedFormatError("Could not load JSON feed items!") from err

        return feed_items

    async def _load_from_file(self) -> dict[str, Any]:
        """Load JSON-Feed from file."""

        try:
            async with aiofiles.open(self.config.path, "r") as fd:
                feed_json = await fd.read()

            feed: dict[str, Any] = json.loads(feed_json)
        except OSError as err:
            raise FeedIOError(
                f'Could not read JSON file from "{self.config.path}"!'
            ) from err
        except json.JSONDecodeError as err:
            raise FeedFormatError("Could not decode JSON file!") from err

        return feed


class AtomFeedFileLoader(AbstractFeedFileLoader):
    """Load feed from Atom format (https://validator.w3.org/feed/docs/atom.html)."""

    async def get_feed_items(self) -> list[FeedItem]:
        """Returns feed items of Atom feed if feed exists."""

        if not self.config.path.exists():
            return []

        feed_items = []
        root = await self._load_from_file()

        for entry in root.findall("entry"):
            id_str = entry.findtext("id")
            item_id = id_str.rpartition(":")[2] if id_str is not None else None

            category_node = entry.find("category")
            try:
                category = (
                    FeedItemCategory.from_str(category_node.get("term", default=""))
                    if category_node is not None
                    else None
                )
            except ValueError as err:
                raise FeedFormatError("Could not load Atom feed entries!") from err

            published_str = entry.findtext("published")
            published = (
                datetime.fromisoformat(published_str)
                if published_str is not None
                else None
            )

            updated_str = entry.findtext("updated")
            updated = (
                datetime.fromisoformat(updated_str) if updated_str is not None else None
            )

            item_dict = {
                "id": item_id,
                "title": entry.findtext("title"),
                "author": entry.findtext("author/name"),
                "content": entry.findtext("content"),
                "summary": entry.findtext("summary"),
                "category": category,
                "published": published,
                "updated": updated,
            }

            try:
                feed_items.append(FeedItem.model_validate(item_dict))
            except pydantic.ValidationError as err:
                raise FeedFormatError("Invalid format of Atom feed items!") from err

        return feed_items

    async def _load_from_file(self) -> ElementTree.Element:
        """Load Atom feed from file."""

        try:
            async with aiofiles.open(self.config.path, "r") as fd:
                feed_str = await fd.read()

            # removing default namespace declaration from XML because it simplifies parsing
            feed_str = feed_str.replace(' xmlns="http://www.w3.org/2005/Atom"', "", 1)

            root = ElementTree.fromstring(feed_str)
        except OSError as err:
            raise FeedIOError(
                f'Could not read Atom file from "{self.config.path}"!'
            ) from err
        except ElementTree.ParseError as err:
            raise FeedFormatError("Could not parse Atom file!") from err

        return root
