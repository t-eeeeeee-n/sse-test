"""
SSEのクライアントサイド統合テスト
クライアント視点からのイベント解析、再接続、エラー処理をテスト
"""
import pytest
import asyncio
import json
from typing import List, Dict
import httpx
from contextlib import asynccontextmanager


class SSEClient:
    """テスト用のシンプルなSSEクライアント"""

    def __init__(self, url: str):
        self.url = url
        self.events: List[Dict] = []
        self.errors: List[Exception] = []
        self.is_connected = False

    async def connect(self, timeout: float = 5.0):
        """SSEエンドポイントに接続してイベントを収集"""
        try:
            async with httpx.AsyncClient() as client:
                self.is_connected = True
                async with client.stream("GET", self.url, timeout=timeout) as response:
                    response.raise_for_status()

                    current_event = {}
                    async for line in response.aiter_lines():
                        line = line.strip()

                        if not line:
                            # 空行はイベントの終わりを意味する
                            if current_event:
                                self.events.append(current_event)
                                current_event = {}
                            continue

                        if line.startswith(":"):
                            # コメント行、スキップ
                            continue

                        if ":" in line:
                            field, _, value = line.partition(":")
                            value = value.lstrip()

                            if field == "data":
                                # JSONデータの解析を試みる
                                try:
                                    current_event["data"] = json.loads(value)
                                except json.JSONDecodeError:
                                    current_event["data"] = value
                            else:
                                current_event[field] = value

        except asyncio.TimeoutError:
            pass
        except Exception as e:
            self.errors.append(e)
        finally:
            self.is_connected = False

    def get_events(self) -> List[Dict]:
        """収集したすべてのイベントを取得"""
        return self.events

    def get_event_count(self) -> int:
        """受信したイベント数を取得"""
        return len(self.events)

    def has_errors(self) -> bool:
        """エラーが発生したかチェック"""
        return len(self.errors) > 0


@pytest.fixture
def base_url():
    """テストサーバーのベースURL"""
    return "http://localhost:8000"


class TestSSEClientConnection:
    """SSEエンドポイントへのクライアント接続のテスト"""

    @pytest.mark.asyncio
    async def test_connect_to_events_endpoint(self, base_url):
        """/events への基本的な接続をテスト"""
        client = SSEClient(f"{base_url}/events")

        # 3秒間接続してイベントを収集
        await client.connect(timeout=3.0)

        # 複数のイベントを受信しているはず
        assert client.get_event_count() > 0
        # エラーがないはず
        assert not client.has_errors()

    @pytest.mark.asyncio
    async def test_events_have_required_fields(self, base_url):
        """イベントが必須のSSEフィールドを含むことをテスト"""
        client = SSEClient(f"{base_url}/events")
        await client.connect(timeout=2.0)

        events = client.get_events()
        assert len(events) > 0

        for event in events:
            # 各イベントはidを持つはず
            assert "id" in event
            # 各イベントはdataを持つはず
            assert "data" in event

    @pytest.mark.asyncio
    async def test_event_data_structure(self, base_url):
        """イベントデータが期待される構造を持つことをテスト"""
        client = SSEClient(f"{base_url}/events")
        await client.connect(timeout=2.0)

        events = client.get_events()
        assert len(events) > 0

        for event in events:
            data = event["data"]
            # データは辞書（JSON）として解析されるはず
            assert isinstance(data, dict)
            # タイムスタンプを含むはず
            assert "timestamp" in data
            # カウンターを含むはず
            assert "counter" in data
            # カウンターは整数であるべき
            assert isinstance(data["counter"], int)

    @pytest.mark.asyncio
    async def test_event_counter_increments(self, base_url):
        """イベントカウンターが連続して増加することをテスト"""
        client = SSEClient(f"{base_url}/events")
        await client.connect(timeout=3.0)

        events = client.get_events()
        assert len(events) >= 2

        counters = [event["data"]["counter"] for event in events]

        # カウンターは連続しているはず
        for i in range(1, len(counters)):
            assert counters[i] == counters[i - 1] + 1


