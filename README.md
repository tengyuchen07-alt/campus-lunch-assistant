# 校園午餐決策助理

## 環境設定

請在本目錄（`campus-lunch-assistant`）執行指令。建立並啟用虛擬環境：

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

將 `.env.example` 複製為 `.env`，設定 OpenWeatherMap API Key。Agent Framework 的聊天模型用戶端由呼叫端提供；請依選用的模型服務安裝對應用戶端並設定其金鑰。

## 測試

抽選整合測試需要 FastMCP Server。先在一個終端機啟動服務：

```bash
source .venv/bin/activate
python mcp_server.py
```

再於另一個終端機執行完整測試：

```bash
source .venv/bin/activate
python -m unittest discover -s tests -v
```

其他 catalog、搜尋、天氣及 Agent 狀態測試不需要 MCP Server。

## Agent Framework 整合

`LunchFrameworkSession` 將 Agent Framework 對話 session 與午餐偏好、候選清單狀態配對。每位使用者應建立自己的 session。`create_framework_session` 會載入店家資料，並連接搜尋、天氣與 FastMCP 抽選工具：

```python
from agent import create_framework_session

async def run_example(chat_client):
    # chat_client 須為已設定好的 Agent Framework 相容聊天用戶端。
    assistant = create_framework_session(chat_client)
    response = await assistant.run("推薦 100 元內的素食午餐")
    print(response)
```

重設條件時，Agent 會清除偏好與候選，並開始新的對話 session。

## 直接呼叫搜尋函式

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

## 環境設定

需要 Python 3.11 以上。以下指令以 Windows PowerShell 為例，請在專案根目錄執行。

建立虛擬環境並安裝套件：

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

將 `.env.example` 複製為 `.env`，填入自己的設定：

```powershell
Copy-Item .env.example .env
```

`.env` 需要以下變數（不要把填好真實金鑰的 `.env` 提交到 GitHub）：

| 變數 | 說明 |
|---|---|
| `AZURE_OPENAI_ENDPOINT` | Azure OpenAI / Foundry 端點 |
| `AZURE_OPENAI_API_KEY` | 對應端點的 API Key |
| `AZURE_OPENAI_CHAT_DEPLOYMENT_NAME` | 聊天模型部署名稱 |
| `OPENWEATHER_API_KEY` | OpenWeatherMap API Key（天氣查詢用） |
| `WEATHER_MODE` | `live` 真實查詢，或 `clear` / `rain` / `error` 模擬模式 |

## 啟動程式

程式由兩個部分組成，啟動順序不能顛倒：先開 MCP 抽選服務，再開介面。

終端機一，啟動 MCP 抽選服務（保持運行，不要關閉）：

```powershell
.\.venv\Scripts\python.exe mcp_server.py
```

看到 `Uvicorn running on http://127.0.0.1:8000` 代表成功。

終端機二，啟動介面，二選一：

```powershell
# CLI 終端機對話
.\.venv\Scripts\python.exe app.py

# DevUI 網頁介面（瀏覽器開啟 http://127.0.0.1:8080）
.\.venv\Scripts\python.exe app.py --devui
```

DevUI 只綁定本機 `127.0.0.1`，請勿改成對外開放。展示時建議只用一個對話，開始前先輸入「重設」清空狀態。

## 使用範例

依序輸入，每句分開送出：

```text
推薦 100 元以內的午餐，步行 10 分鐘內
改成步行 5 分鐘內，其他一樣
幫我抽一家
重設
```

## 測試

完整測試需要 MCP 服務先啟動（見上）。在另一個終端機執行：

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

共 22 項測試。catalog、搜尋、天氣與 Agent 狀態測試不需要 MCP 服務，只有抽選整合測試需要。

## 常見問題

- **401 Access denied**：Azure 的 endpoint 與 API Key 不配對。檢查 `.env` 三個 Azure 變數是否填反或複製不完整，endpoint 與 key 必須來自同一個資源。
- **抽選失敗 / 抽選暫時無法使用**：MCP 服務沒啟動。先確認終端機一的 `mcp_server.py` 還在運行。
- **Port 已被占用**：8000 或 8080 已有其他程式使用，先關閉舊的 server 再重啟。
- **缺少環境變數**：`.env` 不存在或 Azure 變數空白，依「環境設定」補齊。