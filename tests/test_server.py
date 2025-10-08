"""
SSEエンドポイントのサーバーサイドテスト
非ストリーミングエンドポイントのみをテスト

注意: SSEストリーミングエンドポイントのテストは、TestClientでは
適切にテストできないため、tests/test_client.py の統合テストで実施します。
ここでは基本的なHTTPエンドポイントのみをテストします。
"""
import pytest
import json
from fastapi.testclient import TestClient
from server.main import app

client = TestClient(app)


class TestBasicEndpoints:
    """基本的なサーバーエンドポイントのテスト"""

    def test_root_endpoint(self):
        """サーバー情報エンドポイントのテスト"""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["service"] == "SSE Test Server"
        assert "endpoints" in data

    def test_health_endpoint(self):
        """ヘルスチェックエンドポイントのテスト"""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data


class TestTriggeredEvents:
    """イベントトリガー機能のテスト"""

    def test_trigger_endpoint(self):
        """POST /trigger エンドポイントのテスト"""
        payload = {"action": "test", "value": 123}
        response = client.post("/trigger", json=payload)

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "triggered"
        assert "event" in data
        assert data["event"]["payload"] == payload

    def test_trigger_empty_payload(self):
        """ペイロードなしのトリガーをテスト"""
        response = client.post("/trigger")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "triggered"

    def test_trigger_multiple_times(self):
        """複数回トリガーできることをテスト"""
        for i in range(3):
            payload = {"iteration": i}
            response = client.post("/trigger", json=payload)
            assert response.status_code == 200
            data = response.json()
            assert data["event"]["payload"]["iteration"] == i


class TestAPIDocumentation:
    """API情報のテスト"""

    def test_root_contains_all_endpoints(self):
        """ルートエンドポイントがすべてのエンドポイント情報を含むことをテスト"""
        response = client.get("/")
        data = response.json()
        endpoints = data["endpoints"]

        # 主要なエンドポイントが記載されているか確認
        assert "/events" in endpoints
        assert "/events/custom" in endpoints
        assert "/events/triggered" in endpoints
        assert "/trigger" in endpoints


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
