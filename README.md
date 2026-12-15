# 校園午餐決策助理

此版本提供店家資料載入、格式驗證、條件推薦及 Microsoft Agent Framework 工具接線。

## 資料與測試

- `data/restaurants.csv` 是小組提供的 6 筆餐點資料。沿用匯出的大小寫及原始數值。R004 的 1,028 元及步行 67 分鐘建議由資料負責人複核。
- `data/restaurants.example.csv` 是測試用示範資料。
- CSV 採 UTF-8，可含 BOM。每列代表一個餐點選項，`restaurant_id` 是該列的唯一候選 ID。同一家店的不同餐點可有不同 ID。
- `diet_tags` 可用 `vegetarian` 或 `vegan`，多個標籤以直線符號分隔。若餐點同時符合兩種標籤，請都填上。空白表示沒有可用標籤。
- 預算及時間含上限。所有指定飲食標籤都必須符合。排序依步行時間、價格和 ID。開啟室內優先時，先排序室內座位，再套用前述順序。

在 repo 根目錄執行。純 Python 測試使用標準函式庫。

```powershell
python -m unittest discover -s tests -v
```

組員可先直接呼叫 Python 介面。

```python
from catalog import load_catalog
from lunch_tool import search_lunch

result = search_lunch(load_catalog("data/restaurants.csv"), max_budget=100, max_walk_minutes=10)
print(result)
```

Agent 組員可沿用課堂的 Microsoft Agent Framework 環境，使用 `build_search_tool()` 建立工具後放進 Agent 的 `tools` 清單。它預設讀取小組 CSV。成功時回傳 `status`、有效搜尋條件、`total_matches` 和最多三筆 `items`。零筆仍為成功，`items` 是空清單。資料或參數錯誤回傳 `status="error"`、訊息和空清單。

## GitHub 小組共編

1. repo 擁有者到 **Settings → Collaborators** 邀請另外五人的 GitHub 帳號。組員接受後 clone。
2. 每項工作從更新後的 `main` 建立分支，例如 `feature/weather`。提交時只加入自己改過的相關檔案。
3. push 分支後，在 GitHub 建立指向 `main` 的 Pull Request。請負責接手的組員檢查資料或程式，測試通過後再合併。每次開新工作前先更新本機 `main`。
4. 店家 CSV 由資料負責人統整，同一批新增資料走一個 PR。模型及天氣金鑰放在本機 `.env`。

```powershell
git clone https://github.com/tengyuchen07-alt/campus-lunch-assistant.git
cd campus-lunch-assistant
git switch main
git pull --ff-only
git switch -c feature/your-task
# 編輯檔案並執行測試後
git add -- path/to/changed-file
git commit -m "Describe your change"
git push -u origin feature/your-task
```
