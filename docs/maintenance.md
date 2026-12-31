# 更新參照

## 基準與可編輯來源

`reference/upstream.json` 記錄目前英文基準的來源 commit 與檔案雜湊。`reference/strings.en.toml` 是該 commit 的快照，並不會自動跟隨上游更新。

`language-pack/` 保存可重新打包的完整來源。`reference/strings.zh-TW.toml` 是主字串的備用對照；修改 `language-pack/strings.toml` 時，必須同步更新此副本。推送至 `dev` 前，確認兩份檔案內容完全一致，且 SHA-256 均符合 `reference/upstream.json` 的 `chinese_sha256`。若不一致，不得進行正式建置與發布。

`docs/validation.md` 記錄目前語言包的檢查結果、檢查範圍與限制。此文件供維護使用，pokeldn 不會讀取，也不應放入 `language-pack/` 或封裝進 `.pokeplugin`。報告只記錄實際執行的檢查，不保留臨時測試包標記，也不沿用舊版本的檢查結果。

正式發行版與翻譯基準 commit 的差異（例如已翻譯但尚未正式發布的功能）集中記錄在 `docs/validation.md`，根目錄 README 與 `docs/translation.md` 不重複這類暫時性說明。下次同步上游時，先確認這些功能是否已納入正式版，再更新該紀錄；`reference/upstream.json` 仍記錄實際採用的基準 commit。

| 檔案 | 對照方式 |
| --- | --- |
| `strings.toml` | 依上游英文表的完整鍵值配對 |
| `messages.toml` | 英文原文 → 中文，部分與主字串重疊 |
| `help.toml` | `工具 ID:選項名稱` → 中文說明 |
| `terms.toml` | 完整英文術語 → 中文術語 |
| `templates.toml` | 含具名變數的英文範本 → 中文範本 |

## 更新流程

所有文件（包含根目錄 `README.md`、`CHANGELOG.md` 與 `docs/` 下的文件）均以既有內容為基礎做最小幅度修改。除重大變更確實需要調整文件結構外，沿用既有標題、表格欄位與項目名稱、排列順序及用詞，不因版本更新、重新驗證或潤飾文字而改成同義詞、重整表格或重寫整份文件。一般更新僅調整版本、日期、數值、驗證結果與本次變更內容；若確有必要調整結構或名稱，須於 Commit／推送前列出理由與修改前後對照，取得確認後才能 Commit 或推送。

檢查上游更新時，先判斷是否需要調整語言包；只有翻譯、Plugins API、相容性或封裝內容需要變更時，才進行版本升級與發版流程。若沒有影響語言包的變動，只回報檢查結果，不修改儲存庫檔案、不更新上游參照基準，也不打包、Commit 或推送。單純的上游程式修正、測試、一般文件或版本號更新，不構成語言包發版理由。

上游 AltStore 清單（`.github/altstore/source.json`）僅供側載更新使用，不屬於語言包更新範圍。正式版本發布後若 `main` 只有此清單的更新，本次同步以該正式版本的 commit 為基準，不因 AltStore 清單更新而推進翻譯基準、另發語言包或記錄版本差異。若同一提交也包含其他變更，仍須檢查其他變更。

