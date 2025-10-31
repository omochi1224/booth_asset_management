import json
import logging
from typing import List, Dict, Any
from peewee import SqliteDatabase

from src.db import ItemModel, ShopModel
from src.item import Item

logger = logging.getLogger(__name__)

# 読み取り専用DB接続
db_readonly = SqliteDatabase("file:shop.db?mode=ro", uri=True)
ShopModel._meta.database = db_readonly
ItemModel._meta.database = db_readonly
db_readonly.connect()


class ShopQuery:
    """柔軟な検索専用（部分一致対応版）"""

    @staticmethod
    def _safe_json_load(value: str):
        if not value:
            return []
        try:
            return json.loads(value)
        except Exception:
            logger.warning(f"Invalid JSON: {value}")
            return []

    @staticmethod
    def _to_item(model: ItemModel) -> Item:
        return Item(
            name=model.name,
            link=model.link,
            tags=ShopQuery._safe_json_load(model.tags),
            file_name=model.file_name,
            download_link=model.download_link,
            image=model.image,
            item_link=model.item_link,
            downloaded=model.downloaded,
        )

    def search(self, params: Dict[str, Any]) -> List[Item]:
        """
        柔軟な検索。
        - tag: JSON文字列部分一致
        - shop_name: 部分一致
        - file_name: 部分一致
        - downloaded: 完全一致
        """
        query = ItemModel.select(ItemModel, ShopModel).join(ShopModel)
        conditions = []

        # タグ
        tags = params.get("tag")
        if tags:
            if isinstance(tags, str):
                tags = [tags]
            tag_cond = None
            for t in tags:
                if not t:
                    continue
                cond = ItemModel.tags.contains(t)
                tag_cond = cond if tag_cond is None else (tag_cond | cond)
            if tag_cond is not None:
                conditions.append(tag_cond)

        # ショップ名（部分一致）
        shop_name = params.get("shop_name")
        if shop_name:
            conditions.append(ShopModel.name.contains(shop_name))

        # ファイル名（部分一致）
        file_name = params.get("file_name")
        if file_name:
            conditions.append(ItemModel.file_name.contains(file_name))

        # ダウンロード状態
        downloaded = params.get("downloaded")
        if downloaded is not None:
            if isinstance(downloaded, str):
                downloaded = downloaded.lower() in ("true", "1", "yes")
            conditions.append(ItemModel.downloaded == downloaded)

        # 条件適用
        for cond in conditions:
            query = query.where(cond)

        query = query.order_by(ItemModel.id.desc())
        results = [self._to_item(i) for i in query]

        logger.info(f"🔍 検索結果: {len(results)} 件 (条件: {params})")
        return results


    def list_shops(self, params: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        ショップ一覧取得（部分一致検索対応）
        """
        query = ShopModel.select()
        conditions = []

        # ショップ名（部分一致）
        name = params.get("name")
        if name:
            conditions.append(ShopModel.name.contains(name))

        # カテゴリ（部分一致検索）
        category = params.get("category")
        if category:
            conditions.append(ShopModel.category.contains(category))

        # 条件適用
        for cond in conditions:
            query = query.where(cond)

        query = query.order_by(ShopModel.updated_at.desc())

        results = [
            {
                "id": s.id,
                "name": s.name,
                "category": s.category,
                "created_at": s.created_at,
                "updated_at": s.updated_at,
            }
            for s in query
        ]

        logger.info(f"🏪 ショップ一覧取得: {len(results)} 件 (条件: {params})")
        return results