class TestCustomEventTypes:
    """カスタムイベントタイプの処理をテスト"""

    @pytest.mark.asyncio
    async def test_custom_event_types(self, base_url):
        """カスタムイベントが異なるイベントタイプを持つことをテスト"""
        client = SSEClient(f"{base_url}/events/custom")
        await client.connect(timeout=5.0)

        events = client.get_events()
        assert len(events) > 0

        # 'event'フィールドを持つイベントがあるはず
        event_types = [e.get("event") for e in events if "event" in e]
        assert len(event_types) > 0

        # 異なるイベントタイプがあるはず
        unique_types = set(event_types)
        assert len(unique_types) > 1

    @pytest.mark.asyncio
    async def test_custom_event_retry_field(self, base_url):
        """カスタムイベントがretryフィールドを含むことをテスト"""
        client = SSEClient(f"{base_url}/events/custom")
        await client.connect(timeout=3.0)

        events = client.get_events()
        assert len(events) > 0

        # 少なくとも1つのイベントがretryフィールドを持つはず
        retry_values = [e.get("retry") for e in events if "retry" in e]
        assert len(retry_values) > 0
        assert retry_values[0] == "3000"


class TestTriggeredEventsIntegration:
    """クライアント視点からのトリガーイベントをテスト"""

    @pytest.mark.asyncio
    async def test_receive_triggered_event(self, base_url):
        """POST経由でトリガーされたイベントの受信をテスト"""
        client = SSEClient(f"{base_url}/events/triggered")

        # バックグラウンドでリスニング開始
        listen_task = asyncio.create_task(client.connect(timeout=5.0))

        # 接続が確立するまで少し待つ
        await asyncio.sleep(0.5)

        # イベントをトリガー
        async with httpx.AsyncClient() as http_client:
            payload = {"test": "data", "value": 42}
            response = await http_client.post(f"{base_url}/trigger", json=payload)
            assert response.status_code == 200

        # イベントが受信されるまで待つ
        await asyncio.sleep(1.0)

        # リスニングをキャンセル
        listen_task.cancel()
        try:
            await listen_task
        except asyncio.CancelledError:
            pass

        # トリガーされたイベントを受信しているはず
        events = client.get_events()
        assert len(events) > 0

        # トリガーイベントを探す
        triggered_events = [e for e in events if e.get("event") == "triggered"]
        assert len(triggered_events) > 0

        # ペイロードをチェック
        triggered_data = triggered_events[0]["data"]
        assert "payload" in triggered_data
        assert triggered_data["payload"]["test"] == "data"


class TestErrorHandling:
    """エラーシナリオと回復のテスト"""

    @pytest.mark.asyncio
    async def test_connection_to_invalid_endpoint(self):
        """存在しないエンドポイントへの接続をテスト"""
        client = SSEClient("http://localhost:8000/invalid")
        await client.connect(timeout=2.0)

        # エラーがあるはず
        assert client.has_errors()
        # イベントはないはず
        assert client.get_event_count() == 0

    @pytest.mark.asyncio
    async def test_multiple_sequential_connections(self, base_url):
        """クライアントが複数回再接続できることをテスト"""
        for i in range(3):
            client = SSEClient(f"{base_url}/events")
            await client.connect(timeout=1.0)

            # 各接続は機能するはず
            assert client.get_event_count() > 0
            assert not client.has_errors()


class TestConcurrentConnections:
    """複数の同時クライアント接続のテスト"""

    @pytest.mark.asyncio
    async def test_multiple_clients_receive_events(self, base_url):
        """複数のクライアントが同時に接続できることをテスト"""
        clients = [SSEClient(f"{base_url}/events") for _ in range(3)]

        # すべてのクライアントを同時に接続
        tasks = [asyncio.create_task(client.connect(timeout=2.0)) for client in clients]

        # すべての完了を待つ
        await asyncio.gather(*tasks, return_exceptions=True)

        # すべてのクライアントがイベントを受信しているはず
        for client in clients:
            assert client.get_event_count() > 0
            assert not client.has_errors()


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
