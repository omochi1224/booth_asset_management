import re
import pandas as pd
from fugashi import Tagger
import unicodedata
from src.db import ShopRepository

# ======== 新規追加ライブラリ ========
from sentence_transformers import SentenceTransformer
from sklearn.cluster import KMeans
from collections import defaultdict

# ======== データ取得 ========
repo = ShopRepository()
products = repo.get_all_item_name()

df = pd.DataFrame(products, columns=["product_name"])

tagger = Tagger()

def extract_tags(text):
    tags = set()

    # --- (1) 日本語名詞抽出 ---
    for word in tagger(text):
        if word.pos and word.pos[0] == "名詞":
            tags.add(word.surface)

    # --- (2) 英数字タグ抽出（絵文字なし）---
    english_words = re.findall(r"[A-Za-z0-9@#\-\+\*'\.]+", text)

    # --- (3) 日本語補強（形態素で取り切れない単語）---
    japanese_words = re.findall(r"[ぁ-んァ-ン一-龥々ー]+", text)

    # --- (4) 統合・正規化・ノイズ除去 ---
    for word in english_words + japanese_words:
        tags.add(word)

    normalized = {
        unicodedata.normalize("NFKC", t).lower().strip()
        for t in tags
        if len(t.strip()) >= 2
    }

    return list(sorted(normalized))

# ======== DataFrame処理 ========
df["tags"] = df["product_name"].apply(extract_tags)

# ======== 表示設定 ========
pd.set_option("display.max_rows", None)
pd.set_option("display.max_colwidth", None)
pd.set_option("display.width", 0)

# ======== 結果出力 ========
print(df.head(1000))

# ======== 全タグ一覧を収集・表示 ========
all_tags = sorted({tag for tags in df["tags"] for tag in tags})
print("\n==== 収集された全タグ一覧 ====")
print(all_tags)
print(f"\nタグ総数: {len(all_tags)} 個")

# ================================================================
# 💡 ここから追加部分：意味が近いタグを統合（ローカル推論クラスタリング）
# ================================================================

print("\n==== 類似タグ統合を開始 ====")

# (1) sentence-transformersでタグをベクトル化
model = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")
embeddings = model.encode(all_tags)

# (2) クラスタリング実行
#   → タグ数が多い場合は自動でクラスタ数を設定することも可能
num_clusters = min(100, len(all_tags) // 5 or 2)
kmeans = KMeans(n_clusters=num_clusters, random_state=42, n_init="auto")
labels = kmeans.fit_predict(embeddings)

# (3) 各クラスタをまとめる
clusters = defaultdict(list)
for tag, label in zip(all_tags, labels):
    clusters[label].append(tag)

# (4) 各クラスタの代表タグ（最短文字列）を選出
representatives = {}
for label, words in clusters.items():
    rep = min(words, key=len)
    representatives[label] = rep

# (5) 統合マップ作成
merge_map = {}
for label, words in clusters.items():
    for w in words:
        merge_map[w] = representatives[label]

# (6) DataFrameに統合後タグを再反映
df["merged_tags"] = df["tags"].apply(lambda taglist: sorted({merge_map.get(t, t) for t in taglist}))

# (7) 統合結果表示
merged_all_tags = sorted(set(merge_map.values()))
print("\n==== 統合後タグ一覧 ====")
print(merged_all_tags)
print(f"\n統合前: {len(all_tags)} 個 → 統合後: {len(merged_all_tags)} 個")

# (8) クラスタごとの詳細を表示（確認用）
print("\n==== 類似タグクラスタ ====")
for rep, group in zip(representatives.values(), clusters.values()):
    if len(group) > 1:
        print(f"{rep} ← {group}")
