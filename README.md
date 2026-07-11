# InTaiwan — 來臺居留・定居統計視覺化

大陸地區人民、港澳居民、無戶籍國民來臺**居留／定居**人數（民國 95 年起，流量）
與大陸（含港澳）配偶**累計存量**（按證件分）的互動視覺化。

**網頁**：https://shelly-awkward.github.io/InTaiwan/

## 資料來源

內政部移民署業務統計（依政府資料開放授權條款 OGDL 1.0 利用）：

1. [大陸地區人民、港澳居民、無戶籍國民來臺居留、定居人數統計表](https://www.immigration.gov.tw/5385/7344/7350/8883/?alias=settledown)
   — 最新一期檔案即含全部歷史（80–104 年度表＋105 年起逐月）
2. [外籍配偶人數與大陸（含港澳）配偶人數按證件分](https://www.immigration.gov.tw/5385/7344/7350/8887/)
   — 76 年 1 月起累計、按現持證件分類（團聚／居留／定居三階段）

## 自動更新

GitHub Actions（`.github/workflows/update.yml`）每月 25 日執行 `update.py`：

1. 抓兩張統計表的最新檔案
2. 解析並驗證（完整年度月加總＝年度合計、存量三階段加總＝總計）
3. 新的 12 月存量快照寫入 `stock_yearend.json`
4. 重建 `index.html`（頁面日期文字由 JS 依資料自動計算）

手動更新：Actions 頁面點 **Run workflow**，或本機 `python update.py`。

## 檔案

| 檔案 | 說明 |
|---|---|
| `index.html` | 產出的網頁（勿手改，會被覆蓋） |
| `template.html` | 頁面模板（`__DATA__` 為資料注入點） |
| `update.py` | 抓取＋解析＋重建 |
| `data.json` | 最近一次解析結果 |
| `stock_yearend.json` | 存量年底快照（106 年前歷史檔名不規則，故以檔案保存） |
