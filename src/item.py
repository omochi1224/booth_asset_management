from dataclasses import dataclass, replace
from typing import List


@dataclass(frozen=True)
class Item:
    name: str
    link: str
    tags: List[str]
    file_name: str
    download_link: str
    item_link: str
    image: str
    downloaded: bool = False
    fail_downloaded: bool = False


    def change_tags(self, tags: List[str]) -> "Item":
        """タグを変更した新しい Item を返す"""
        return replace(self, tags=tags)

    def change_downloaded(self) -> "Item":
        """ダウンロード済みの新しい Item を返す"""
        return replace(self, downloaded=True)

    def change_failed(self) -> "Item":
        return replace(self, fail_downloaded=True)