# Server-Sent Events (SSE) の仕組み

## 概要
Server-Sent Events (SSE) は、サーバーからクライアントへの**片方向リアルタイム通信**を実現するHTML5標準技術です。

## SSEの基本原理

### 1. プロトコルレベルの仕組み

#### HTTPヘッダー
サーバーが以下のヘッダーを返すことでSSE通信が確立されます：

```http
HTTP/1.1 200 OK
Content-Type: text/event-stream
Cache-Control: no-cache
Connection: keep-alive
```

- `Content-Type: text/event-stream` - SSEストリームであることを宣言
- `Cache-Control: no-cache` - キャッシュを無効化
- `Connection: keep-alive` - HTTP接続を維持

#### イベントフォーマット
テキストベースのプロトコルで、各フィールドは `field: value` の形式：

```
id: 1
event: message
retry: 3000
data: {"timestamp": "2025-10-08T10:30:00", "counter": 1}

id: 2
event: update
data: {"value": 2, "status": "active"}

```

**重要**: イベント間は**空行**で区切られます。

#### フィールドの意味
- `id:` - イベントID（再接続時に最後のIDを送信）
- `event:` - イベントタイプ（デフォルトは "message"）
- `retry:` - 再接続間隔（ミリ秒）
- `data:` - ペイロード（複数行可能）
- `:` - コメント（クライアントに無視される、キープアライブ用）

### 2. 接続ライフサイクル

```
[クライアント]                         [サーバー]
     |                                      |
     | GET /events                          |
     |------------------------------------->|
     |                                      | HTTP 200 + text/event-stream
     |<-------------------------------------|
     |                                      |
     | ===== 接続維持 =====                |
     |<----- event 1 -----------------------|
     |<----- event 2 -----------------------|
     |<----- event 3 -----------------------|
     |                                      |
     | (接続断)                             |
     |  X                                   |
     |                                      |
     | (自動再接続)                         |
     | GET /events                          |
     | Last-Event-ID: 3                     |
     |------------------------------------->|
     |<----- event 4 -----------------------|
```

### 3. 再接続メカニズム

**自動再接続の特徴：**
- クライアント（EventSource API）が自動で再接続
- デフォルトのリトライ間隔: 3秒
- `retry:` フィールドで変更可能
- `Last-Event-ID` ヘッダーで続きから受信

**再接続が発生するケース：**
- ネットワーク切断
- サーバーエラー（500番台）
- タイムアウト
- サーバー側の接続クローズ

**再接続しないケース：**
- クライアントが明示的にクローズ
- HTTPエラー（4xx系）

## このプロジェクトでの実装

### A. 基本ストリーム (`/events`)

**サーバー側** (`server/main.py:34-69`)
```python
async def event_generator() -> AsyncGenerator[dict, None]:
    counter = 0
    while True:
        if await request.is_disconnected():
            break

        counter += 1
        yield {
            "event": "message",
            "id": str(counter),
            "data": json.dumps({"timestamp": ..., "counter": counter})
        }

        await asyncio.sleep(1)  # 1秒間隔

return EventSourceResponse(event_generator())
```

**動作フロー：**
1. クライアントが `/events` にGETリクエスト
2. `event_generator()` が非同期ジェネレーターとして起動
3. 1秒ごとに `yield` でイベントを送信
4. クライアント切断検知で自動終了

**実際の通信例：**
```
→ GET /events HTTP/1.1
← HTTP/1.1 200 OK
← Content-Type: text/event-stream
←
← id: 1
← event: message
← data: {"timestamp": "2025-10-08T10:30:00.123", "counter": 1, "message": "イベント 1"}
←
← id: 2
← event: message
← data: {"timestamp": "2025-10-08T10:30:01.124", "counter": 2, "message": "イベント 2"}
←
```

### B. カスタムイベント (`/events/custom`)

**サーバー側** (`server/main.py:72-110`)
```python
if counter % 5 == 0:
    event_type = "notification"
elif counter % 2 == 0:
    event_type = "update"
else:
    event_type = "heartbeat"

yield {
    "event": event_type,  # イベントタイプを切り替え
    "id": str(counter),
    "retry": 3000,
    "data": json.dumps(data)
}
```

**特徴：**
- 異なる `event` タイプを送信
- クライアント側でタイプごとに処理を分岐可能
- `retry: 3000` で再接続間隔を明示的に設定

### C. トリガー型イベント (`/events/triggered`)

**サーバー側** (`server/main.py:113-171`)
```python
# グローバルキュー
event_queue = asyncio.Queue()

@app.get("/events/triggered")
async def triggered_events(request: Request):
    async def event_generator():
        while True:
            # キューからイベントを待機（タイムアウト30秒）
            event_data = await asyncio.wait_for(
                event_queue.get(),
                timeout=30.0
            )
            yield {
                "event": "triggered",
                "data": json.dumps(event_data)
            }

@app.post("/trigger")
async def trigger_event(data: dict):
    await event_queue.put(data)  # キューに投入
```

