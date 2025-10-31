#!/usr/bin/env bash

# カレントディレクトリをスクリプトのある場所に固定
cd "$(dirname "$0")"

# -----------------------------
# 🐍 仮想環境チェック＆作成
# -----------------------------
if [ ! -d "venv" ]; then
  echo "🔹 Virtual environment not found. Creating 'venv'..."
  python3 -m venv venv
  echo "✅ Virtual environment created."
fi

# 仮想環境を有効化
source venv/bin/activate

# -----------------------------
# 📦 必要パッケージのインストール
# -----------------------------
echo "🔹 Installing required packages..."
pip install --upgrade pip
pip install -r requirements.txt
echo "✅ Packages installed."

# -----------------------------
# 🌐 現在のローカルIPアドレスを取得
# -----------------------------
LOCAL_IP=$(hostname -I | awk '{print $1}')

# -----------------------------
# 🚀 サーバ起動処理
# -----------------------------
echo "🔹 Starting API server on port 8000 (external access enabled)..."
uvicorn src.api.api:app --host 0.0.0.0 --port 8000 --reload &

API_PID=$!

echo "🔹 Starting static HTML server on port 8001 (external access enabled)..."
cd src/api/ || exit 1
python3 -m http.server 8001 --bind 0.0.0.0 &

HTML_PID=$!

# -----------------------------
# 📋 起動状態表示
# -----------------------------
echo "✅ Servers are running!"
echo "   ➤ API (local):   http://localhost:8000"
echo "   ➤ API (external): http://${LOCAL_IP}:8000"
echo "   ➤ HTML (local):   http://localhost:8001"
echo "   ➤ HTML (external): http://${LOCAL_IP}:8001"

# Ctrl+Cで両方を停止
trap "echo '🛑 Stopping servers...'; kill $API_PID $HTML_PID; deactivate; exit 0" SIGINT

wait
