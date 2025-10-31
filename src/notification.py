import traceback
import requests

def send_discord_notification(message: str|None = None, exception: Exception | None = None) -> None:
    """
    Discordに通知を送信する関数。
    通常メッセージまたは例外情報を送信できます。

    Parameters
    ----------
    message : str | None
        通知するメッセージ
    exception : Exception | None
        例外が渡された場合はスタックトレース付きで送信
    """

    webhook_url = "https://discord.com/api/webhooks/1432619917752008760/2T-7_OPMQK8c7uZFv_8Cn4S3calb90HnDU230ZW0iDoDIaKaT26diNEAmzoaAAzY9dr_"  # 実際のWebhook URLを設定

    # 例外がある場合は詳細なエラー情報を構築
    if exception is not None:
        message = (
            f"❌ **例外発生しました**\n"
            f"**エラー種別:** {type(exception).__name__}\n"
            f"**エラーメッセージ:** {exception}\n\n"
            f"```python\n{''.join(traceback.format_exception(type(exception), exception, exception.__traceback__))}\n```"
        )

    payload = {"content": message}
    headers = {"Content-Type": "application/json"}

    try:
        response = requests.post(webhook_url, json=payload, headers=headers, timeout=10)
        response.raise_for_status()
        print(f"✅ Discord通知送信成功: {message[:50]}{'...' if len(message) > 50 else ''}")
    except requests.exceptions.RequestException as e:
        print(f"❌ Discord通知送信失敗: {e}")
