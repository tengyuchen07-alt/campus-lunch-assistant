# FastMCP 午餐抽選功能

負責人：陳奕利

## 開發環境

- Python 3.12.9
- FastMCP 4.2.10
- uv

## 安裝套件

```powershell
uv pip install fastmcp==4.2.10
```

## 啟動 MCP Server

```powershell
python mcp_server.py
```

MCP Endpoint：http://127.0.0.1:8000/mcp

Transport：Streamable HTTP

## Client 呼叫方式

```python
from mcp_client import pick_lunch

result = await pick_lunch(["R001", "R002", "R003"])
```

## 回傳格式

- success：成功抽選，picked_id 為抽中的 ID。
- empty：沒有候選餐廳，picked_id 為 None。
- error：抽選服務暫時無法使用。

Agent 應傳入當前候選 ID，並確認抽選結果屬於目前的搜尋版本。抽選服務失敗時，應保留原本的推薦結果。

## 測試方式

啟動 Server 後執行：

```powershell
python -m unittest discover -s tests -p "test_mcp.py" -v
```

固定隨機種子測試：

```powershell
python -m unittest discover -s tests -p "test_picker.py" -v
```

## 目前測試成果

- 空清單測試：通過
- 單一候選測試：通過
- 多筆候選測試：通過
- 固定隨機種子測試：通過
- Server 中斷手動測試：通過