1. 先確認 `reference/upstream.json` 記錄的 commit、英文檔案雜湊、`reference/strings.en.toml` 與對應上游原始檔案一致；不一致時先回報，不可直接覆蓋基準。記錄上游最新 `main` 的版本、Plugins API 與 commit，以基準 commit 至最新 main 的差異進行增量檢查，包含新增、刪除、改名與內容變更；僅深入檢查變更檔案及必要的相依內容，不重新掃描未變更的模組。比對新版英文表時，除鍵值新增與刪除外，也須檢查原文、格式變數、轉換方式及格式規格是否改變。
2. 更新 `language-pack/strings.toml`。保留所有鍵值、格式變數名稱、轉換方式及格式規格，例如 `{value0}`、`{name!r}`、`{value0:02X}`。唯一已確認的格式規格例外是 `gts.open_until_offer_answered_3c9d1f` 的 `{value2:.0}`：此變數只承載英文複數字尾，保留變數但不顯示內容；驗證時須另外檢查 0、1、多筆的結果，不可放寬其他字串。斜線任一側為中文時使用全形 `／`；只有兩側均為英文字母或數字時才使用半形 `/`。格式變數須依實際代入內容判斷。表示日期、時間或數字等數值範圍、兩個名詞的複合，以及圖序、表序的標號時，使用半形連接號 `-`，不用 `～` 或全形 `－`，例如 `0-100`、`{low}-{high}`、`圖 1-2`。僅修改譯文中的連接號，保留原文鍵值、格式變數、指令、路徑及不作連接用途的符號，例如控制器的 `－` 按鈕與缺值符號 `—`。
3. 依上游變更檔案及必要的相依內容檢查補充翻譯資源。`messages.toml`、`templates.toml`、`help.toml` 與 `terms.toml` 不能只靠主英文表判斷是否有效，須確認新增功能中的可翻譯文字，以及原文、工具 ID、選項名稱的新增、刪除、更名或搬移。檢查範圍包含介面訊息、各遊戲模組、神秘禮物內容、動態描述與工具選項，不限於先前檢查過的固定檔案。每次確認 Plugins API 版本；若有新版，針對 API 差異檢查相容性，確認不影響語言包功能、格式與載入規則後，預設直接升級至最新版，並同步最低可安裝的 pokeldn 版本及相關資訊；若不相容或需要額外調整，先回報確認。語言包載入與替換機制、PKHeX 名稱語系處理僅在相關程式碼或相依版本變更時深入檢查。
4. 文件側邊欄標題取自上游 `docs/*.md` 的 `title` 欄位，透過 `i18n.message()` 查詢 `messages.toml`，不會自動套用 `terms.toml`。僅翻譯遊戲主分類標題及其子頁面標題，其它文件分類、子頁面與文件內文均保留上游英文。新增的遊戲文件標題翻譯統一放在 `language-pack/messages.toml` 底部的 `# 文件側邊欄－遊戲標題與子頁面` 區塊，既有翻譯不搬移或重複新增。新增前須核對上游文件的 `title`、`parent` 與 `nav_exclude` 欄位，只補充正常顯示於側邊欄且尚未翻譯的遊戲相關標題；英文鍵值必須與上游原文完全一致，包含大小寫、標點與空白，不得自行建立原文變體。上游文件、側邊欄結構或翻譯查詢機制變更時，須檢查遊戲相關標題是否新增、刪除、更名或調整父子關係，並同步維護翻譯；若標題翻譯方式改變，須重新確認是否仍需透過 `messages.toml` 提供對照。
5. 在已安裝依賴的上游原始碼目錄執行下列檢查，將路徑換成此儲存庫的實際位置。

   ```sh
   POKELDN_PREVIEW=1 python scripts/check_language_pack.py /path/to/pokeldn-plugins-zhTW/language-pack
   ```
   此工具只在格式變數不符時回傳失敗；仍須檢查列出的缺漏、多餘鍵值及未翻譯說明，並保留變數的格式規格與轉換方式。
6. 同步中英文參照及文件：根目錄 README 的翻譯對應版本、更新日期、語言包版本、Plugins API、最低版本與下載連結；`docs/translation.md` 的涵蓋數量與來源連結；`CHANGELOG.md` 的中文更新內容。根目錄 README 與 `docs/translation.md` 不放本地測試過程或臨時測試包資訊。下載標籤維持「下載最新 pokeldn 繁體中文（台灣）語言包」，只更新連結中的版本。
7. 產出新版時，提高 `plugin.toml` 的版本，先同步 `reference/upstream.json` 的上游 commit、Plugins API 與中文雜湊，在 `dev` 更新新版文件與下載連結，保留 `packages/`、`pokeldn-source.json` 及已發布的套件雜湊與版本。確認來源 Commit 並推送至 `dev` 後，從 `main` 手動執行 **Build Language Pack**。工作流程使用指定上游的 `scripts/pack_plugin.py` 封裝，在獨立步驟以既有 Ed25519 私鑰簽章，再由同一上游的套件讀取器驗證。確認包內只有 `plugin.toml`、五個翻譯 TOML、`LICENSE`、`icon.png` 與 `plugin.sig`，共 9 個檔案。八個來源檔案須逐一比對，簽章必須驗證通過，且不得包含說明文件、驗證報告或私鑰。最後同步 `pokeldn-source.json` 的版本、Plugins API、下載 URL、圖示 URL、檔案大小與 SHA-256，並確認圖示網址可正常取得 `icon.png`。
8. 每次發布均在隔離資料目錄驗證語言包安裝、選取語言及新程序載入，並確認封裝簽章有效、公開簽章指紋與既有紀錄一致，再針對本次新增或變更的翻譯與功能進行必要抽查。完整 GUI、實際硬體及外部服務測試依本次變更的影響範圍與可操作條件決定；未執行的項目須明確記錄，不得沿用舊版本的通過狀態。將實際檢查結果及限制記錄於 `docs/validation.md`，不寫入根目錄 README 或 `docs/translation.md`。
9. 最後更新 `reference/upstream.json` 的上游版本、commit、Plugins API、檢查日期、英文 Git blob SHA 與 SHA-256，並從本次檔案重新計算 `chinese_sha256`、`package_sha256`、`package_version` 及字串數量。確認它們與中文對照、封裝檔、來源清單及驗證報告一致。這些資料不會因重新打包而自動更新；即使經使用者同意覆寫相同版本，也必須同步更新。

