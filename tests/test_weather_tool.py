import os
import unittest
import requests
from unittest.mock import patch, Mock

from weather_tool import get_current_weather

class TestWeatherTool(unittest.TestCase):

    @patch.dict(os.environ, {"WEATHER_MODE": "live"})
    @patch("weather_tool.api_key", "test-key")
    @patch("weather_tool.requests.get")
    def test_clear_weather(self, mock_get):

        mock_response = Mock()

        mock_response.json.return_value = {
            "weather": [
                {
                    "id": 800,
                    "description": "晴天"
                }
            ]
        }

        mock_get.return_value = mock_response

        result = get_current_weather()

        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["condition"], "clear")


    @patch.dict(os.environ, {"WEATHER_MODE": "live"})
    @patch("weather_tool.api_key", "test-key")
    @patch("weather_tool.requests.get")
    def test_rain_weather(self, mock_get):

        mock_response = Mock()

        mock_response.json.return_value = {
            "weather": [
                {
                    "id": 500,
                    "description": "小雨"
                }
            ]
        }

        mock_get.return_value = mock_response

        result = get_current_weather()

        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["condition"], "rain")

    @patch.dict(os.environ, {"WEATHER_MODE": "live"})
    @patch("weather_tool.api_key", "test-key")
    @patch("weather_tool.requests.get")
    def test_cloudy_weather(self, mock_get):

        mock_response = Mock()

        mock_response.json.return_value = {
            "weather": [
                {
                    "id": 803,
                    "description": "多雲"
                }
            ]
        }

        mock_get.return_value = mock_response

        result = get_current_weather()

        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["condition"], "other")

    #測試 API 逾時
    @patch.dict(os.environ, {"WEATHER_MODE": "live"})
    @patch("weather_tool.api_key", "test-key")
    @patch("weather_tool.requests.get")
    def test_timeout(self, mock_get):

        mock_get.side_effect = requests.exceptions.Timeout

        result = get_current_weather()

        self.assertEqual(result["status"], "error")
        self.assertEqual(result["condition"], "unknown")
        self.assertEqual(result["message"], "天氣 API 查詢逾時")

    #測試 HTTP 錯誤
    @patch.dict(os.environ, {"WEATHER_MODE": "live"})
    @patch("weather_tool.api_key", "test-key")
    @patch("weather_tool.requests.get")
    def test_http_error(self, mock_get):

        mock_response = Mock()

        mock_response.raise_for_status.side_effect = (
            requests.exceptions.HTTPError
        )

        mock_get.return_value = mock_response

        result = get_current_weather()

        self.assertEqual(result["status"], "error")
        self.assertEqual(result["condition"], "unknown")

    #測試 JSON 格式異常
    @patch.dict(os.environ, {"WEATHER_MODE": "live"})
    @patch("weather_tool.api_key", "test-key")
    @patch("weather_tool.requests.get")
    def test_invalid_json_data(self, mock_get):

        mock_response = Mock()

        mock_response.json.return_value = {
            "weather": []
        }

        mock_get.return_value = mock_response

        result = get_current_weather()

        self.assertEqual(result["status"], "error")
        self.assertEqual(result["condition"], "unknown")

    #測試未知代碼
    @patch.dict(os.environ, {"WEATHER_MODE": "live"})
    @patch("weather_tool.api_key", "test-key")
    @patch("weather_tool.requests.get")
    def test_unknown_weather(self, mock_get):

        mock_response = Mock()

        mock_response.json.return_value = {
            "weather": [
                {
                    "id": 999,
                    "description": "未知"
                }
            ]
        }

        mock_get.return_value = mock_response

        result = get_current_weather()

        self.assertEqual(result["status"], "error")
        self.assertEqual(result["condition"], "unknown")

    #測試 Fixture
    @patch("weather_tool.api_key", None)
    @patch("weather_tool.requests.get")
    def test_fixtures(self, mock_get):

        cases = {
            "clear": ("ok", "clear"),
            "rain": ("ok", "rain"),
            "error": ("error", "unknown")
        }

        for mode, expected in cases.items():

            with self.subTest(mode=mode):

                with patch.dict(os.environ, {"WEATHER_MODE": mode}):

                    result = get_current_weather()

                    self.assertEqual(result["status"], expected[0])
                    self.assertEqual(result["condition"], expected[1])

        mock_get.assert_not_called()