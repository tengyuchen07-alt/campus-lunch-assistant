import os
import requests
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("OPENWEATHER_API_KEY")




def weather_error(message):
    return {
        "status": "error",
        "condition": "unknown",
        "message": message
    }


def get_coordinates(city, country_code):
    
    if city in ("中壢", "Zhongli") and country_code == "TW":
        return 24.953, 121.255
    url = "https://api.openweathermap.org/geo/1.0/direct"

    params = {
        "q": f"{city},{country_code}",
        "limit": 1,
        "appid": api_key
    }

    response = requests.get(url, params=params, timeout=5)
    response.raise_for_status()
    data = response.json()

    if not data:
        return None
    return data[0]["lat"], data[0]["lon"]
        


def get_current_weather(city="中壢", country_code="TW"):

    mode = os.getenv("WEATHER_MODE", "live")
    if mode != "live":
        return get_weather_fixture(mode, city)
    
    if not api_key:
        return weather_error("未設定 API_Key")

    try:
        coordinates = get_coordinates(city, country_code)
        if coordinates is None:
            return {
                "status": "error",
                "condition": "unknown",
                "message": f"找不到城市：{city}"
            }

        lat, lon = coordinates

        url = "https://api.openweathermap.org/data/2.5/weather"

        params = {
            "lat": lat,
            "lon": lon,
            "appid": api_key,
            "units": "metric",
            "lang": "zh_tw"
        }

        response = requests.get(url, params=params, timeout=5)

        response.raise_for_status()
        data = response.json()

        weather_id = data["weather"][0]["id"]
        description = data["weather"][0]["description"]

        rain_codes = {
            200, 201, 202, 230, 231, 232,
            300, 301, 302, 310, 311, 312,
            313, 314, 321,
            500, 501, 502, 503, 504, 511,
            520, 521, 522, 531
        }

        other_codes = {
            210, 211, 212, 221,
            600, 601, 602, 611, 612, 613,
            615, 616, 620, 621, 622,
            701, 711, 721, 731, 741,
            751, 761, 762, 771, 781,
            801, 802, 803, 804
        }
        
        if type(weather_id) is not int:
            return weather_error("天氣代碼格式異常")

        if weather_id in rain_codes:
            condition = "rain"

        elif weather_id == 800:
            condition = "clear"

        elif weather_id in other_codes:
            condition = "other"

        else:
            return weather_error("未知的天氣代碼")

        
        return {
            "status" : "ok",
            "condition" : condition,
            "message": f"{city}目前天氣: {description}"
        }
    except requests.exceptions.Timeout:
        return weather_error("天氣 API 查詢逾時")

    except requests.exceptions.ConnectionError:
        return weather_error("天氣 API 連線失敗")

    except requests.exceptions.HTTPError:
        return weather_error("天氣 API HTTP 錯誤")

    except requests.exceptions.RequestException:
        return weather_error("天氣 API 請求失敗")

    except (KeyError, IndexError, ValueError, TypeError):
        return weather_error("天氣 API 回傳格式異常")
    

def get_weather_fixture(mode, city):
    if mode == "clear":
        return {
            "status" : "ok",
            "condition" : "clear",
            "message" : f"{city}目前天氣:晴天"
        }
    elif mode == "rain":
        return {
            "status" : "ok",
            "condition" : "rain",
            "message" : f"{city}目前天氣:下雨"
        }
    elif mode == "error":
        return weather_error("天氣 API 查詢逾時")
    
    return weather_error("未定義的天氣測試模式")


if __name__ == "__main__":
    result = get_current_weather()
    print(result)