**動作フロー：**
```
[クライアントA]      [サーバー]       [クライアントB]
     |                   |                   |
     | GET /events/triggered              |
     |------------------>|                   |
     | (待機中)          |                   |
     |                   |  POST /trigger    |
     |                   |<------------------|
     |                   | event_queue.put() |
     |<-- triggered ----|                   |
     | event受信         |                   |
```

**キープアライブの実装：**
```python
try:
    event_data = await asyncio.wait_for(event_queue.get(), timeout=30.0)
    yield {"event": "triggered", "data": json.dumps(event_data)}
except asyncio.TimeoutError:
    # 30秒間イベントがない場合、キープアライブを送信
    yield {"event": "keepalive", "data": json.dumps({"status": "alive"})}
```

## クライアント実装の詳細

### Pythonクライアント (`client_example.py`)

**接続とパース処理：**
```python
async with httpx.AsyncClient() as client:
    async with client.stream("GET", endpoint, timeout=None) as response:
        current_event = {}

        async for line in response.aiter_lines():
            line = line.strip()

            if not line:
                # 空行 = イベント完了
                if current_event:
                    print_event(current_event)
                    current_event = {}
                continue

            if line.startswith(":"):
                # コメント行（無視）
                continue

            if ":" in line:
                field, _, value = line.partition(":")
                current_event[field] = value.lstrip()
```

**ポイント：**
- `timeout=None` でタイムアウトなし（長時間接続）
- 行単位でパース（`aiter_lines()`）
- 空行でイベント区切りを検知
- フィールドごとに辞書に格納

### JavaScriptクライアント（参考）

ブラウザでは `EventSource` APIを使用：

```javascript
const eventSource = new EventSource('/events/custom');

// デフォルトのメッセージハンドラー
eventSource.onmessage = (event) => {
    const data = JSON.parse(event.data);
    console.log('Message:', data);
};

// カスタムイベントハンドラー
eventSource.addEventListener('heartbeat', (event) => {
    console.log('Heartbeat:', event.data);
});

eventSource.addEventListener('update', (event) => {
    console.log('Update:', event.data);
});

// エラーハンドリング
eventSource.onerror = (error) => {
    console.error('Connection error:', error);
    // 自動で再接続を試みる
};

// 接続を閉じる
eventSource.close();
```

## WebSocketとの比較

| 特徴 | SSE | WebSocket |
|------|-----|-----------|
| 通信方向 | サーバー→クライアント（片方向） | 双方向 |
| プロトコル | HTTP | WebSocket (ws://) |
| 再接続 | 自動 | 手動実装が必要 |
| データ形式 | テキスト | テキスト/バイナリ |
| ブラウザサポート | 全モダンブラウザ | 全モダンブラウザ |
| 複雑度 | シンプル | やや複雑 |
| ユースケース | 通知、リアルタイム更新 | チャット、ゲーム |

## SSEの利点

1. **シンプル** - 標準HTTPの上に構築、特別なプロトコル不要
2. **自動再接続** - クライアントが自動でリトライ
3. **イベントID** - 切断後も続きから受信可能
4. **ファイアウォールフレンドリー** - HTTPなのでプロキシ通過しやすい
5. **サーバー負荷が低い** - 必要な時だけデータ送信

## SSEの制限

1. **片方向のみ** - クライアント→サーバーは別途HTTPリクエストが必要
2. **ブラウザの接続数制限** - 同一ドメインで最大6接続（HTTP/1.1）
3. **テキストのみ** - バイナリデータは不向き（Base64エンコードは可能）
4. **IEサポートなし** - Internet Explorerは未対応

## 実用例

### 適したユースケース
- リアルタイム通知システム
- ダッシュボードのライブ更新
- サーバーログのストリーミング
- 株価・為替のティッカー
- プログレスバーの更新
- ニュースフィード

### 不適なユースケース
- チャットアプリ（双方向通信が必要）
- オンラインゲーム（低レイテンシと双方向通信）
- ファイル転送（バイナリデータ）
- 大量の双方向メッセージング

## デバッグ方法

### ブラウザDevTools
```
Network タブ → /events → Messages
```
- 送受信されたイベントをリアルタイムで確認
- タイミングと頻度を可視化

### curlでのテスト
```bash
curl -N http://localhost:8000/events
```
- `-N` オプションでバッファリング無効化
- 生のSSEストリームを確認

### Pythonでのデバッグ
```python
# ヘッダー確認
print(f"Headers: {dict(response.headers)}")

# 生データ確認
async for line in response.aiter_lines():
    print(repr(line))  # エスケープシーケンスも表示
```

## まとめ

SSEは**サーバー主導のプッシュ通知**に特化したシンプルで堅牢な技術です：

- HTTPベースで実装が容易
- 自動再接続とイベントIDによる信頼性
- リアルタイム更新が必要だが双方向通信は不要な場合に最適
- このプロジェクトでは3種類のパターン（定期送信、カスタムイベント、トリガー型）を実装して検証

**動作確認コマンド：**
```bash
# サーバー起動
uvicorn server.main:app --reload

# 基本ストリーム
python client_example.py

# カスタムイベント
python client_example.py custom

# トリガー型（2つのターミナルで）
python client_example.py triggered
python client_example.py trigger
```
