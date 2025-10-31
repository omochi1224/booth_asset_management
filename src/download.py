import cgi
import os
import re
import time
from sys import dont_write_bytecode
from urllib.parse import unquote, urlsplit

from src.db import ShopRepository
from src.notification import send_discord_notification
from src.util import load_cookiejar_from_netscape, session_with_cookies, get_with_cookiejar, COOKIE_FILE

def get_with_cookiejar(session, url, cookiejar, stream=False):
    r = session.get(url, cookies=cookiejar, timeout=30, stream=stream)
    print(f"✅ アクセス中URL: {url}")
    r.raise_for_status()
    return r

def _extract_filename_from_cd(cd_header):
    """Content-Disposition ヘッダからファイル名を抽出。filename* > filename の優先。"""
    if not cd_header:
        return None

    # filename*（RFC5987 形式）を先に探す
    m = re.search(r"filename\*\s*=\s*([^;]+)", cd_header, flags=re.IGNORECASE)
    if m:
        # 例: UTF-8''%e2%82%ac%20rates.txt
        val = m.group(1).strip()
        # remove possible charset'' prefix
        if "''" in val:
            parts = val.split("''", 1)
            val = parts[1]
        return unquote(val)

    # 次に filename を探す
    value, params = cgi.parse_header(cd_header)
    fname = params.get('filename')
    if fname:
        return unquote(fname)

    return None

def download_file_with_cookie(cookie_file, url, save_dir):
    """
    cookie_file: Netscape 形式の Cookie ファイルのパス
    url: ダウンロード対象の URL
    save_dir: 保存先ディレクトリ
    """
    cj = load_cookiejar_from_netscape(cookie_file)
    session = session_with_cookies(cj)
    response = get_with_cookiejar(session, url, cj, stream=True)

    # ファイル名抽出
    cd = response.headers.get('content-disposition')
    filename = _extract_filename_from_cd(cd)

    if not filename:
        # URL のパス部分から取得
        path = urlsplit(response.url).path
        basename = os.path.basename(path)
        if basename:
            filename = unquote(basename)
        else:
            # 最終フォールバックとしてタイムスタンプ付き名称
            filename = f"download_{int(time.time())}"

    # 保存先ディレクトリ確保
    os.makedirs(save_dir, exist_ok=True)
    save_path = os.path.join(save_dir, filename)

    # ファイル保存（ストリーミング）
    with open(save_path, 'wb') as f:
        for chunk in response.iter_content(chunk_size=8192):
            if chunk:
                f.write(chunk)

    print(f"💾 保存完了: {save_path}")
    return save_path


def run_download():
    send_discord_notification(message="@every ダウンロード開始")
    repo = ShopRepository()

    #未ダウンロード一覧を持ってくる
    undl_items = repo.get_undownloaded_items()
    msg = f'ダウンロード予定数は:{len(undl_items)}です。'
    send_discord_notification(message=msg)

    for item in undl_items:
        time.sleep(1)

        try:
            download_file_with_cookie(COOKIE_FILE, item.download_link, '/mnt/vrc_photo/booth/')

            item = item.change_downloaded()
            repo.change_downloaded(item)

        except Exception as e:
            send_discord_notification(exception=e)
        finally:
            time.sleep(1)


    send_discord_notification(message="@every すべてのダウンロードが完了しました!")
