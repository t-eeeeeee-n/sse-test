#!/usr/bin/env python3
"""
SSEクライアントのサンプルスクリプト
SSEイベントへの接続とリスニング方法を実演
"""
import asyncio
import httpx
import json
import sys
from datetime import datetime


async def listen_to_events(endpoint: str = "http://localhost:8000/events"):
    """
    SSEエンドポイントに接続し、到着したイベントを表示

    Args:
        endpoint: SSEエンドポイントのURL
    """
    print(f"{endpoint} に接続中...")
    print("停止するには Ctrl+C を押してください\n")

    try:
        async with httpx.AsyncClient() as client:
            async with client.stream("GET", endpoint, timeout=None) as response:
                if response.status_code != 200:
                    print(f"エラー: サーバーが {response.status_code} を返しました")
                    return

                print(f"接続しました！イベントをリスニング中...\n")
                print(f"ヘッダー: {dict(response.headers)}\n")
                print("-" * 60)

                current_event = {}
                async for line in response.aiter_lines():
                    line = line.strip()

                    if not line:
                        # 空行 = イベントの終わり
                        if current_event:
                            print_event(current_event)
                            current_event = {}
                        continue

                    if line.startswith(":"):
                        # コメント
                        print(f"コメント: {line[1:].strip()}")
                        continue

                    if ":" in line:
                        field, _, value = line.partition(":")
                        value = value.lstrip()

                        if field == "data":
                            # JSONの解析を試みる
                            try:
                                current_event["data"] = json.loads(value)
                            except json.JSONDecodeError:
                                current_event["data"] = value
                        else:
                            current_event[field] = value

    except KeyboardInterrupt:
        print("\n\nユーザーによって切断されました")
    except httpx.ConnectError:
        print(f"\nエラー: {endpoint} に接続できませんでした")
        print("サーバーが起動していることを確認してください: uvicorn server.main:app --reload")
    except Exception as e:
        print(f"\nエラー: {e}")


def print_event(event: dict):
    """SSEイベントを見やすく表示"""
    timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]

    print(f"[{timestamp}] イベント受信:")

    if "id" in event:
        print(f"  ID: {event['id']}")
    if "event" in event:
        print(f"  タイプ: {event['event']}")
    if "retry" in event:
        print(f"  リトライ: {event['retry']}ms")
    if "data" in event:
        data = event["data"]
        if isinstance(data, dict):
            print(f"  データ:")
            for key, value in data.items():
                print(f"    {key}: {value}")
        else:
            print(f"  データ: {data}")

    print("-" * 60)


async def trigger_event(data: dict = None):
    """
    サーバー上でイベントをトリガー

    Args:
        data: イベントペイロード
    """
    url = "http://localhost:8000/trigger"

    if data is None:
        data = {"action": "test", "timestamp": datetime.now().isoformat()}

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=data)
            response.raise_for_status()
            result = response.json()
            print(f"イベントをトリガーしました: {result}")
            return result
    except Exception as e:
        print(f"イベントトリガー中にエラー: {e}")


async def main():
    """メインエントリーポイント"""
    if len(sys.argv) > 1:
        command = sys.argv[1]

        if command == "trigger":
            # トリガーモード
            data = {"message": "手動トリガー", "source": "client_example"}
            await trigger_event(data)
        elif command == "custom":
            # カスタムイベントをリスニング
            await listen_to_events("http://localhost:8000/events/custom")
        elif command == "triggered":
            # トリガー型イベントをリスニング
            await listen_to_events("http://localhost:8000/events/triggered")
        else:
            print(f"不明なコマンド: {command}")
            print("使用方法: python client_example.py [trigger|custom|triggered]")
    else:
        # デフォルト: 基本イベントをリスニング
        await listen_to_events()


if __name__ == "__main__":
    asyncio.run(main())
