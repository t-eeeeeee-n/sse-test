# SSE テストプロジェクト

FastAPIを使用したServer-Sent Events (SSE)の実装とテスト

## セットアップ

```bash
# 仮想環境の作成
python -m venv venv

# 仮想環境の有効化
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# 依存関係のインストール
pip install -r requirements.txt
```

## サーバーの起動

```bash
uvicorn server.main:app --reload
```

サーバーは `http://localhost:8000` で起動します

## Webフロントエンドの使用

ブラウザで `http://localhost:8000` を開くと、インタラクティブなSSEテストフロントエンドが表示されます。

### フロントエンドの機能

- **3つのタブ**: 基本イベント、カスタムイベント、トリガー型イベント
- **リアルタイムイベント表示**: イベントログをリアルタイムで表示
- **統計ダッシュボード**: 各イベントタイプの受信カウント
- **接続管理**: 接続/切断ボタンで簡単に制御
- **イベント送信**: トリガータブからカスタムJSONペイロードを送信
- **モダンUI**: レスポンシブデザインで見やすい画面構成

## テストの実行

```bash
pytest tests/ -v
```

## APIエンドポイント

- `GET /` - Webフロントエンドへリダイレクト
- `GET /static/index.html` - SSEテストフロントエンド
- `GET /api/info` - サーバー情報
- `GET /health` - ヘルスチェック
- `GET /events` - 基本的なSSEイベントストリーム（タイムスタンプ付き）
- `GET /events/custom` - カスタムイベントタイプ（heartbeat、update、notification）
- `GET /events/triggered` - トリガー型イベントストリーム
- `POST /trigger` - イベントをトリガーする

## サンプルクライアントの使用

```bash
# 基本的なイベントストリームに接続
python client_example.py

# カスタムイベントに接続
python client_example.py custom

# トリガー型イベントに接続（別のターミナルで /trigger を実行）
python client_example.py triggered

# イベントを手動でトリガー
python client_example.py trigger
```

## プロジェクト構成

```
sse-test/
├── server/
│   ├── __init__.py
│   └── main.py              # FastAPI SSEサーバー
├── static/
│   └── index.html           # Webフロントエンド
├── tests/
│   ├── __init__.py
│   ├── test_server.py       # サーバー側テスト
│   └── test_client.py       # クライアント統合テスト
├── client_example.py        # サンプルクライアント
├── requirements.txt         # 依存関係
├── pytest.ini              # pytest設定
├── CLAUDE.md               # 開発ガイド
└── README.md               # このファイル
```

## テストについて

### サーバーテスト (`tests/test_server.py`)
- 基本エンドポイントのテスト
- SSEヘッダーの検証
- イベントフォーマットの確認
- トリガーイベントのテスト
- 接続管理と複数接続のテスト

### クライアント統合テスト (`tests/test_client.py`)
- SSE接続のテスト
- イベントデータ構造の検証
- カウンターの連続性確認
- カスタムイベントタイプのテスト
- エラーハンドリングと再接続のテスト
- 並行接続のテスト

## SSEの特徴

- **一方向通信**: サーバーからクライアントへのリアルタイム配信
- **HTTP標準**: 特別なプロトコル不要、標準HTTPで動作
- **自動再接続**: 接続が切れた場合、自動的に再接続
- **イベントID**: イベントの追跡と再接続時の復帰に使用
- **カスタムイベント**: 異なるイベントタイプの定義が可能

## 使用技術

- **FastAPI**: 高速でモダンなPython Webフレームワーク
- **sse-starlette**: SSEサポートライブラリ
- **pytest**: テストフレームワーク
- **httpx**: 非同期HTTPクライアント（テスト用）

## 次のステップ

1. 認証機能の追加
2. イベントフィルタリング
3. クライアント別のイベント配信
4. パフォーマンステスト（多数の接続）
5. WebSocketとの比較実装
