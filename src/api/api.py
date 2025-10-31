from collections import defaultdict

from fastapi import FastAPI, HTTPException, Query, BackgroundTasks
from typing import List, Optional

from starlette.middleware.cors import CORSMiddleware

from src.db import ShopRepository
from src.shop_query import ShopQuery

app = FastAPI(title="Shop API", description="Shop / Item 情報取得API", version="1.2")
# --- ✅ CORS設定ここから ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8001",  # HTMLサーバ
        "http://127.0.0.1:8001",  # 念のため
        "*"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

repo = ShopRepository()   # 書き込み／従来機能
query = ShopQuery()       # 読み取り専用検索

# =========================================================
# 🆕 柔軟検索API（ShopQuery利用）
# =========================================================
@app.get("/items/search")
def search_items_grouped(
    tag: Optional[List[str]] = Query(None, description="タグ検索。複数指定可"),
    shop_name: Optional[str] = Query(None, description="ショップ名（部分一致）"),
    file_name: Optional[str] = Query(None, description="ファイル名（部分一致）"),
    downloaded: Optional[bool] = Query(None, description="ダウンロード状態 true/false"),
):
    """
    🆕 グループ化検索API：
    同じ item.name をまとめて variants 配列で返却する。
    例:
        /items/search?tag=zip&shop_name=素材屋
    """
    params = {
        "tag": tag,
        "shop_name": shop_name,
        "file_name": file_name,
        "downloaded": downloaded,
    }

    items = query.search(params)

    if not items:
        return {"message": "該当するアイテムが見つかりませんでした"}

    # 🔸 item.name でグルーピング
    grouped = defaultdict(list)
    for i in items:
        grouped[i.name].append(i)

    # 🔸 代表データを元に変換
    results = []
    for name, group in grouped.items():
        representative = group[0]
        variants = [
            {
                "file_name": x.file_name,
                "download_link": x.download_link,
                "downloaded": x.downloaded,
            }
            for x in group
        ]
        results.append({
            "name": name,
            "tags": representative.tags,
            "image": representative.image,
            "item_link": representative.item_link,
            "variants": variants
        })

    return results

# =========================================================
# 🆕 新規追加: shop_idでアイテムを取得
# =========================================================
@app.get("/shops/{shop_id}/items")
def get_items_by_shop_id(shop_id: int):
    """
    特定の shop_id に紐づくアイテム一覧を取得するAPI。
    例:
        /shops/1/items
    """
    shop = repo.get(shop_id)
    if not shop:
        raise HTTPException(status_code=404, detail=f"shop_id={shop_id} は存在しません。")

    if not shop.items:
        return {"message": f"shop_id={shop_id} に関連するアイテムは存在しません。"}

    return {
        "shop": {
            "id": shop_id,
            "name": shop.name,
            "category": shop.category,
        },
        "items": [
            {
                "name": i.name,
                "link": i.link,
                "tags": i.tags,
                "file_name": i.file_name,
                "download_link": i.download_link,
                "image": i.image,
                "item_link": i.item_link,
                "downloaded": i.downloaded,
            }
            for i in shop.items
        ],
    }

# =========================================================
# 🆕 ショップ一覧取得API（読み取り専用）
# =========================================================
@app.get("/shops")
def list_shops(
    name: Optional[str] = Query(None, description="ショップ名（部分一致）"),
    category: Optional[str] = Query(None, description="カテゴリー文字列（部分一致）")
):
    """
    ショップ一覧を取得するAPI。
    例:
        /shops
        /shops?name=テスト
        /shops?category=illustration
    """
    params = {
        "name": name,
        "category": category,
    }

    shops = query.list_shops(params)

    if not shops:
        return {"message": "該当するショップが見つかりませんでした"}

    return [
        {
            "id": s["id"],
            "name": s["name"],
            "category": s["category"],
            "created_at": s["created_at"],
            "updated_at": s["updated_at"],
        }
        for s in shops
    ]


def test():
    print("test")
# =========================================================
# リスト更新タスク
# =========================================================
@app.get("/list_update")
def list_update(background_tasks: BackgroundTasks):
    background_tasks.add_task(test)
    # background_tasks.add_task(update)
    return {"message": "update task started"}
