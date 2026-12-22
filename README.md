### 1. 確認 Python 並安裝套件

請使用 Python 3.11 以上。本專案已在 Windows Python 3.14.3 測試。

```powershell
python -c "import sys; print(sys.platform, sys.version)"
```

確認開頭是 `win32` 再繼續。若是 `linux`，請切換至 Windows PowerShell。若找不到 `python`，可改用 `py` 執行上述檢查和下方建立環境的指令。

```powershell
if (-not (Test-Path .venv)) { python -m venv .venv }
.\.venv\Scripts\python.exe -c "import sys; print(sys.platform, sys.executable)"
```

應顯示 `win32` 和以 `\.venv\Scripts\python.exe` 結尾的專案路徑。若找不到檔案或出現 `/usr/bin`，請先看[環境修復](#環境修復)。

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

在 VS Code 按 `Ctrl+Shift+P`，執行 `Python: Select Interpreter`，選擇剛才印出的完整路徑。下方指令直接指定專案的 Python，不必另外啟用環境。

### 2. 設定 Azure 與天氣服務

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

在 VS Code 開啟 `.env`。聊天需要前三個 Azure 設定，只有即時天氣需要 OpenWeatherMap 金鑰。請勿提交金鑰或分享含金鑰的截圖。

| 變數 | 說明 |
|---|---|
| `AZURE_OPENAI_ENDPOINT` | Azure OpenAI / Foundry 端點 |
| `AZURE_OPENAI_API_KEY` | 對應端點的 API Key |
| `AZURE_OPENAI_CHAT_DEPLOYMENT_NAME` | 聊天模型部署名稱 |
| `OPENWEATHER_API_KEY` | OpenWeatherMap API Key（天氣查詢用） |
| `WEATHER_MODE` | `live` 真實查詢，或 `clear` / `rain` / `error` 模擬模式 |

## 啟動程式

**終端機一**用於隨機抽選。需要抽選或執行完整測試時，先啟動服務並保持執行。只測試餐點搜尋可跳過這一步。

```powershell
.\.venv\Scripts\python.exe mcp_server.py
```

**終端機二**用於聊天。以下兩種介面擇一執行。

開啟 DevUI 後，在瀏覽器前往 [http://127.0.0.1:8080](http://127.0.0.1:8080)。請保持本機存取。

```powershell
.\.venv\Scripts\python.exe app.py --devui
```

也可以直接在終端機用 CLI 聊天。輸入 `exit` 或 `quit` 離開。

```powershell
.\.venv\Scripts\python.exe app.py
```

### 試試連續提問

```text
推薦 90 元以內、步行 10 分鐘內的午餐
預算改成 100 元以上，其他條件不變
改成 100 到 160 元
只取消下限，保留上限和步行時間
幫我抽一家
重設
```

價格上下限都包含指定金額。第二句會取消原本的 90 元上限，保留步行 10 分鐘。輸入「重設」會清空偏好與候選清單。

## 測試

只驗證餐點資料與搜尋，不需 Azure 金鑰或 MCP 服務。

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_lunch.py -v
```

完整測試包含抽選整合測試，請先啟動終端機一的服務。

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## 環境修復

如果 Windows 出現 `did not find executable at '/usr/bin\\python.exe'` 或找不到 `Scripts\python.exe`，請先確認終端機在專案根目錄，再檢查設定。

```powershell
Get-Content .venv\pyvenv.cfg
```

若看到 `home = /usr/bin`，代表這個環境指向 Linux。關閉正在使用這個環境的程式，在 Windows PowerShell 將舊環境改名備份，再回到步驟 1 重建並重新選擇解譯器。備份資料夾留在本機，不要提交到 GitHub。

```powershell
Rename-Item -LiteralPath .venv -NewName (".venv-backup-" + (Get-Date -Format yyyyMMdd-HHmmss))
```

此操作不會更動 `.env`。若只缺少 pip，可先執行 `.\.venv\Scripts\python.exe -m ensurepip --upgrade`。

## 常見問題

- **401 Access denied**：Azure 的 endpoint 與 API Key 不配對。檢查 `.env` 三個 Azure 變數是否填反或複製不完整，endpoint 與 key 必須來自同一個資源。
- **抽選失敗 / 抽選暫時無法使用**：MCP 服務沒啟動。先確認終端機一的 `mcp_server.py` 還在運行。
- **Port 已被占用**：8000 或 8080 已有其他程式使用，先關閉舊的 server 再重啟。
- **缺少環境變數**：`.env` 不存在或 Azure 變數空白，依「環境設定」補齊。

## Linux、WSL 或 macOS 專用

**Windows PowerShell 使用者請跳過本節。** 在 Bash 或 Zsh 中使用家目錄下的獨立環境，即使從 WSL 開啟同一份專案，也不會覆寫專案內的 Windows `.venv`。

```bash
python3 -m venv "$HOME/.venvs/campus-lunch"
source "$HOME/.venvs/campus-lunch/bin/activate"
python -m pip install -r requirements.txt
[ -f .env ] || cp .env.example .env
```

依照上方說明填寫 `.env`。每個新終端機都要先執行上方的 `source` 指令。需要抽選時，在第一個終端機執行 `python mcp_server.py`，第二個終端機執行 `python app.py --devui` 或 `python app.py`。兩個服務請在同一作業系統執行。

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

result = search_lunch(load_catalog("data/restaurants.csv"), min_budget=100, max_budget=160, max_walk_minutes=10)
print(result)
```

## GitHub 小組共編

只有首次下載需要執行前兩行。已有專案時，在專案根目錄從 `git switch main` 開始。請將範例分支、檔案路徑與提交訊息替換成自己的內容。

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
