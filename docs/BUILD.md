# 可重現建置 / Reproducible Build

## 繁體中文
- 本 repo 非 Rust binary 專案（靜態頁面/腳本/資料），無需編譯；依 README 啟動。
- 來源驗證：以 GitHub commit 與 Release `SHA256SUMS`（若有）核對。
- 建置不需任何 API key；金鑰只在執行期由本機環境變數提供，勿寫入原始碼或提交至 repo。

## English
- Not a Rust binary project (static page/scripts/data); no compilation needed, follow README.
- Verify source via GitHub commit and release `SHA256SUMS` (if present).
- No API key is needed to build; keys are provided at runtime via local environment variables only. Never commit them.
