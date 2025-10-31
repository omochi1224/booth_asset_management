import datetime
import json
import logging
from typing import List, Optional, Set

from peewee import SqliteDatabase, Model, AutoField, CharField, TextField, DateTimeField, ForeignKeyField, BooleanField

from src.item import Item
from src.shop import Shop

# ==========================
# Peewee ORMモデル
# ==========================
db = SqliteDatabase("shop.db")


def jst_now() -> datetime.datetime:
    # SQLiteのDATETIME('now', '+9 hours') と同じJST補正
    return datetime.datetime.utcnow()


class BaseModel(Model):
    class Meta:
        database = db


class ShopModel(BaseModel):
    id = AutoField()
    name = CharField(unique=True)
    category = TextField(null=True)
    created_at = DateTimeField(default=jst_now)
    updated_at = DateTimeField(default=jst_now)

    class Meta:
        table_name = "shop"


class ItemModel(BaseModel):
    id = AutoField()
    shop = ForeignKeyField(ShopModel, backref="items", on_delete="CASCADE")
    name = CharField()
    link = CharField(null=True)
    tags = TextField(null=True)
    file_name = CharField(null=True)
    download_link = CharField(null=True)
    image = CharField(null=True)
    item_link = CharField(null=True)
    downloaded = BooleanField(default=False)
    created_at = DateTimeField(default=jst_now)
    updated_at = DateTimeField(default=jst_now)

    class Meta:
        table_name = "item"


db.connect()
db.create_tables([ShopModel, ItemModel])


# ==========================
# Repository
# ==========================
logger = logging.getLogger(__name__)


