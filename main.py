import argparse
from src.download import run_download
from src.util import main, COOKIE_FILE


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='BOOTH downloader CLI')

    parser.add_argument(
        '--url',
        type=str,
        default='https://accounts.booth.pm/library',
        help='対象URL（デフォルト: BOOTHライブラリ）'
    )
    parser.add_argument(
        '--cookie',
        type=str,
        default=COOKIE_FILE,
        help='Cookieファイルのパス（デフォルト: COOKIE_FILE）'
    )

    # 処理の選択肢
    parser.add_argument(
        '--list_update',
        action='store_true',
        help='リストの更新処理を行います（main() を実行）'
    )
    parser.add_argument(
        '--dl',
        action='store_true',
        help='ダウンロード処理を行います（run_download() を実行）'
    )

    args = parser.parse_args()

    # ---- オプション実行ロジック ----
    if args.list_update:
        print('📋 リスト更新処理を実行中...')
        main(args.url, args.cookie)

    if args.dl:
        print('⬇️ ダウンロード処理を実行中...')
        run_download()

    # どちらも指定されていない場合はヘルプを表示
    if not args.list_update and not args.dl:
        parser.print_help()
