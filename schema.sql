-- ===========================================
--  JST対応 Shop / Item スキーマ定義
--  (SQLite 3.x)
-- ===========================================

-- 既存テーブルを削除（安全な再作成用）
DROP TRIGGER IF EXISTS update_item_updated_at;
DROP TRIGGER IF EXISTS update_shop_updated_at;
DROP TABLE IF EXISTS item;
DROP TABLE IF EXISTS shop;

-- ===========================================
-- Shopテーブル
-- ===========================================
CREATE TABLE shop (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    category TEXT,  -- JSON形式の文字列
    created_at DATETIME DEFAULT (DATETIME('now', '+9 hours')),
    updated_at DATETIME DEFAULT (DATETIME('now', '+9 hours'))
);

-- ===========================================
-- Itemテーブル
-- ===========================================
CREATE TABLE item (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    shop_id INTEGER,  -- Shopとのリレーション
    name TEXT NOT NULL,
    link TEXT,
    tags TEXT,        -- JSON形式の文字列
    file_name TEXT,
    image TEXT,
    item_link TEXT,
    download_link TEXT,
    downloaded BOOLEAN DEFAULT 0,
    created_at DATETIME DEFAULT (DATETIME('now', '+9 hours')),
    updated_at DATETIME DEFAULT (DATETIME('now', '+9 hours')),
    FOREIGN KEY (shop_id) REFERENCES shop(id)
);

-- ===========================================
-- updated_at 自動更新トリガー（JST対応）
-- ===========================================

CREATE TRIGGER update_shop_updated_at
AFTER UPDATE ON shop
FOR EACH ROW
BEGIN
    UPDATE shop
    SET updated_at = DATETIME('now', '+9 hours')
    WHERE id = OLD.id;
END;

CREATE TRIGGER update_item_updated_at
AFTER UPDATE ON item
FOR EACH ROW
BEGIN
    UPDATE item
    SET updated_at = DATETIME('now', '+9 hours')
    WHERE id = OLD.id;
END;

-- ===========================================
-- 便利なインデックス（検索高速化）
-- ===========================================
CREATE INDEX idx_item_shop_id ON item(shop_id);
CREATE INDEX idx_shop_name ON shop(name);