class ShopRepository:
    """ドメインオブジェクト ↔ データベース マッピング層"""

    @staticmethod
    def _safe_json_load(value: Optional[str]) -> List:
        """安全に JSON 文字列をロードしてリストを返す"""
        if not value:
            return []
        try:
            return json.loads(value)
        except (json.JSONDecodeError, TypeError) as e:
            logger.warning(f"JSON load failed for value={value!r}: {e}")
            return []

    @staticmethod
    def _safe_json_dump(value) -> str:
        """オブジェクトを JSON 文字列に変換"""
        try:
            return json.dumps(value, ensure_ascii=False)
        except (TypeError, ValueError) as e:
            logger.warning(f"JSON dump failed for value={value!r}: {e}")
            return "[]"

    @staticmethod
    def _to_item_domain(item_model: ItemModel) -> Item:
        return Item(
            name=item_model.name,
            link=item_model.link,
            tags=ShopRepository._safe_json_load(item_model.tags),
            file_name=item_model.file_name,
            download_link=item_model.download_link,
            image=item_model.image,
            item_link=item_model.item_link,
            downloaded=item_model.downloaded,
        )

    @staticmethod
    def _to_shop_domain(shop_model: ShopModel, items: List[Item]) -> Shop:
        return Shop(
            name=shop_model.name,
            items=items,
            category=ShopRepository._safe_json_load(shop_model.category),
        )

    def insert(self, shop: Shop) -> int:
        """Shop は upsert、Item は download_link 重複を避けて追加"""
        shop_rec, created = ShopModel.get_or_create(name=shop.name)
        shop_rec.category = self._safe_json_dump(shop.category)
        shop_rec.save()

        existing_links: Set[str] = {
            row.download_link
            for row in ItemModel.select(ItemModel.download_link)
            .where(ItemModel.shop == shop_rec)
            .execute()
            if row.download_link
        }

        new_count = 0
        for item in shop.items:
            if not item.download_link:
                continue
            if item.download_link in existing_links:
                continue

            ItemModel.create(
                shop=shop_rec,
                name=item.name,
                link=item.link,
                tags=self._safe_json_dump(item.tags),
                file_name=item.file_name,
                download_link=item.download_link,
                image=item.image,
                item_link=item.item_link,
                downloaded=item.downloaded,
            )
            existing_links.add(item.download_link)
            new_count += 1

        # print(("🆕 新規" if created else "🔁 更新"), f": {shop.name}（新規アイテム {new_count}件）")
        logger.info(f"{'🆕 新規' if created else '🔁 更新'}: {shop.name}（新規アイテム {new_count}件）")
        return shop_rec.id

    def get(self, shop_id: int) -> Optional[Shop]:
        """DB のデータをドメインオブジェクトに再構築（shop_id JOIN 版）"""
        shop_model = ShopModel.get_or_none(ShopModel.id == shop_id)
        if shop_model is None:
            return None

        items_models = (
            ItemModel.select()
            .where(ItemModel.shop == shop_model)
            .order_by(ItemModel.id)
            .execute()
        )
        items = [self._to_item_domain(im) for im in items_models]

        return self._to_shop_domain(shop_model, items)

    def delete(self, shop_id: int) -> None:
        """ドメイン上の削除操作"""
        deleted_count = ShopModel.delete().where(ShopModel.id == shop_id).execute()
        if deleted_count:
            # print("🗑️ 削除しました")
            logger.info("🗑️ 削除しました: shop_id=%s", shop_id)
        else:
            # print("⚠️ 存在しません")
            logger.warning("⚠️ 存在しません: shop_id=%s", shop_id)

    def get_by_tags(self, tags: List[str]) -> List[Shop]:
        """タグを含む Shop をドメインオブジェクトに復元"""
        if not tags:
            return []

        # tags フィールドは JSON 文字列なので contains を使用
        condition = None
        for t in tags:
            cond = ItemModel.tags.contains(t)
            condition = cond if condition is None else (condition | cond)

        query = (
            ShopModel
            .select()
            .join(ItemModel)
            .where(condition)
            .distinct()
        )
        return [self._to_shop_domain(sm, [self._to_item_domain(im) for im in sm.items]) for sm in query]

    def get_undownloaded_items(self) -> List[Item]:
        """未ダウンロードの Item をすべて取得"""
        items_models = (
            ItemModel
            .select()
            .where(ItemModel.downloaded == False)
            .order_by(ItemModel.shop)
            .execute()
        )
        return [self._to_item_domain(im) for im in items_models]

    def change_downloaded(self, item: Item) -> None:
        """
        指定されたアイテム（download_link）をダウンロード済み状態に変更
        """
        updated = (
            ItemModel
            .update({ItemModel.downloaded: True})
            .where(ItemModel.download_link == item.download_link)
            .execute()
        )
        if updated:
            # print(f"✅ アイテム '{item.name}' をダウンロード済みに更新しました")
            logger.info("✅ アイテム '%s' をダウンロード済みに更新しました", item.name)
        else:
            # print(f"⚠️ アイテム '{item.name}' が見つかりませんでした")
            logger.warning("⚠️ アイテム '%s' が見つかりませんでした", item.name)

    def get_all_item_name(self) -> List[str]:
        """
        全アイテムの name を取得し、重複を削除したユニークな商品名一覧を返す
        """
        query = ItemModel.select(ItemModel.name).where(ItemModel.name.is_null(False))
        unique_names = {row.name.strip() for row in query if row.name and row.name.strip()}
        return sorted(unique_names)

    def get_all_items(self) -> List[Item]:
        """
        データベース内のすべての Item を取得して返す
        """
        items_models = ItemModel.select().order_by(ItemModel.id).execute()
        return [self._to_item_domain(im) for im in items_models]

    def change_tag(self, item: Item) -> None:
        """
        指定された Item のタグを変更する
        """
        if not item.download_link and not item.name:
            # print("⚠️ item.download_link または name が必要です")
            logger.warning("⚠️ item.download_link または name が必要です")
            return

        query = ItemModel.update({ItemModel.tags: self._safe_json_dump(item.tags)})
        if item.download_link:
            query = query.where(ItemModel.download_link == item.download_link)
        else:
            query = query.where(ItemModel.name == item.name)

        updated = query.execute()
        if updated:
            # print(f"✅ タグを更新しました: {item.name}")
            logger.info("✅ タグを更新しました: %s", item.name)
        else:
            # print(f"⚠️ 指定されたアイテムが見つかりません: {item.name}")
            logger.warning("⚠️ 指定されたアイテムが見つかりません: %s", item.name)
