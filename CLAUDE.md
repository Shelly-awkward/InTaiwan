# InTaiwan 專案指引

移民署來臺居留/定居統計（流量）＋陸配按證件分（存量）視覺化網站。
GitHub repo: `Shelly-awkward/InTaiwan`（public，GitHub Pages 部署 main 分支根目錄）。

## 執行

```bash
python update.py   # 抓最新資料 → 驗證 → 重建 index.html
```

GitHub Actions 每月 25 日 02:30 UTC 自動跑；失敗會寄 Actions 失敗通知信給 repo 擁有者。

## 地雷

- **index.html 是產出物**，改頁面一律改 `template.html` 再跑 update.py。
- 頁面上所有日期文字（標題年月、1–N 月累計、表格註記）由 JS 從 DATA 計算，模板裡不要寫死日期。
- 流量表：最新一期 xls 即含全部歷史；95–104 年官方只有年度數字（無逐月）。
- 存量表：107/12–110/7 檔名不規則（`2-1-YYYM`、「更新版」），歷史年底快照已固化在 `stock_yearend.json`，update.py 只處理新增的 12 月檔（標準命名）。
- 兩張表的列表頁 querystring 都是 `alias=settledown`（節點不同：流量 8883、存量 8887），別搞混。
- 解析含驗證 assert（月加總=年度、三階段=總計），欄位變動會直接讓 Actions 失敗——這是刻意設計的告警。
- 敘述文字走客觀路線：政策事實＋數據觀察，不寫因果推論與體感評論。
