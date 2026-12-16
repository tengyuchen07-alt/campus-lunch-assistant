# 校園午餐決策助理

在 repo 根目錄執行。純 Python 測試使用標準函式庫。

```powershell
python -m unittest discover -s tests -v
```

呼叫 Python 介面。

```python
from catalog import load_catalog
from lunch_tool import search_lunch

result = search_lunch(load_catalog("data/restaurants.csv"), max_budget=100, max_walk_minutes=10)
print(result)
```


```powershell
git clone https://github.com/tengyuchen07-alt/campus-lunch-assistant.git
cd campus-lunch-assistant
git switch main
git pull --ff-only
git switch -c feature/your-task
# 編輯檔案並執行測試後
git add -- 修改的檔案路徑
git commit -m "Describe your change"
git push -u origin feature/your-task
```


## Weather API（天氣查詢模組）

使用 OpenWeatherMap API 取得即時天氣，支援城市查詢、天氣分類、錯誤處理及模擬測試。

### 安裝依賴

```bash
pip install -r requirements.txt
```

### 環境設定

複製 `.env.example` 為 `.env`，並填入 OpenWeatherMap API Key。

```dotenv
OPENWEATHER_API_KEY=your_api_key
WEATHER_MODE=live
```

API Key 申請網址：https://home.openweathermap.org/api_keys

### 使用方式

```python
from weather_tool import get_current_weather

result = get_current_weather("中壢", "TW")
print(result)
```

預設查詢中壢，也可以指定其他城市及國家代碼。

回傳範例：

```json
{
    "status": "ok",
    "condition": "rain",
    "message": "中壢目前天氣: 小雨"
}
```

| 欄位 | 可能的值 |
|---|---|
| status | ok、error |
| condition | rain、clear、other、unknown |
| message | 天氣描述或錯誤訊息 |

Agent 僅在 status 為 ok 且 condition 為 rain 時調整當次搜尋的步行上限。其他情況維持原本條件。

### 測試模式

透過 WEATHER_MODE 切換查詢模式：

| 模式 | 說明 |
|---|---|
| live | 真實天氣查詢 |
| clear | 模擬晴天 |
| rain | 模擬雨天 |
| error | 模擬 API 查詢逾時 |

```bash
env WEATHER_MODE=clear python weather_tool.py
env WEATHER_MODE=rain python weather_tool.py
env WEATHER_MODE=error python weather_tool.py
```

模擬模式不需要網路或 API Key。

### 單元測試

```bash
python -m unittest discover -s tests -p "test_weather_tool.py" -v
```

共包含八項單元測試，涵蓋晴天、雨天、多雲、HTTP 錯誤、API 逾時、JSON 格式異常、未知天氣代碼及 Fixture。

### 注意事項

- HTTP 請求的 timeout 設為 5 秒。
- API 查詢失敗時回傳 error 與 unknown。
- 禁止將包含真實 API Key 的 `.env` 提交至 GitHub。
- 模擬測試結果不代表當下的真實天氣。