## 手動建置與發布

在 `pokeldn-plugins-zhTW` Environment 限制僅允許 `main`，將既有 Ed25519 私鑰的未加密 PKCS#8 PEM 存入 Secret `ZHTW_SIGNING_KEY`，公開指紋存入 Variable `ZHTW_FINGERPRINT`。私鑰僅在簽章步驟使用。缺少設定或指紋不符時停止，不產生新金鑰。

若 dev 的語言包版本已高於 main 的正式發布版本，後續更新沿用 dev 現有版本號，合併尚未發布的 CHANGELOG 內容，不重複升版。正式發布完成後，下次更新才提高版本號。

以 `main` 為正式發布分支、`dev` 為暫存分支。更新前核對兩個分支的完整差異，包含尚未發布的修改。推送至 `dev` 前列出修改檔案、具體變更、必要的文件對照及一組完整 Commit 標題與內容，取得確認後才推送。新增修改須重新確認。暫存與正式發布共用同一組訊息。每次暫存的標題固定為 `Update language pack to <version>`（代入實際版本），內文須概括本版所有尚未發布的變更。發布時直接沿用本次鎖定的 `dev` 最新 Commit 訊息，標題與版本不符或缺少內文時停止。

在 `dev` 完成翻譯、文件、參照及可事先執行的驗證。將 `docs/validation.md` 正式套件的位元組數、SHA-256 與自動驗證結果分別留為 `{{package_size}}`、`{{package_sha256}}`、`{{package_checks}}`，各一次。其他檢查如實記錄，不沿用舊版結果。發布時只自動新增新版套件、更新 `pokeldn-source.json`、填入上述三處及 `reference/upstream.json` 的 `package_version`、`package_sha256`。

維護者從 `main` 手動執行 **Build Language Pack** 即授權發布已確認的 `dev` 內容。使用 `main` 的腳本與已發布套件，從本次鎖定的 `dev` 讀取八個封裝來源檔與上游參照。上游 commit 須位於 Decryptu/pokeldn 的 main 歷史中。同版本只驗證，不發布。新版通過簽章、安裝、升級及新程序載入檢查後，保留套件和 Sources 的 Artifact。發布時將完整 `dev` 內容和正式產物合併為一筆 Commit（Squash），僅以原 `main` 為父提交。以原子推送快轉 `main` 並透過 `--force-with-lease` 將 `dev` 重設至同一筆 Commit，兩個分支的歷史都不保留本版暫存 Commit。若分支變動、驗證失敗或分支規則禁止重設 `dev`，兩邊都不更新。發布完成後可由 Sources 核對公開下載。

## 版本保存方式

既有 `packages/` 封裝檔保留原始位元組；未簽章的舊版維持 7 個檔案，已簽章但尚未加入圖示的版本為 8 個檔案，加入 `icon.png` 後的簽章版本則為 9 個檔案，其中 `plugin.sig` 為簽章檔案。每次封裝時，須確認 `plugin.sig` 以外的八個檔案均與 `language-pack/` 的對應來源相同，並驗證簽章有效；後續修改來源不會自動更新已發布的封裝檔。後續修改請使用新版本號，只有使用者明確要求時才覆寫既有版本。

原分支的簽章指紋及發佈腳本不沿用。本語言包使用獨立的 Ed25519 私鑰簽章，公開簽章指紋為 `ZP2X-THRM-26HS-XL2C`。私鑰由維護者自行妥善備份，不得提交至儲存庫、加入封裝檔或公開發布；若打包環境無法取得既有私鑰，須先確認 Environment Secret 設定，不得重新產生或更換金鑰。本儲存庫直接保存可下載的套件並提供 `pokeldn-source.json`，不需要沿用原本的版本發佈流程。
