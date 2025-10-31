from dataclasses import dataclass, replace
from typing import List

from src.item import Item


@dataclass(frozen=True)
class Shop:
    name: str
    items: List[Item]
    category: list[str]

    def with_items(self, items: List[Item]) -> "Shop":
        """商品リストを更新した新しい Shop を返す"""
        return replace(self, items=items)

    def with_category(self, category: list[str]) -> "Shop":
        """カテゴリを更新した新しい Shop を返す"""
        return replace(self, category=category)
