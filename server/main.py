"""
FastAPI SSE サーバー実装
リアルタイム更新のためのServer-Sent Eventsエンドポイントを提供
"""
import asyncio
from datetime import datetime
from typing import AsyncGenerator
from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from sse_starlette.sse import EventSourceResponse
import json
import os

app = FastAPI(title="SSE Test Server")

# 静的ファイルをマウント
static_path = os.path.join(os.path.dirname(__file__), "..", "static")
if os.path.exists(static_path):
    app.mount("/static", StaticFiles(directory=static_path), name="static")

# イベントトリガー用のキュー
event_queue = asyncio.Queue()


@app.get("/")
async def root():
    """フロントエンドページへリダイレクト"""
    return RedirectResponse(url="/static/index.html")


@app.get("/api/info")
async def api_info():
    """サーバー情報エンドポイント"""
    return {
        "service": "SSE Test Server",
        "version": "1.0.0",
        "endpoints": {
            "/events": "タイムスタンプ付き基本SSEストリーム",
            "/events/custom": "カスタムイベントタイプストリーム",
            "/events/triggered": "POST /trigger でトリガーされるイベントストリーム",
            "/trigger": "イベントをトリガーするPOSTエンドポイント"
        }
    }


@app.get("/events")
async def events(request: Request):
    """
    定期的なタイムスタンプ更新を送信する基本的なSSEエンドポイント
    接続が切れた場合、自動的に再接続される
    """
    async def event_generator() -> AsyncGenerator[dict, None]:
        try:
            counter = 0
            while True:
                # クライアントが切断されたかチェック
                if await request.is_disconnected():
                    print("クライアントが切断されました")
                    break

                counter += 1
                data = {
                    "timestamp": datetime.now().isoformat(),
                    "counter": counter,
                    "message": f"イベント {counter}"
                }

                yield {
                    "event": "message",
                    "id": str(counter),
                    "data": json.dumps(data)
                }

                await asyncio.sleep(1)

        except asyncio.CancelledError:
            print("イベントストリームがキャンセルされました")
        except Exception as e:
            print(f"イベントストリームでエラー: {e}")

    return EventSourceResponse(event_generator())


@app.get("/events/custom")
async def custom_events(request: Request):
    """
    カスタムイベントタイプを持つSSEエンドポイント
    異なるイベントタイプを実演: 'heartbeat', 'update', 'notification'
    """
    async def event_generator() -> AsyncGenerator[dict, None]:
        try:
            counter = 0
            while True:
                if await request.is_disconnected():
                    break

                counter += 1

                # カウンターに基づいて異なるイベントタイプを送信
                if counter % 5 == 0:
                    event_type = "notification"
                    data = {"type": "info", "message": "5回目ごとのイベント"}
                elif counter % 2 == 0:
                    event_type = "update"
                    data = {"value": counter, "status": "active"}
                else:
                    event_type = "heartbeat"
                    data = {"timestamp": datetime.now().isoformat()}

                yield {
                    "event": event_type,
                    "id": str(counter),
                    "retry": 3000,  # 再接続のリトライ間隔（ミリ秒）
                    "data": json.dumps(data)
                }

                await asyncio.sleep(2)

        except asyncio.CancelledError:
            print("カスタムイベントストリームがキャンセルされました")

    return EventSourceResponse(event_generator())


@app.get("/events/triggered")
async def triggered_events(request: Request):
    """
    POST /trigger 経由でトリガーされた時にイベントを送信するSSEエンドポイント
    イベント駆動型の更新テストに便利
    """
    async def event_generator() -> AsyncGenerator[dict, None]:
        try:
            event_id = 0
            while True:
                if await request.is_disconnected():
                    break

                # トリガーされたイベントを待機
                try:
                    event_data = await asyncio.wait_for(
                        event_queue.get(),
                        timeout=30.0  # 30秒ごとにキープアライブを送信
                    )
                    event_id += 1

                    yield {
                        "event": "triggered",
                        "id": str(event_id),
                        "data": json.dumps(event_data)
                    }

                except asyncio.TimeoutError:
                    # キープアライブコメントを送信
                    yield {
                        "event": "keepalive",
                        "data": json.dumps({"status": "alive"})
                    }

        except asyncio.CancelledError:
            print("トリガー型イベントストリームがキャンセルされました")

    return EventSourceResponse(event_generator())


@app.post("/trigger")
async def trigger_event(data: dict = None):
    """
    /events/triggered をリッスンしているすべてのクライアントにイベントを送信
    """
    if data is None:
        data = {}

    event_data = {
        "timestamp": datetime.now().isoformat(),
        "payload": data
    }

    await event_queue.put(event_data)

    return {
        "status": "triggered",
        "event": event_data
    }


@app.get("/health")
async def health():
    """ヘルスチェックエンドポイント"""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
