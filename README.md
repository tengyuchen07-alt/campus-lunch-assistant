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
git add -- path/to/changed-file
git commit -m "Describe your change"
git push -u origin feature/your-task
```
