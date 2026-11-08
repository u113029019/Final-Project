# 夜市炒飯大師
純靜態網頁小遊戲。雙擊 index.html 即可遊玩；部署到 GitHub Pages 時把 index.html 與 data.js 放在 repo 根目錄即可。

- index.html：遊戲本體（HTML/CSS/JS）
- data.js：題庫（客人、訂單、各等級評語、稱號）
- generate_content.py：離線呼叫 LLM 重新生成 data.js 的腳本（API key 只放環境變數）
