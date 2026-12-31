# 通用型行車記錄器行動端控制系統
## 軟體系統分析與設計規格書 v3.1.1（Android 版）

---

## 0. 文件資訊與決策

### 0.1 文件資訊

- **專案名稱**：Universal Dashcam Client（UDC-Android）
- **文件版本**：v3.1.1（Android 版；Kotlin＋UniFFI＋Rust core）
- **前一版**：v3.1.0（原檔保留不動；更早的 v3.0.0 也保留）
- **配套文件**：`v3.0.0 規格書缺陷審查報告.md`（逐條列出 v3.0.0 的缺陷 D01–D30 與 v3.1.0 的修正位置）
- **架構模式**：Android 原生層（Kotlin / Jetpack Compose）＋ UniFFI 介接層 ＋ Rust core（`udc-core`）
- **目標平台**：Android 10 以上（`minSdk 29`），`targetSdk 36`；ABI 為 `arm64-v8a`（正式發布）與 `x86_64`（模擬器開發用）
- **查證日期**：2026-11-06；其中 UniFFI 的 `close()` 與回呼錯誤行為（[R12]、[R13]）為 2026-12-31。平台政策與第三方專案狀態以查證日為準，參考資料見附錄 A。
- **標記慣例**：
  - 「修正：Dxx」表示本小節修正哪幾條缺陷。D01–D30 定義於缺陷審查報告；D31–D38 是 v3.1.0 的缺陷，定義於 §0.2 的「v3.1.0 → v3.1.1」表。
  - 「【待實機驗證：Vnn】」表示該值取自社群資料或推測，必須在 Phase 0 以 Caper S5+ 實機確認，完整清單見 §11.1。

### 0.2 變更紀錄

修正：D01, D30

#### v3.1.0 → v3.1.1

本版修正失敗路徑與錄影安全規則，並加入讓這些修正成立所需的連帶規則；其他設計不變。

| 缺陷 | v3.1.0 的問題 | v3.1.1 的修正 | 主要章節 |
| :-- | :-- | :-- | :-- |
| D31 | §5.5 的 `Downloading`、`Resuming` 等狀態沒有失敗、中斷、取消的完整出口，`SizeMismatch`、`IoError` 等錯誤無處可去 | 每個錯誤都有「任務去向」；狀態圖補齊所有出口；定義啟動掃描與批次規則 | §3.3、§4.3、§5.5 |
| D32 | `recording_restored` 只在成功的 `TransferResult` 中，取消或出錯時無從得知是否已恢復錄影；旗標也不分機型 | 旗標以機型為鍵；清除規則統一為「成功且已恢復」或「兩次確認」；斷線與啟動時立即警示 | §4.2、§5.1–§5.4、§6.3 |
| D33 | UDL 自訂關閉方法 `close`，與 UniFFI Kotlin 樣板自動產生的 `close()` 重複，無法編譯 [R12] | 改為 `shutdown()`，並定義與自動產生的 `close()` 的分工 | §4.1、§4.2、§5.4、§6.2 |
| D34 | §4.4 要求取消後 1 s 內返回，但恢復錄影最多要 4.5 s；取消也只中斷資料 socket，不中斷控制請求 | 依結束原因分別規定恢復次數與返回上限；取消會中斷所有等待中的請求 | §3.2、§4.4、§6.3 |
| D35 | 暫停指令在 `critical` 區塊之外，指令逾時但裝置其實已停錄時，不會補發恢復 | `critical` 從送出暫停指令之前開始，只要送出過就必須嘗試恢復 | §5.3、§6.3 |
| D36 | 旗標寫入失敗仍會暫停錄影；沒有宣告錯誤的回呼拋出例外時 UniFFI 會 panic，與原文不符 [R13] | 新增 `PauseGuard`，只有明確回傳 `true` 才送出暫停指令；回呼都宣告錯誤 | §4.2、§4.4、§6.2 |
| D37 | live view 未先查錄影狀態就寫旗標，也沒有檢查裝置是否具備恢復能力 | 與下載共用 `RecordingGuard`；會停錄但無法控制錄影的機型，停用即時畫面 | §2.2、§2.3、§5.2、§6.3 |
| D38 | §5.5 的圖沒有續做 remux 的轉移，與同節註記矛盾；匯出中斷沒有續做規則；TS、MP4 與相簿複本並存時峰值是 3 倍，不是 2 倍 | 由檔案判斷續做階段；匯出前刪除 TS；修正空間公式與相簿項目的清理規則 | §4.2、§5.3、§5.5、§6.6 |

#### v3.0.0 → v3.1.0

| 變更項 | 說明 | 相關缺陷 |
| :-- | :-- | :-- |
| 平台範圍 | 本版只做 Android；iOS 相關設計移到 §10 未來版本 | D02 |
| TSConverter 的定位 | v3.0.0 寫「參考 TSConverter 並以 Rust 重構核心」。查證後 TSConverter 是 Python＋FFmpeg 的外殼 [R1]，沒有可移植的解封裝核心。本版只參考它的三段 fallback 策略與錯誤診斷分類；Rust remuxer 改由 crate 評估或自建（§6.1、§8.2） | D01 |
| Profile 與 Driver | 加入 `firmware_match`、`DashcamDriver` 能力抽象、路徑正規化、`container_format` 分流；所有社群取得的值改標待驗證 | D03, D04, D06, D20, D25, D29 |
| 介面契約 | 重寫 UniFFI 契約，型別完整定義、名稱與類別圖及循序圖一致；錯誤型別帶欄位；確定同步阻塞 API 與取消規則 | D08, D09, D10 |
| 執行緒與通道 | 控制通道與資料通道分離，Session 單一擁有者 | D14, D16 |
| 狀態機 | 新增 Session 與 TransferTask 狀態機圖 | D17 |
| 錄影安全 | 預設不暫停錄影；需要暫停時套用看門狗，live view 停錄也納入 | D07 |
| 失敗分支 | 活動圖與循序圖補上失敗、取消、斷線分支 | D18, D19 |
| 新增章節 | 平台政策與權限（§6.4）、安全與隱私（§6.5）、儲存空間（§6.6）、建置與發布（§7）、測試（§9） | D11, D12, D13, D23, D24, D26, D27 |
| 路線圖 | 新增 Phase 0 實機偵察；Phase 1 起即使用 TOML profile；時程改為估算 | D21, D28 |
| 編修 | 修正 v3.0.0 中的簡體字（U+4E0E）與對讀者的口語敘述；類別圖的播放器改為 Android 實作；元件圖的依賴方向改為「網路模組只回報給 Repository」 | D30 |

### 0.3 決策紀錄

修正：D02

| ID | 決策 | 理由 | 來源 |
| :-- | :-- | :-- | :-- |
| U1 | 保留 v3.0.0 原檔，新增 v3.1.0 與獨立的缺陷審查報告 | 保留可追溯性 | 使用者決策 |
| U2 | 本版只做 Android；iOS 列為未來版本 | iOS 的 AVPlayer 不支援 RTSP [R6]，原設計不可行 | 使用者決策 |
| U3 | 保留 Rust core＋UniFFI | 見 §1.2 的取捨與放棄條件 | 使用者決策 |
| U4 | 預設不暫停錄影；只有 profile 經實測證明必要時才暫停，並套用看門狗 | 暫停後若 App 閃退或斷線，記錄器可能長時間不錄影，屬安全風險 | 使用者決策 |
| U5 | 以使用者持有的 Caper S5+ 做 Phase 0 實機偵察 | 社群資料非官方，需實機定案 | 使用者決策 |
| U6 | v3.1.1 的範圍為 D31–D38，以及讓這些修正成立所必需的連帶規則 | 只修部分缺口會留下互相矛盾的規則 | 使用者決策（2026-12-31） |
| U7 | 新增 v3.1.1 檔案，v3.1.0、v3.0.0 與審查報告都不改動 | 保留可追溯性 | 使用者決策（2026-12-31） |
| U8 | 進入 live view 會停錄、但裝置無法查詢或控制錄影時，停用該機型的即時畫面，其他功能照常 | 無法確認能恢復錄影，就不讓它停錄 | 使用者決策（2026-12-31） |
| U9 | 規格文件以 git 管理，並發布到使用者指定的公開儲存庫 | 版本可比對、可復原 | 使用者決策（2026-12-31） |
| T1 | Rust 端對外提供同步阻塞 API，不使用 UniFFI async | 取消與恢復錄影需要確定的清理路徑；避免 future 被丟棄時無法執行清理 | 技術決策 |
| T2 | Profile 只用 TOML；本版只使用 App 內建 profile，熱更新延後 | 熱更新需要簽章、回滾與來源管理，超出本版範圍 | 技術決策 |
| T3 | 非 AAC 音訊不在 Rust 內轉碼：輸出無音軌 MP4 並回報 `audio_dropped` | 沒有成熟、授權合適的純 Rust AAC 編碼器 | 技術決策 |
| T4 | MP4 預設 moov 置於檔尾（單次寫入），faststart 為選項 | 存入相簿不需要 faststart；faststart 需要第二次寫入 | 技術決策 |
| T5 | 不讀取 Wi-Fi SSID；以 Driver 的 probe 確認連到的是預期裝置 | 讀取 SSID 需要定位權限 | 技術決策 |

---

## 1. 架構總覽

### 1.1 分層職責

修正：D36

| 分層 | 技術 | 職責 | 邊界原則 |
| :-- | :-- | :-- | :-- |
| Android 原生層 | Kotlin、Jetpack Compose、Media3、AndroidX | 1. 畫面、導覽與 ViewModel<br/>2. `NetworkBinder`：取得與綁定記錄器 Wi-Fi、取得閘道 IP<br/>3. `TransferService`：前景服務，持有長時間的傳輸任務<br/>4. `LivePlayerController`：以 Media3 ExoPlayer 播放 RTSP<br/>5. `MediaStoreExporter`：寫入系統相簿<br/>6. `TaskStore`：持久化任務狀態與各機型的 `paused_by_app` 旗標 | 系統 API（網路、服務、相簿、播放器）只在這一層呼叫 |
| 介接層 | UniFFI 0.32.x 產生的 Kotlin 綁定（經 JNA 呼叫） | 1. 型別轉換<br/>2. Rust panic 轉為 Kotlin `InternalException`（UniFFI 內建）<br/>3. 回呼介面（進度、暫停錄影前寫入旗標） | 不手寫邏輯；介面粗粒度，以「檔案」為單位呼叫 |
| Rust core（`udc-core`） | Rust stable | 1. Profile 解析與 Driver 選擇<br/>2. `DashcamDriver` 與 `NovatekHttpDriver`<br/>3. 控制通道佇列與 keepalive<br/>4. 下載引擎（Range 續傳）<br/>5. TS→MP4 remux 引擎<br/>6. 錄影暫停與恢復規則（`RecordingGuard`） | 不依賴任何 UI；不經 JNI 呼叫 Android API |

### 1.2 保留 Rust core 的取捨、iOS 延後說明與放棄條件

修正：D02

**決策**：依 U3 保留 Rust core＋UniFFI。

**保留的理由**

1. TS 檔來自外部裝置，是不可信的二進位輸入；以 Rust 解析可降低記憶體安全風險。
2. 協定、下載與 remux 邏輯可以在桌面以 `cargo test` 測試，不需要模擬器或實機。
3. 未來的 iOS 版可以共用這一層（AVFoundation 無法讀取 TS，iOS 版本來就需要自己的 remuxer，見 §10）。

**代價**

- 建置鏈較長：NDK、cargo-ndk、UniFFI bindgen、JNA（§7）。
- 需處理 16 KB 頁面對齊與 `.so` 體積（§7.2、§7.3）。
- 除錯需跨 Kotlin 與 Rust 兩種語言。

**未採用的對照方案**：純 Kotlin＋Media3 Transformer。Transformer 能做無損轉封裝，無法時會自動改為轉碼。若觸發下列放棄條件，這是第一個重新評估的方案。

**放棄條件（觸發時回到使用者決策，不自行切換）**

1. Phase 1 結束時，Rust remuxer 仍無法通過 §9 的必過樣本。
2. 16 KB 對齊或 JNA 相容問題在 Phase 1 內無法解決。
3. Phase 0 證實 Caper S5+ 只輸出 MP4，且規劃中沒有輸出 TS 的機型，remux 的價值大幅降低。

**iOS 延後**：本版只做 Android。v3.0.0 以 AVPlayer 播放 RTSP 的設計不可行（AVPlayer 不支援 RTSP），其他已查證的限制整理在 §10。

### 1.3 依賴方向與 FFI 邊界

修正：D30

```text
Compose 畫面 → ViewModel → SessionRepository → UniFFI 綁定 → Rust core
                               ↑        ↑
                  TransferService      NetworkBinder（只把 NetworkInfo 交給 SessionRepository）
```

- `NetworkBinder` 只把 `NetworkInfo`（閘道 IP、network handle）交給 `SessionRepository`，不直接呼叫 FFI（v3.0.0 的元件圖讓網路模組直接連到 FFI，本版修正）。
- 只有 `SessionRepository` 持有 UniFFI 物件；ViewModel 只訂閱狀態並送出命令。
- Rust 不經 JNI 回呼 Android API。唯一例外是 §6.4 的備案：Rust 以 NDK 的 C 函式 `android_setsocknetwork` 綁定 socket，這是 `libandroid` 的 C API，不是 JNI。
- 跨 FFI 的資料只有字串、小型 record 與 App 私有目錄的檔案路徑；不跨 FFI 傳送影像封包或解碼後的影格。
- 進度回呼最多每秒 10 次；階段轉換一定會回呼。

---

## 2. Profile 與 Driver

### 2.1 四階解析（firmware_match 與 fallback）

修正：D20

解析鏈：**品牌 → 機型 → Firmware Profile → Driver**。v3.0.0 的機型直接一對一指向一個 profile，沒有用到韌體版本；本版改為兩段解析：

1. **連線前**：使用者在 UI 選品牌與機型，取得該機型的候選 profile 清單 `profile_refs`（有順序）。
2. **連線後**：`probe()` 讀取韌體版本字串，依序比對每個候選 profile 的 `firmware_match`（正規表示式）。
   - 第一個符合、且不是 fallback 的 profile → `confidence = Matched`。
   - 只符合 `is_fallback = true` 的 profile → `confidence = Fallback`，UI 顯示「此韌體版本未經驗證，部分功能可能無法使用」。
   - 全部不符合 → `UnsupportedFirmware`。

```mermaid
flowchart LR
    B["品牌 brand_id"] --> M["機型 model_id"]
    M --> C["候選 profile 清單<br/>profile_refs（依序）"]
    C --> P{"probe 取得韌體版本<br/>逐一比對 firmware_match"}
    P -->|符合一般 profile| F["Firmware Profile<br/>confidence = Matched"]
    P -->|只符合 fallback profile| G["Fallback Profile<br/>confidence = Fallback"]
    P -->|全部不符合| E["UnsupportedFirmware"]
    F --> D["Driver 實作<br/>依 protocol_driver 選擇"]
    G --> D
```

### 2.2 DashcamDriver 抽象與 NovatekHttpDriver

修正：D37

Rust core 只依賴 `DashcamDriver` 介面與它回報的能力；Session、看門狗與狀態機都不寫死任何晶片的指令。具體的 CGI 指令與路徑只出現在 profile（§2.4）。

```rust
// 規格示意，非實作
pub trait DashcamDriver: Send + Sync {
    fn capabilities(&self) -> DriverCapabilities;
    fn probe(&self) -> Result<DeviceInfo, UdcError>;              // 確認連到的是預期裝置，並取得韌體版本
    fn list_media(&self) -> Result<Vec<RemoteMediaFile>, UdcError>;
    fn open_download(&self, file: &RemoteMediaFile, offset: u64) -> Result<DataStream, UdcError>;
    fn live_view_enter(&self) -> Result<LiveStreamInfo, UdcError>;
    fn live_view_exit(&self) -> Result<(), UdcError>;
    fn recording_state(&self) -> Result<RecordingState, UdcError>; // 可選能力
    fn set_recording(&self, on: bool) -> Result<(), UdcError>;     // 可選能力
    fn keepalive(&self) -> Result<(), UdcError>;
}
```

| 能力 | 意義 | 來源 |
| :-- | :-- | :-- |
| `has_recording_state` | 能查詢目前是否在錄影 | profile 是否定義 `recording_state` 指令 |
| `has_set_recording` | 能開關錄影 | profile 是否定義 `set_recording` 指令 |
| `pause_allowed` | 允許在下載時暫停錄影 | 必須同時具備上面兩項，且 profile `pause_recording_on_download = true` |
| `live_view_stops_recording` | 進入 live view 會讓裝置停錄；為 `true` 時套用 `RecordingGuard`（§6.3） | profile `live_view_enter_stops_recording` |
| `range_support` | HTTP Range 支援狀況 | profile `supports_range`，`PROBE` 時於第一次續傳實測 |
| `live_transport` | 即時畫面的傳輸方式 | profile `live_transport`；`live_view_stops_recording = true` 但缺 `has_recording_state` 或 `has_set_recording` 時，一律為 `None`（決策 U8） |

- `NovatekHttpDriver`：以 HTTP GET 送出 profile 定義的 CGI 指令，解析 XML 或 HTML 目錄回應。
- 擴充方式：其他晶片家族新增一個 `DashcamDriver` 實作，並在 profile 的 `protocol_driver` 指定。若 Phase 0 發現 Caper S5+ 不是 Novatek，就走這條路（§8.1 決策點）。

### 2.3 TOML schema 1.1 欄位表

修正：D04, D20, D25, D37

只使用 TOML（v3.0.0 的「TOML / JSON 雙格式」取消）。profile 檔隨 App 內建，由 Kotlin 讀出內容字串後傳給 `ProfileCatalog.from_toml`。載入時一律驗證；未知欄位、未知模板變數或不合法組合都回傳 `ProfileInvalid`；唯一的例外是下方 `live_view_enter_stops_recording` 的能力降級。

**頂層與品牌**

| 欄位 | 型別 | 必填 | 說明 |
| :-- | :-- | :-- | :-- |
| `schema_version` | string | 是 | 本版為 `"1.1.0"` |
| `brands[].brand_id`、`display_name` | string | 是 | 品牌 |
| `brands[].models[].model_id`、`display_name` | string | 是 | 機型 |
| `brands[].models[].profile_refs` | string 陣列 | 是 | 候選 profile，依序比對；最後一個通常是 fallback |

**`[profiles.<id>]`**

| 欄位 | 型別 | 預設 | 說明 |
| :-- | :-- | :-- | :-- |
| `protocol_driver` | string | 必填 | 目前只有 `"novatek_http"` |
| `firmware_match` | regex | 必填 | 比對 probe 取得的韌體版本 |
| `is_fallback` | bool | `false` | 是否為 fallback profile |
| `default_gateway` | string | 必填 | 系統取不到閘道時才使用 |
| `http_port` | int | `80` | |
| `container_format` | `"MP4"`／`"MPEG_TS"`／`"AUTO"` | `"AUTO"` | `AUTO` 依副檔名判斷；只有 MPEG-TS 會 remux |
| `live_transport` | `"RTSP"`／`"HTTP_MJPEG"`／`"NONE"` | `"RTSP"` | 本版只實作 RTSP；`HTTP_MJPEG` 時 UI 顯示不支援 |
| `supports_concurrent_rtsp` | bool | `false` | 能否同時拉前後兩路 |
| `pause_recording_on_download` | bool | `false` | 為 `true` 時必須同時定義 `recording_state` 與 `set_recording`，否則載入失敗 |
| `supports_range` | `"YES"`／`"NO"`／`"PROBE"` | `"PROBE"` | |
| `heartbeat_interval_s` | int | `5` | keepalive 間隔 |
| `heartbeat_during_transfer` | bool | `false` | 下載期間是否仍送 keepalive（`false` 時以資料流量視為連線活動） |
| `max_list_bytes` | int | `8388608` | 檔案清單回應的大小上限（§6.5） |

**`[profiles.<id>.endpoints]`**（路徑一律相對；主機固定為閘道）

| 欄位 | 說明 |
| :-- | :-- |
| `probe` | 確認裝置存在的指令 |
| `firmware_version` | 讀韌體版本 |
| `file_list` | 檔案清單；`file_list_format` 指定 `"NOVATEK_XML"` 或 `"HTML_INDEX"` |
| `recording_state` | 可選；查詢錄影狀態，另以 `recording_state_parser` 指定解析方式 |
| `set_recording` | 可選；含 `{state}` 模板 |
| `set_recording_values` | `{ on = "...", off = "..." }`，`{state}` 的實際值 |
| `download` | 下載路徑模板，通常為 `"{remote_path}"` |

**`[profiles.<id>.live]`**

| 欄位 | 說明 |
| :-- | :-- |
| `live_view_enter` | 進入 live view 的指令序列（陣列，依序送出） |
| `live_view_exit` | 對稱的離開序列；離開、切到其他模式時執行；重新連線後，若上次從 `LiveView` 進入 `Lost`（斷線或內部錯誤），或此機型有原因為 `LiveView` 的有效旗標，也會先執行一次（§5.1） |
| `live_view_enter_stops_recording` | 進入序列是否會讓裝置停錄；為 `true` 時套用 §6.3 看門狗。為 `true` 但未同時定義 `recording_state` 與 `set_recording` 時，不回 `ProfileInvalid`，而是把 `live_transport` 視為 `"NONE"` 並記錄警告，下載等其他功能照常（決策 U8） |
| `rtsp_front`、`rtsp_rear` | RTSP URL 模板；`rtsp_rear` 可為空 |

**`[profiles.<id>.media]`**

| 欄位 | 說明 |
| :-- | :-- |
| `path_style` | `"DOS_BACKSLASH"`（如 `A:\...`）或 `"URL"`，決定 §2.5 的正規化方式 |
| `front_rule`、`rear_rule` | 對正規化後路徑套用的 regex，可比對目錄或檔名尾碼 |
| `locked_rule` | 事件鎖定檔判斷 |
| `recorded_at_rule` | 從檔名擷取錄影時間的 regex（可選） |

### 2.4 Caper S5+ 範例 profile（值待實機驗證）

修正：D03, D29

以下 CGI 編號取自社群逆向資料 [R2]，RTSP 路徑格式取自同一來源；v3.0.0 的 `liveRTSP/av4`、`av5` 路徑只在某個不明裝置的紀錄中出現 [R4]，無法證實屬於 Caper，因此不再使用。所有值都要在 Phase 0 以實機確認。

```toml
schema_version = "1.1.0"

[[brands]]
brand_id = "caper"
display_name = "Caper"
models = [
    { model_id = "caper_s5_plus", display_name = "S5+（前後雙錄）", profile_refs = ["caper_s5p_v1", "novatek_generic_fallback"] },
]

[profiles.caper_s5p_v1]
protocol_driver = "novatek_http"            # 【待實機驗證：V09】晶片是否為 Novatek
firmware_match = "^CAPER.*S5.*$"            # 示意；以 Phase 0 讀到的版本字串改寫
default_gateway = "192.168.1.254"
container_format = "AUTO"                   # 【待實機驗證：V05】錄影檔是 TS 還是 MP4
live_transport = "RTSP"                     # 【待實機驗證：V06】即時畫面的編碼（H.264 或 H.265）
supports_concurrent_rtsp = false
pause_recording_on_download = false         # 【待實機驗證：V10】下載是否真的需要暫停錄影
supports_range = "PROBE"                    # 【待實機驗證：V07】
heartbeat_during_transfer = false           # 【待實機驗證：V08】

[profiles.caper_s5p_v1.endpoints]           # 【待實機驗證：V03】以下指令編號取自 [R2]
probe = "/?custom=1&cmd=3016"
firmware_version = "/?custom=1&cmd=3012"
file_list = "/?custom=1&cmd=3015&par=1"
file_list_format = "NOVATEK_XML"
recording_state = "/?custom=1&cmd=3014"
recording_state_parser = "NOVATEK_STATUS"
set_recording = "/?custom=1&cmd=2001&par={state}"
set_recording_values = { on = "1", off = "0" }
download = "{remote_path}"

[profiles.caper_s5p_v1.live]                # 【待實機驗證：V02】進入與離開序列、是否停錄
live_view_enter = ["/?custom=1&cmd=3001&par=1", "/?custom=1&cmd=2015&par=1"]
live_view_exit = ["/?custom=1&cmd=2015&par=0"]
live_view_enter_stops_recording = false
rtsp_front = "rtsp://{host}/xxx.mov"        # 【待實機驗證：V01】
rtsp_rear = ""

[profiles.caper_s5p_v1.media]               # 【待實機驗證：V04】路徑格式與前後鏡頭規則
path_style = "DOS_BACKSLASH"
front_rule = "(?i)(/front/|F\\.(mp4|ts|mov)$)"
rear_rule = "(?i)(/back/|/rear/|R\\.(mp4|ts|mov)$)"
locked_rule = "(?i)/(ro|event)/"

[profiles.novatek_generic_fallback]
protocol_driver = "novatek_http"
firmware_match = ".*"
is_fallback = true
default_gateway = "192.168.1.254"
container_format = "AUTO"
live_transport = "NONE"                      # fallback 不嘗試即時畫面
pause_recording_on_download = false

[profiles.novatek_generic_fallback.endpoints]
probe = "/?custom=1&cmd=3016"
firmware_version = "/?custom=1&cmd=3012"
file_list = "/?custom=1&cmd=3015&par=1"
file_list_format = "NOVATEK_XML"
download = "{remote_path}"

[profiles.novatek_generic_fallback.media]
path_style = "DOS_BACKSLASH"
front_rule = "(?i)F\\.(mp4|ts|mov)$"
rear_rule = "(?i)R\\.(mp4|ts|mov)$"
locked_rule = "(?i)/(ro|event)/"
```

- v3.0.0 列出的 Mio、VIOFO、70邁 等品牌，其晶片與協定都未查證。本版不提供這些品牌的範例 profile；新增方式見 §8.4（先做與 Phase 0 相同的偵察，再以診斷匯出工具蒐集資料）。

### 2.5 模板變數與路徑正規化

修正：D06, D20

**模板變數**（只允許下列變數，其他一律載入失敗）

| 變數 | 值 | 處理 |
| :-- | :-- | :-- |
| `{host}` | 閘道 IP | 由 `NetworkInfo.gateway_ip` 帶入 |
| `{port}` | `http_port` | |
| `{state}` | `set_recording_values.on` 或 `off` | |
| `{remote_path}` | 正規化後的遠端路徑 | 逐段 percent-encode |

組出的 URL 主機必須等於閘道 IP；不跟隨任何 HTTP 轉址。

**路徑正規化**（輸入為檔案清單中的路徑，例如 Novatek XML 可能回傳 `A:\...` 格式）

1. `path_style = "DOS_BACKSLASH"` 時去掉開頭的磁碟代號（`^[A-Za-z]:`），並把 `\` 換成 `/`。
2. 合併連續的 `/`，確保以 `/` 開頭。
3. 任何一段為 `.`、`..`，或含控制字元、NUL，就丟棄該筆並記錄 `InvalidRemotePath`。
4. 產出 `remote_path`（保留大小寫，用於下載 URL）與 `local_name`（只取檔名，非 `[A-Za-z0-9._-]` 的字元換成 `_`，長度上限 120 字元）。
5. 以不分大小寫的 `front_rule`、`rear_rule` 判斷鏡頭；都不符合為 `Unknown`；兩者都符合視為 profile 錯誤，由 profile 單元測試攔截。

---

## 3. 元件與活動

### 3.1 元件圖

```mermaid
flowchart TB
    subgraph AndroidLayer["Android 原生層（Kotlin / Jetpack Compose）"]
        UI["Compose 畫面與 ViewModel"]
        Repo["SessionRepository<br/>Application 範圍，唯一持有 Session"]
        Net["NetworkBinder<br/>ConnectivityManager"]
        Svc["TransferService<br/>前景服務 dataSync / mediaProcessing"]
        Player["LivePlayerController<br/>Media3 ExoPlayer RTSP"]
        Exporter["MediaStoreExporter"]
        Store["TaskStore<br/>任務狀態與 paused_by_app 旗標"]
    end
    subgraph BridgeLayer["介接層（UniFFI 產生的 Kotlin 綁定，經 JNA）"]
        FFI["udc_core 綁定"]
    end
    subgraph RustLayer["Rust core（udc-core）"]
        Cat["ProfileCatalog"]
        Sess["DashcamSession"]
        Ctl["ControlChannel<br/>單一佇列，緊急請求可搶先"]
        Drv["DashcamDriver<br/>NovatekHttpDriver"]
        Dl["DownloadEngine<br/>獨立資料連線，Range 續傳"]
        Remux["RemuxEngine<br/>TS 轉 MP4"]
        Guard["RecordingGuard<br/>暫停與恢復規則"]
    end
    UI --> Repo
    Svc --> Repo
    Repo --> Net
    Repo --> Store
    Repo --> FFI
    Svc --> Exporter
    Svc --> Store
    UI --> Player
    Repo -.->|LiveStreamInfo| Player
    FFI --> Cat
    FFI --> Sess
    FFI --> Remux
    Cat --> Drv
    Sess --> Ctl
    Sess --> Dl
    Sess --> Guard
    Sess --> Remux
    Ctl --> Drv
    Dl --> Drv
```

### 3.2 執行緒與通道模型

修正：D10, D14, D16, D32, D34, D36

**擁有權**

- `SessionRepository` 是 Application 範圍的單例，同一時間最多持有一個 `DashcamSession`。
- `TransferService` 執行期間持有對 `SessionRepository` 的參考；傳輸任務屬於服務，不屬於任何 ViewModel。
- ViewModel 的 `onCleared()` 只取消畫面層的工作，不取消傳輸（v3.0.0 把取消綁在 `onCleared()`，會讓使用者離開畫面就中斷下載）。

**通道**

| 通道 | 用途 | 規則 |
| :-- | :-- | :-- |
| 控制通道 | probe、清單、錄影狀態、錄影開關、live view 指令、keepalive | Rust 內單一 FIFO 佇列、單一工作執行緒；一次只送一個請求。緊急請求（恢復錄影）插到佇列最前面，並 shutdown 其他呼叫者進行中的非緊急請求（例如 keepalive）；進行中與尚未送出的非緊急請求都以 `Cancelled(Preempted)` 失敗。`cancel()` 會中斷該次 `transfer()` 進行中或排隊中的控制請求（§4.4），不依賴緊急請求 |
| 資料通道 | 檔案下載 | 每個下載使用獨立的 TCP 連線，不經控制佇列；由下載執行緒持有 socket，取消路徑可直接 shutdown |

- keepalive 執行緒每 `heartbeat_interval_s` 秒經控制通道送一次 keepalive；有下載進行且 `heartbeat_during_transfer = false` 時暫停 keepalive，以資料流量視為連線活動。裝置是否能在下載時同時處理 CGI 請求，列為 V08。
- live view 與傳輸互斥（§5.4）：進入其中一個狀態時，另一個入口在 UI 上停用，Rust 端也會拒絕（`DeviceBusy`）。Session 為 `Recovering` 時，兩者都不接受。
- **批次下載**：需要呼叫 `transfer()` 的任務只在 Session 為 `Ready` 且機型相同時開始，否則留在 `Queued` 等待；只需獨立 remux 或匯出的任務不需要連線，不受此限。判斷方式見 §5.5 的「取用佇列」。

**Kotlin 端**

- 所有阻塞的 FFI 呼叫都在 `Dispatchers.IO` 執行。
- 回呼在 Rust 的工作執行緒上觸發；Kotlin 只更新 `StateFlow`，不得在回呼中同步呼叫同一個 Session 的方法（避免死結）。`on_progress` 的處理時間不超過 50 ms；`before_pause` 必須同步寫入旗標後才返回，不受此限。

| 執行緒 | 擁有者 | 工作 |
| :-- | :-- | :-- |
| 控制通道工作執行緒 | `DashcamSession` | 依序送出控制請求 |
| keepalive 執行緒 | `DashcamSession` | 定時送 keepalive |
| 下載執行緒 | `transfer()` 呼叫端（Kotlin 的 IO 執行緒） | 讀資料通道、寫 `.part`、呼叫進度回呼 |
| remux | 同上 | 讀 TS、寫 MP4 |

### 3.3 活動圖

修正：D18, D31, D32, D37, D38

```mermaid
flowchart TD
    Start(["開啟 App"]) --> Load["SessionRepository 呼叫 from_toml<br/>載入內建 profile"]
    Load -->|失敗| ErrProfile["顯示「內建設定檔錯誤」並記錄"] --> EndErr(["結束"])
    Load -->|成功| Select["1. 選擇品牌與機型"]
    Select --> Guide["2. 連線說明頁<br/>密碼提示，提醒系統詢問時選「保持連線」"]
    Guide --> Panel["開啟 Settings.Panel.ACTION_WIFI"]
    Panel --> Wait{"15 秒內取得 Wi-Fi 網路？"}
    Wait -->|否| WifiErr["提示「未偵測到 Wi-Fi 連線」"] --> Guide
    Wait -->|是| Bind["bindProcessToNetwork<br/>取得閘道 IP"]
    Bind --> Probe{"create_session 與 probe 成功？"}
    Probe -->|否| ProbeErr["提示「連到的網路不是此機型或沒有回應」"] --> Guide
    Probe -->|是| Flag{"此機型有未逾 24 小時的旗標？"}
    Flag -->|否| Hub{"3. 模式選擇"}
    Flag -->|是| Restore["Recovering：恢復錄影並確認兩次<br/>失敗時保留旗標並顯示常駐警示"] --> CUsable
    Hub -->|即時畫面| Live["4A. enter_live_view"]
    Live --> LiveIn{"進入成功？"}
    LiveIn -->|否| LiveInErr["顯示對應錯誤<br/>例如「無法確認錄影狀態，未開始」"] --> Flag2
    LiveIn -->|是| LiveOk{"Media3 播放成功？"}
    LiveOk -->|否| LiveErr["提示「格式不支援或串流失敗」"] --> LiveExit
    LiveOk -->|是| Watch["觀看畫面"] --> LiveExit["exit_live_view"]
    LiveExit --> Flag2{"返回後的 Session 與旗標"}
    Flag2 -->|仍可用，有有效旗標| Restore
    Flag2 -->|仍可用，沒有有效旗標| Hub
    Flag2 -->|進入 Lost 或 Closed| Reconn["依 5.4 重新連線、重建或結束"]
    Hub -->|影像紀錄| List["4B. list_media"]
    List -->|SD 卡異常| SdErr["提示 SD 卡狀態"] --> Hub
    List -->|清單為空| Empty["提示「沒有影片」"] --> Hub
    List -->|成功| Pick["選擇影片"]
    Pick --> Stage["判斷續做階段並刪除不可沿用的檔案"]
    Stage -->|已發布到相簿| Done
    Stage -->|其他| Space{"剩餘空間足夠？"}
    Space -->|否| Interrupted["Interrupted：保留可沿用的檔案<br/>提示原因"]
    Space -->|需要下載| Transfer["TransferService 執行 transfer<br/>下載，必要時 remux"]
    Space -->|TS 已完整| RemuxOnly["remux_ts_to_mp4"]
    Space -->|成品已存在| Export["寫入 MediaStore（IS_PENDING）"]
    Transfer --> TFlag{"返回後仍有有效旗標<br/>且 Session 未進入 Lost 或 Closed？"}
    TFlag -->|是| TRestore["Recovering：恢復錄影並確認兩次<br/>失敗時保留旗標並顯示常駐警示"] --> TResult{"transfer 的結果"}
    TFlag -->|否| TResult
    TResult -->|成功| Export
    TResult -->|可續做的錯誤| Interrupted
    TResult -->|不可續做的錯誤| Failed["Failed：提示原因"]
    TResult -->|使用者取消| Cleanup["清理工作檔與未發布的相簿項目"]
    RemuxOnly -->|成功| Export
    RemuxOnly -->|可續做的錯誤| Interrupted
    RemuxOnly -->|不可續做的錯誤| Failed
    RemuxOnly -->|使用者取消| Cleanup
    Failed --> Cleanup
    Interrupted --> Retry{"使用者選擇"}
    Retry -->|重試| Stage
    Retry -->|放棄| Cleanup
    Cleanup --> CUsable{"Session 仍可用？"}
    CUsable -->|是| Hub
    CUsable -->|否| Reconn
    Export -->|失敗或中斷| Interrupted
    Export -->|使用者取消| Cleanup
    Export -->|成功| Done(["提示「已存到相簿」"])
```

- 「有效旗標」的定義與恢復規則見 §6.3；`transfer()` 或 `exit_live_view()` 返回後（不論成功或失敗），以及 `enter_live_view` 失敗時，只要有效旗標仍在，Session 都先進入 `Recovering`，才接受下一個操作。`enter_live_view` 成功時維持 `LiveView`，旗標保留到離開為止。例外是斷線或內部錯誤（進入 `Lost`）與 `shutdown()`（進入 `Closed`）：呼叫返回後不進入 `Recovering`，也不再另送恢復指令，旗標保留並立即警示（§5.4）。`transfer()` 返回前在 `critical` 區塊內的恢復嘗試不受此影響，仍依 §4.4。進入 `Lost` 或 `Closed` 後的去向以 §5.4 為準，不直接回到模式選擇。
- 圖中把 `Recovering` 與之後的匯出、清理畫成依序執行；匯出與清理不需要連線，實作時可以與 `Recovering` 同時進行。
- 錯誤屬於「可續做」或「不可續做」，依 §4.3 的「任務去向」；續做階段的判斷依 §5.5。

---

## 4. 靜態結構

### 4.1 類別圖

修正：D08, D30, D32, D33, D36, D38

- `UdcFfi` namespace 內的類別與方法就是 §4.2 介面契約在 Kotlin 端的樣子（UniFFI 把 snake_case 轉為 camelCase）。
- 播放器改為 Android 實作（Media3 ExoPlayer）；`LensViewMode`（前、後、雙鏡）只是 Kotlin 端的畫面列舉，不跨 FFI。
- **Kotlin 端的錯誤名稱**：UniFFI 會把結尾的 `Error` 換成 `Exception`，因此 `UdcError` 在 Kotlin 是 `UdcException`，變體 `IoError` 是 `UdcException.IoException`；其他變體名稱不變。本文的 `UdcError.X` 一律指 UDL 名稱。
- `MediaStoreExporter.export` 的 `onInserted` 在插入相簿項目之後、開始複製之前同步呼叫，參數是該項目的 URI；呼叫端在其中把 URI 寫入 `TaskStore`，返回後才開始複製。`onInserted` 拋出例外，或匯出未發布就結束時，由 `export` 自己刪除該項目再拋出例外，呼叫端接著清除記錄的 URI（§5.5）。
- `DashcamSession` 的 Kotlin 類別另有 UniFFI 自動產生的 `close()`（釋放物件），不在圖中列出，也不可在 UDL 中重複定義。

```mermaid
classDiagram
    direction LR
    namespace AndroidApp {
        class SessionRepository {
            -DashcamSession session
            +connect(modelId: String) DeviceInfo
            +startTransfer(file: RemoteMediaFile)
        }
        class NetworkBinder {
            +awaitDashcamNetwork(timeoutMs: Long) NetworkInfo
            +unbind()
        }
        class TransferService {
            +onStartCommand()
            +onTimeout(startId: Int, fgsType: Int)
        }
        class LivePlayerController {
            -ExoPlayer frontPlayer
            -ExoPlayer rearPlayer
            +play(info: LiveStreamInfo, mode: LensViewMode)
            +release()
        }
        class MediaStoreExporter {
            +export(path: String, recordedAt: Long, cancel: CancellationSignal, onInserted: InsertedCallback) Uri
        }
        class TaskStore {
            +savePausedFlag(modelId: String, flag: PausedFlag) Boolean
            +pausedFlags() List~PausedFlag~
            +clearPausedFlag(modelId: String)
            +markCancelRequested(taskId: String)
        }
    }
    namespace UdcFfi {
        class ProfileCatalog {
            +fromToml(tomlContent: String) ProfileCatalog
            +brands() List~BrandItem~
            +createSession(modelId: String, network: NetworkInfo) DashcamSession
        }
        class DashcamSession {
            +probe() DeviceInfo
            +listMedia() List~RemoteMediaFile~
            +enterLiveView(guard: PauseGuard) LiveStreamInfo
            +exitLiveView()
            +health() SessionHealth
            +recordingState() RecordingState
            +restoreRecordingIfNeeded(pausedByApp: Boolean) Boolean
            +transfer(request: TransferRequest, listener: ProgressListener, guard: PauseGuard, token: CancellationToken) TransferResult
            +shutdown()
        }
        class CancellationToken {
            +cancel(reason: CancelReason)
            +isCancelled() Boolean
        }
        class ProgressListener {
            <<callback>>
            +onProgress(progress: TransferProgress)
        }
        class PauseGuard {
            <<callback>>
            +beforePause(reason: PauseReason) Boolean
        }
        class UdcCoreFunctions {
            <<namespace functions>>
            +remuxTsToMp4(inputPath: String, outputPath: String, options: RemuxOptions, listener: ProgressListener, token: CancellationToken) RemuxReport
        }
    }
    namespace RustCore {
        class DashcamDriver {
            <<trait>>
            +capabilities() DriverCapabilities
            +probe() DeviceInfo
            +listMedia() List~RemoteMediaFile~
            +openDownload(file: RemoteMediaFile, offset: u64) DataStream
            +liveViewEnter() LiveStreamInfo
            +liveViewExit()
            +recordingState() RecordingState
            +setRecording(on: bool)
            +keepalive()
        }
        class NovatekHttpDriver
        class ControlChannel {
            +submit(req: ControlRequest) ControlResponse
            +submitUrgent(req: ControlRequest) ControlResponse
        }
        class DownloadEngine {
            +download(file: RemoteMediaFile, dest: PathBuf, token: CancellationToken) PathBuf
        }
        class RemuxEngine {
            +remux(input: PathBuf, output: PathBuf, options: RemuxOptions) RemuxReport
        }
        class RecordingGuard {
            +pauseIfRecording(guard: PauseGuard, reason: PauseReason) bool
            +restore(maxAttempts: u32) bool
        }
    }
    SessionRepository --> NetworkBinder
    SessionRepository --> TaskStore
    SessionRepository --> ProfileCatalog
    SessionRepository --> DashcamSession
    SessionRepository ..|> PauseGuard
    PauseGuard ..> TaskStore
    RecordingGuard --> PauseGuard
    TransferService --> SessionRepository
    TransferService --> MediaStoreExporter
    LivePlayerController ..> SessionRepository
    ProfileCatalog --> DashcamDriver
    DashcamSession --> ControlChannel
    DashcamSession --> DownloadEngine
    DashcamSession --> RecordingGuard
    DashcamSession --> RemuxEngine
    UdcCoreFunctions --> RemuxEngine
    NovatekHttpDriver ..|> DashcamDriver
    ControlChannel --> DashcamDriver
```

### 4.2 UniFFI 介面契約（UDL）

修正：D08, D32, D33, D36, D38

- 這是規格的唯一來源；實作可改用 UniFFI proc-macro，但產生的 Kotlin API 必須與此一致。
- 相較 v3.0.0：補上所有型別定義；目錄改為 `ProfileCatalog` 物件，Session 由它建立（不再依賴全域狀態）；取消、進度、錯誤的名稱全文一致；新增錄影恢復、live view 離開、關閉等 API；階段改為列舉。
- 相較 v3.1.0：新增 `PauseGuard` 與 `PauseReason`；`ProgressListener` 宣告錯誤；新增 `CallbackFailed`、`SessionClosed` 與進度階段 `RestoreFailed`；`TransferRequest` 不再傳入續傳位置；以 `shutdown()` 取代自訂的關閉方法；新增 `health()`，讓 Kotlin 得知背景執行緒的失敗。

```idl
namespace udc_core {
    [Throws=UdcError]
    RemuxReport remux_ts_to_mp4(string input_path, string output_path, RemuxOptions options, ProgressListener listener, CancellationToken token);

    string core_version();
};

dictionary BrandItem {
    string brand_id;
    string display_name;
    sequence<ModelItem> models;
};

dictionary ModelItem {
    string model_id;
    string display_name;
};

dictionary NetworkInfo {
    string gateway_ip;
    u64? network_handle;
};

enum ProfileConfidence { "Matched", "Fallback" };

enum RangeSupport { "Supported", "Unsupported", "Unknown" };

enum LiveTransport { "Rtsp", "HttpMjpeg", "None" };

dictionary DriverCapabilities {
    boolean has_recording_state;
    boolean has_set_recording;
    boolean pause_allowed;
    boolean live_view_stops_recording;
    RangeSupport range_support;
    LiveTransport live_transport;
};

dictionary DeviceInfo {
    string firmware_version;
    string resolved_profile_id;
    ProfileConfidence confidence;
    DriverCapabilities capabilities;
};

enum LensPosition { "Front", "Rear", "Unknown" };

enum ContainerFormat { "Mp4", "MpegTs" };

enum RecordingState { "Recording", "Stopped", "Unknown" };

dictionary RemoteMediaFile {
    string remote_path;
    string local_name;
    u64 size_bytes;
    LensPosition lens;
    ContainerFormat container;
    boolean locked;
    i64? recorded_at_epoch_s;
};

dictionary LiveStreamInfo {
    string front_url;
    string? rear_url;
    boolean supports_concurrent;
};

enum SessionHealth { "Healthy", "KeepaliveFailing", "Broken" };

enum PauseReason { "Download", "LiveView" };

enum TransferPhase { "Pausing", "Downloading", "Resuming", "RestoreFailed", "Remuxing", "Completed" };

dictionary TransferProgress {
    TransferPhase phase;
    u64 processed_bytes;
    u64 total_bytes;
};

dictionary TransferRequest {
    RemoteMediaFile file;
    string work_dir;
    string output_path;
};

dictionary RemuxOptions {
    boolean faststart;
    u32 io_buffer_kib;
};

dictionary RemuxReport {
    u64 video_samples;
    u64 audio_samples;
    u64 duration_ms;
    boolean audio_dropped;
    u32 discontinuities;
    u32 resync_events;
    boolean truncated_tail;
};

dictionary TransferResult {
    string output_path;
    ContainerFormat source_container;
    boolean remuxed;
    RemuxReport? remux_report;
    boolean recording_paused;
    boolean recording_restored;
};

enum CancelReason { "User", "ServiceTimeout", "NetworkLost", "Preempted" };

[Error]
interface UdcError {
    ProfileInvalid(string detail);
    UnsupportedFirmware(string firmware_version);
    NetworkUnavailable(string detail);
    NetworkTimeout(string operation);
    DeviceUnreachable(string detail);
    UnexpectedDevice(string detail);
    DeviceCommandRejected(string command, u16 http_status);
    DeviceBusy(string detail);
    SdCardUnavailable(string detail);
    RangeNotSupported(u64 requested_offset);
    SizeMismatch(u64 expected, u64 actual);
    LocalStorageFull(u64 required_bytes, u64 available_bytes);
    IoError(string detail);
    InvalidRemotePath(string path);
    UnsupportedCodec(string codec);
    TsStreamCorrupted(string detail);
    MissingParameterSets(string detail);
    PauseNotAllowed(string detail);
    RecordingRestoreFailed(string detail);
    CallbackFailed(string detail);
    SessionClosed(string detail);
    Cancelled(CancelReason reason);
};

callback interface ProgressListener {
    [Throws=UdcError]
    void on_progress(TransferProgress progress);
};

callback interface PauseGuard {
    [Throws=UdcError]
    boolean before_pause(PauseReason reason);
};

interface CancellationToken {
    constructor();
    void cancel(CancelReason reason);
    boolean is_cancelled();
};

interface ProfileCatalog {
    [Name=from_toml, Throws=UdcError]
    constructor(string toml_content);
    sequence<BrandItem> brands();
    [Throws=UdcError]
    DashcamSession create_session(string model_id, NetworkInfo network);
};

interface DashcamSession {
    [Throws=UdcError]
    DeviceInfo probe();
    [Throws=UdcError]
    sequence<RemoteMediaFile> list_media();
    [Throws=UdcError]
    LiveStreamInfo enter_live_view(PauseGuard guard);
    [Throws=UdcError]
    void exit_live_view();
    [Throws=UdcError]
    RecordingState recording_state();
    [Throws=UdcError]
    boolean restore_recording_if_needed(boolean paused_by_app);
    [Throws=UdcError]
    TransferResult transfer(TransferRequest request, ProgressListener listener, PauseGuard guard, CancellationToken token);
    SessionHealth health();
    void shutdown();
};
```

**呼叫規則**

- `ProfileCatalog` 在 App 啟動時建立一次；`create_session` 不連線，第一個連線動作是 `probe()`。
- `transfer()` 一次處理一個檔案：下載、需要時暫停與恢復錄影、需要時 remux，最後輸出到 `output_path`（App 私有目錄）。寫入相簿由 Kotlin 端的 `MediaStoreExporter` 負責。
- **工作檔**：每個任務使用獨立的 `work_dir`，檔名固定如下；都在寫完並驗證後才原子改名，因此檔案存在就代表該階段已完成。

| 檔案 | 意義 | 建立者 |
| :-- | :-- | :-- |
| `source.part` | 下載中 | `transfer()` |
| `source.ts` | TS 已下載完成並通過大小驗證 | `transfer()` |
| `output.mp4.tmp` | remux 中 | `transfer()` 或 `remux_ts_to_mp4` |
| `output.mp4`（即 `output_path`） | 成品；來源為 MP4 時由 `source.part` 直接改名 | `transfer()` 或 `remux_ts_to_mp4` |

- **`TransferResult` 的錄影欄位**：`recording_paused` 表示本次送出過暫停指令。`recording_restored` 只有在本次送出過暫停指令、**且**已確認恢復錄影時才是 `true`；本次沒有送出過暫停指令時，兩者都是 `false`，因此不會誤清先前留下的旗標。
- **續傳位置**由 `transfer()` 依 `source.part` 的實際大小決定，Kotlin 不傳入：小於 `size_bytes` 時以 Range 續傳；等於時不發下載請求，也不查詢錄影狀態、不呼叫 `before_pause`、不停錄，直接改名並進入下一階段；過大或不存在時從 0 下載。
- `remux_ts_to_mp4` 可單獨呼叫，不需要連線或 Session，用於「`source.ts` 已存在、但 remux 被中斷」的任務重試；成功後由 Kotlin 刪除 `source.ts`。由 `transfer()` 執行 remux 時，成功後由 Rust 刪除。
- `exit_live_view()`：送出 profile 的離開序列；沒有定義離開序列時不做事。目前不在 live view 時也可以呼叫，用於重新連線後的清理（§5.1）。
- `restore_recording_if_needed(paused_by_app)`：參數為 `false` 時不做事並回傳 `false`。為 `true` 時先查詢錄影狀態：已在錄影就回傳 `true`；停錄、`Unknown` 或查詢失敗時送出開啟指令再查詢。最多 3 次、每次 1.5 s（初始值）；仍無法確認時一律拋出 `RecordingRestoreFailed`。可以安全地重複呼叫。
- `PauseGuard.before_pause(reason)`：Rust 在送出會停錄的指令之前呼叫。Kotlin 必須把旗標同步寫入儲存裝置後才返回，並直接回傳寫入結果，例如 `SharedPreferences.Editor.commit()` 的回傳值（不可用 `apply()`；`commit()` 失敗時是回傳 `false`，不會拋出例外）。**只有回傳 `true` 才會送出指令**；規則見 §6.2。
- `health()`：回傳 Session 的本機狀態，立即返回，不送網路請求、不經控制通道、不拋出錯誤。Repo 在 `Ready` 與 `LiveView` 時每 5 s 查詢一次（初始值），因為閒置時沒有其他呼叫可以回報背景執行緒的失敗。
  - `KeepaliveFailing`：keepalive 已連續失敗 3 次以上；之後任何控制請求成功就歸零，回到 `Healthy`。其他 API 仍可呼叫。
  - `Broken`：Rust 自建的執行緒 panic，或已呼叫 `shutdown()`；不會再恢復，其他 API 都回傳 `SessionClosed`。
- `shutdown()`：結束 Session。中斷進行中的呼叫，最多等待 2 s：`transfer()` 等同收到 `cancel(ServiceTimeout)`，依 §4.4 嘗試恢復錄影後回傳 `Cancelled`；其他呼叫回傳 `SessionClosed`。接著停止 keepalive 與控制通道執行緒。可以重複呼叫；不可在回呼中呼叫。之後呼叫任何 API 都回傳 `SessionClosed`（`health()` 除外，回傳 `Broken`）。
- **釋放順序**：先呼叫 `shutdown()`，再呼叫 UniFFI 自動產生的 `close()`。只呼叫 `close()` 或使用 `use {}` 時，由 Rust 的 `Drop` 執行同一套停止流程作為保底，但不應依賴它。其他 UniFFI 物件使用完以 `close()` 或 `use {}` 釋放。

### 4.3 錯誤型別

修正：D09, D31, D36

「任務去向」是 `transfer()` 或 `remux_ts_to_mp4` 遇到該錯誤時，TransferTask（§5.5）要進入的狀態。**匯出階段不適用此欄**：除了使用者取消進入 `Cleanup`，匯出遇到任何錯誤都進入 `Interrupted` 並保留 `output.mp4`。`Interrupted` 保留工作檔、可以續做；`Failed` 之後會清理工作檔，重試等於建立新任務。

| 錯誤 | 發生時機 | UI 處理 | 可重試 | 任務去向 |
| :-- | :-- | :-- | :-- | :-- |
| `ProfileInvalid` | 內建 profile 解析或驗證失敗 | 顯示內部錯誤，記錄 detail | 否 | 不適用（連線前） |
| `UnsupportedFirmware` | 韌體版本沒有任何 profile 符合 | 顯示「此韌體不支援」與版本字串 | 否 | 不適用（連線階段） |
| `NetworkUnavailable` | 沒有綁定的 Wi-Fi 網路 | 回到連線說明頁 | 是 | `Interrupted` |
| `NetworkTimeout` | 連線或讀取逾時（§4.4） | 提示重試 | 是 | `Interrupted` |
| `DeviceUnreachable` | probe 無回應，或下載中連線提早結束 | 提示「連到的網路沒有回應」；下載中則提示連線中斷 | 是 | `Interrupted` |
| `UnexpectedDevice` | probe 有回應但不是預期格式 | 提示「這不是所選機型」 | 否 | 不適用（連線階段） |
| `DeviceCommandRejected` | 裝置回傳錯誤狀態碼或錯誤內容 | 顯示指令與狀態碼 | 視情況 | `Failed` |
| `DeviceBusy` | live view 與傳輸互斥、`Recovering` 期間、裝置忙碌 | 提示稍後再試 | 是 | `Interrupted` |
| `SdCardUnavailable` | 裝置回報沒有 SD 卡或卡片異常 | 顯示 SD 卡狀態 | 否 | `Failed` |
| `RangeNotSupported` | 需要續傳但裝置不支援 Range | 內部處理：改為從頭下載 | 是 | 不適用（Rust 內部處理） |
| `SizeMismatch` | 收到的資料超過 `size_bytes`、伺服器宣告的總長度與清單不符，或 `size_bytes` 為 0（空檔不下載） | 提示檔案大小異常 | 是（從頭開始） | `Failed` |
| `LocalStorageFull` | 事前檢查空間不足（§6.6），或寫入途中空間用盡 | 顯示需要與可用空間 | 是（清出空間後續做） | `Interrupted` |
| `IoError` | 本機檔案讀寫失敗（空間用盡除外），或 `transfer()`、`remux_ts_to_mp4` 內部 panic（§6.2） | 顯示 detail | 視情況 | `Failed` |
| `InvalidRemotePath` | 遠端路徑不合法（§2.5） | 該檔不列出 | 否 | `Failed` |
| `UnsupportedCodec` | 視訊編碼不是 H.264／H.265（參數集中途改變不屬於此類，依 §6.1 第 9 項輸出截短的影片） | 提示「不支援的影片格式」 | 否 | `Failed` |
| `TsStreamCorrupted` | TS 嚴重損壞（§6.1） | 提示檔案損壞 | 否 | `Failed` |
| `MissingParameterSets` | 找不到 SPS／PPS（或 VPS） | 提示檔案損壞 | 否 | `Failed` |
| `PauseNotAllowed` | 需要停錄，但裝置回報的錄影狀態為 `Unknown`（查詢本身失敗時，回傳原本的網路錯誤） | 提示「無法確認錄影狀態，未開始」 | 是 | `Interrupted` |
| `RecordingRestoreFailed` | `restore_recording_if_needed` 無法確認已在錄影 | 常駐警示「行車記錄器可能未在錄影」，附「重試恢復」 | 是 | 不適用（只由恢復 API 拋出，不影響任務） |
| `CallbackFailed` | `before_pause` 沒有回傳 `true`（回傳 `false` 或拋出錯誤）；此時沒有送出停錄指令 | 提示「無法記錄錄影狀態，未開始」 | 是（從頭開始） | `Failed` |
| `SessionClosed` | `shutdown()` 之後呼叫 API、`shutdown()` 中斷了 `transfer()` 以外的呼叫，或 Rust 自建的執行緒 panic（§6.2） | 內部 panic：自動重建連線一次，失敗則回到連線說明頁（§5.4）；`shutdown()` 造成的：不重建、不提示 | 是 | `Interrupted` |
| `Cancelled(reason)` | `User`、`ServiceTimeout`、`NetworkLost`、`Preempted` | 依原因顯示或靜默 | 依原因 | `User` → `Cleanup`；其他 → `Interrupted` |

- 使用者要求取消時，Repo 先把 `cancel_requested` 寫入 `TaskStore`，再呼叫 `cancel(User)`。有此標記的任務一律進入 `Cleanup`，即使之後的斷線或逾時把取消原因改成 `NetworkLost` 或 `ServiceTimeout`。唯一的例外是相簿項目已經發布：以 `Completed` 為準，影片保留。
- `Preempted` 只發生在 keepalive、清單等非緊急請求，不會出現在 `transfer()`（§4.4）；表中的去向是防禦性規定。

### 4.4 取消、逾時與進度

修正：D10, D34, D36

- **同步阻塞 API**（決策 T1）：Kotlin 在 `Dispatchers.IO` 呼叫；協程被取消時以 `invokeOnCancellation` 呼叫 `token.cancel(...)`，原因依 `cancel_requested` 決定：使用者要求取消（已寫入標記，§4.3）用 `User`；其他情況（例如服務停止、協程範圍結束）用 `ServiceTimeout`，保留可續做的檔案。
- **逾時**：連線逾時 3 s、讀取逾時 5 s（初始值，Phase 2 依實測調整）。
- **取消的範圍**：`cancel()` 在 0.5 s 內中斷本次 `transfer()` 正在等待的一切：shutdown 資料 socket，並中斷進行中或排隊中的控制請求（錄影狀態查詢、暫停指令）。下載迴圈另外每讀取 256 KiB 以內檢查一次 token。
- **恢復次數與返回上限**：只要送出過暫停指令，返回前就必須嘗試恢復錄影（§6.3）。一次恢復嘗試＝送出開啟指令＋查詢確認，合計最多 1.5 s。

| 結束原因 | 恢復嘗試 | 從 `cancel()` 到 `transfer()` 返回的上限 |
| :-- | :-- | :-- |
| 未送出過暫停指令（任何取消原因） | 0 | 1 s |
| 下載完成，或一般錯誤 | 最多 3 次 | 不適用（不是取消） |
| `Cancelled(User)` | 最多 3 次 | 5 s（0.5 s＋4.5 s）；UI 立即顯示「取消中，正在恢復錄影」 |
| `Cancelled(ServiceTimeout)` | 1 次 | 2 s（0.5 s＋1.5 s） |
| `Cancelled(NetworkLost)` | 0（連線已不存在，保留旗標） | 1 s |

- **Rust 自建的執行緒 panic 時**：控制通道仍可用（例如只有 keepalive panic），就依「一般錯誤」嘗試恢復；控制通道本身 panic 時無法送出指令，直接返回並保留旗標。兩種情況都回傳 `SessionClosed`。
- **取消原因的優先序**：`NetworkLost` > `ServiceTimeout` > `User`，後到的高優先原因會覆蓋低優先原因。每次恢復嘗試之前重讀原因，已達新上限就停止。
- **恢復進行中才收到取消**：`NetworkLost` 在 0.5 s 內中斷當次嘗試並返回；`ServiceTimeout` 與 `User` 讓當次嘗試做完，再依新上限決定是否繼續。
- `transfer()` 執行期間只有它自己會送出緊急請求，因此不會被搶占；若防禦性地出現 `Cancelled(Preempted)`，恢復規則視同一般錯誤。
- 本節的 0.5 s、1.5 s、2 s、5 s 與 §6.3 的 3 s 都是初始值，Phase 2 依實測調整。
- **進度**：一般進度最多每秒 10 次；階段轉換一定會回呼。remux 的進度以已讀取的 TS 位元組數計算。
- **先有旗標、才會暫停**：由 `PauseGuard.before_pause` 保證。Rust 呼叫它並等待返回，只有得到 `true` 才送出暫停指令。`on_progress(Pausing)` 只是進度通知，不負責寫入旗標。
- **恢復失敗立即通知**：下載後的恢復嘗試全部失敗時，Rust 立即回呼 `on_progress(RestoreFailed)`，UI 馬上顯示警示，不等 remux 結束。

---

## 5. 動態行為

### 5.1 連線與綁定

修正：D12, D18, D32

```mermaid
sequenceDiagram
    autonumber
    actor User as 使用者
    participant UI as Compose UI
    participant Repo as SessionRepository
    participant Net as NetworkBinder
    participant FFI as UniFFI 綁定 udc_core
    participant Dev as 行車記錄器

    opt TaskStore 有任何 paused_by_app 旗標
        Repo-->>UI: 立即顯示警示並發通知「行車記錄器可能未在錄影，請重新連線」
    end
    Repo->>FFI: from_toml(內建 profile 文字)
    alt 解析失敗
        FFI-->>Repo: UdcError.ProfileInvalid
        Repo-->>UI: 顯示「內建設定檔錯誤」
    else 成功
        FFI-->>Repo: ProfileCatalog
    end
    User->>UI: 選擇品牌與機型
    UI-->>User: 連線說明（密碼提示，系統詢問時選「保持連線」）
    User->>UI: 點「前往 Wi-Fi 設定」
    UI->>Net: 開啟 Settings.Panel.ACTION_WIFI
    User->>Net: 在系統面板連上記錄器 Wi-Fi 並返回
    Repo->>Net: awaitDashcamNetwork（逾時 15 s）
    alt 逾時
        Net-->>Repo: 未取得網路
        Repo-->>UI: 提示「未偵測到 Wi-Fi 連線」
    else 取得網路
        Net->>Net: requestNetwork（TRANSPORT_WIFI，不要求 INTERNET）<br/>bindProcessToNetwork(network)
        Net-->>Repo: NetworkInfo（閘道 IP、network handle）
        Repo->>FFI: create_session(model_id, network)
        FFI-->>Repo: DashcamSession
        Repo->>FFI: probe()
        FFI->>Dev: profile 的 probe 與 firmware_version 指令
        alt 無回應
            FFI-->>Repo: UdcError.DeviceUnreachable
            Repo-->>UI: 提示「連到的網路沒有回應」
        else 回應不符或韌體不支援
            FFI-->>Repo: UdcError.UnexpectedDevice 或 UnsupportedFirmware
            Repo-->>UI: 提示「這不是所選機型」
        else 成功
            Dev-->>FFI: 回應
            FFI-->>Repo: DeviceInfo（resolved_profile_id、confidence、capabilities）
            opt 同一 App 程序上次從 LiveView 進入 Lost（斷線或內部錯誤），或此機型有原因為 LiveView 的有效旗標
                Repo->>FFI: exit_live_view()（盡力而為，失敗只記錄）
                FFI->>Dev: live_view_exit 指令序列
            end
            alt 此機型有未逾 24 小時的旗標（進入 Recovering）
                loop 確認兩次，間隔 3 s
                    Repo->>FFI: restore_recording_if_needed(true)
                    FFI->>Dev: 查詢錄影狀態，停錄或不明時開啟錄影再查詢
                    FFI-->>Repo: true，或 UdcError.RecordingRestoreFailed
                end
                Repo->>Repo: 兩次都是 true 才清除旗標，否則保留並顯示常駐警示
            else 此機型的旗標已逾 24 小時
                Repo->>FFI: recording_state()（唯讀，不送開啟指令）
                FFI-->>Repo: 錄影狀態
                Repo->>Repo: 在錄影則清除旗標
                Repo-->>UI: 否則請使用者選「開啟錄影」或「我已確認」
            else 只有其他機型的旗標
                Repo-->>UI: 顯示該機型的警示，不對目前裝置送出恢復指令
            end
            Repo-->>UI: 進入模式選擇
        end
    end
    opt 連線期間網路中斷（onLost）
        Net-->>Repo: onLost
        Repo->>FFI: token.cancel(NetworkLost)
        Repo->>Net: bindProcessToNetwork(null)
        Repo-->>UI: 顯示「連線中斷」，Session 進入 Lost
        opt 有任何 paused_by_app 旗標
            Repo-->>UI: 立即顯示警示並發通知「行車記錄器可能未在錄影，請重新連線」
        end
    end
```

- 旗標超過 24 小時就不自動恢復，只做唯讀查詢並提示使用者（避免違反使用者之後的手動操作）。旗標的完整規則見 §6.3。
- `bindProcessToNetwork` 是否也作用在 Rust 建立的原生 socket，由 Phase 1 PoC 驗證；備案見 §6.4。

### 5.2 即時畫面（live view）

修正：D03, D05, D07, D18, D19, D25, D32, D37

```mermaid
sequenceDiagram
    autonumber
    actor User as 使用者
    participant UI as 即時畫面 UI
    participant Repo as SessionRepository
    participant Store as TaskStore
    participant FFI as UniFFI 綁定 udc_core
    participant Player as LivePlayerController
    participant Dev as 行車記錄器

    User->>UI: 點選「即時畫面」
    Repo->>FFI: enter_live_view(guard)
    opt capabilities.live_view_stops_recording 為 true（套用 RecordingGuard）
        FFI->>Dev: 查詢錄影狀態
        alt 正在錄影
            FFI->>Repo: before_pause(LiveView)
            Repo->>Store: 同步寫入此機型的 paused_by_app（reason = LiveView）
            Repo-->>FFI: 寫入結果，只有 true 才繼續
        else 已停錄
            Note over FFI: 不寫旗標，直接繼續
        else 狀態為 Unknown、查詢失敗，或 before_pause 沒有回傳 true
            Note over FFI: 不送進入指令，回傳 PauseNotAllowed、原本的查詢錯誤或 CallbackFailed
        end
    end
    opt 可以進入
        FFI->>Dev: profile 的 live_view_enter 指令序列
    end
    alt 進入失敗
        opt 已送出過進入指令，且不是被 shutdown() 中斷
            FFI->>Dev: live_view_exit 指令序列（盡力而為）
        end
        FFI-->>Repo: UdcError
        Repo-->>UI: 顯示錯誤
    else 成功
        FFI-->>Repo: LiveStreamInfo（front_url、rear_url、supports_concurrent）
        Repo->>Player: play(info, FrontOnly)
        Player->>Dev: RTSP DESCRIBE、SETUP（強制 RTP over TCP）、PLAY
        alt SDP 為 H.265 或其他不支援的格式
            Player-->>UI: 播放錯誤
            UI-->>User: 提示「此機型的即時畫面格式不支援」
        else H.264
            Dev-->>Player: RTP 封包
            Player-->>UI: 渲染前鏡頭畫面
        end
        opt 使用者切換鏡頭
            alt 前後同時顯示且 supports_concurrent
                Player->>Dev: 建立第二路 RTSP
                Note over Player: 第二個硬體解碼器初始化失敗時退回單鏡頭並提示
            else 單鏡頭切換
                Player->>Player: 釋放目前串流後載入另一路 URL
            end
        end
        User->>UI: 離開即時畫面
        UI->>Player: release()
        Repo->>FFI: exit_live_view()
        FFI->>Dev: live_view_exit 指令序列
    end
    opt 此機型仍有有效旗標，且 Session 未進入 Lost 或 Closed（進入 Recovering，不論進入成功或失敗）
        loop 確認兩次，間隔 3 s
            Repo->>FFI: restore_recording_if_needed(true)
            FFI-->>Repo: true，或 UdcError.RecordingRestoreFailed
        end
        Repo->>Store: 兩次都是 true 才清除旗標，否則保留並顯示常駐警示
    end
    Note over Repo,Dev: 斷線或閃退時旗標保留，下次連線由 5.1 的恢復流程處理
```

**播放器設定**

- `RtspMediaSource.Factory().setForceUseRtpTcp(true)`：裝置與手機在同一區網，直接用 TCP 避免先試 UDP 的延遲 [R5]。
- `setTimeoutMs` 同時影響「無資料即視為結束」的判定 [R5]，初始值 8 s，不可設得太短。
- 低延遲：以 `DefaultLoadControl` 縮短緩衝（初始值：最小緩衝 500 ms、開始播放 250 ms），Phase 2 依實測調整。
- Media3 RTSP 官方只列出 H.264、AAC、AC3，沒有 H.265 [R5]。live view 的編碼列為 V06；若為 H.265，備案為 Rust 端以 `retina` 解封包、Kotlin 端以 MediaCodec 解碼 [R10]，需另行評估（§8.1 決策點）。
- `live_transport` 為 `HTTP_MJPEG` 或 `NONE` 時，本版顯示「此機型不支援即時畫面」。會停錄但無法查詢或控制錄影的機型，也以 `NONE` 處理（§2.3，決策 U8）。
- `live_view_stops_recording = false` 的機型直接進入，不查詢錄影狀態、不呼叫 `before_pause`、不寫旗標。
- 社群觀察到部分 Novatek 機型在錄影中會降低 live view 解析度 [R2]，屬正常現象，UI 不視為錯誤。

### 5.3 下載與匯出

修正：D04, D07, D15, D18, D19, D32, D34, D35, D36, D38

```mermaid
sequenceDiagram
    autonumber
    actor User as 使用者
    participant UI as 影像紀錄 UI
    participant Svc as TransferService
    participant Repo as SessionRepository
    participant Store as TaskStore
    participant FFI as UniFFI 綁定 udc_core
    participant Dev as 行車記錄器
    participant MS as MediaStore

    User->>UI: 點選「影像紀錄」
    UI->>Repo: 取得清單
    Repo->>FFI: list_media()
    FFI->>Dev: profile 的 file_list 指令
    alt SD 卡異常
        FFI-->>Repo: UdcError.SdCardUnavailable
        Repo-->>UI: 顯示 SD 卡狀態
    else 成功
        Dev-->>FFI: 清單（XML 或 HTML）
        FFI-->>Repo: RemoteMediaFile 清單（路徑已正規化與分類）
        Repo-->>UI: 顯示清單（空清單時提示「沒有影片」）
    end
    User->>UI: 選擇影片並點「存到手機」
    UI->>Svc: 啟動前景服務（dataSync）
    Svc->>Store: 寫入任務（work_dir、輸出路徑）
    Note over Svc: 需要 transfer 的任務，等 Session 為 Ready 且機型相同才離開佇列（5.5）
    Svc->>Svc: 判斷續做階段並刪除不可沿用的檔案（5.5），再檢查剩餘空間（6.6）
    alt 空間不足
        Svc-->>UI: UdcError.LocalStorageFull，任務進入 Interrupted
    else 需要下載
        Svc->>Repo: 執行任務
        Repo->>FFI: transfer(request, listener, guard, token)
        opt 需要發出下載請求、pause_allowed 且 profile 要求暫停
            FFI->>Dev: 查詢錄影狀態
            Note over FFI: Unknown 回傳 PauseNotAllowed，查詢失敗回傳原本的錯誤，已停錄則不暫停
        end
        critical 只要送出過暫停指令，離開前必須嘗試恢復
            opt 需要暫停且正在錄影
                FFI-->>Repo: on_progress(Pausing)
                FFI->>Repo: before_pause(Download)
                Repo->>Store: 同步寫入此機型的 paused_by_app（reason = Download）
                Repo-->>FFI: 寫入結果，不是 true 就回傳 CallbackFailed，不送暫停指令
                FFI->>Dev: set_recording(off)
            end
            loop 直到收滿 size_bytes（source.part 已完整時略過），每讀取 256 KiB 檢查 token，進度最多每秒 10 次
                FFI->>Dev: HTTP GET（續傳時帶 Range: bytes=offset-）
                alt 回 206，或第一次下載回 200
                    Dev-->>FFI: 資料寫入 source.part
                else 續傳卻回 200
                    FFI->>FFI: 捨棄 source.part，從 0 重新下載
                end
                FFI-->>Repo: on_progress(Downloading)
            end
            FFI->>FFI: 以清單的 size_bytes 驗證大小，改名為 source.ts 或 output.mp4
            opt 送出過暫停指令
                FFI-->>Repo: on_progress(Resuming)
                FFI->>Dev: set_recording(on) 並查詢確認（緊急請求，每次 1.5 s，最多 3 次）
                opt 未能確認
                    FFI-->>Repo: on_progress(RestoreFailed)
                    Repo-->>UI: 立即顯示「行車記錄器可能未在錄影」
                end
            end
        option 取消、斷線或錯誤
            FFI->>FFI: 0.5 s 內中斷資料 socket 與等待中的控制請求
            opt 送出過暫停指令（成功、被拒、逾時或被中斷都算）
                FFI->>Dev: set_recording(on) 並查詢確認（次數依 4.4 的結束原因）
            end
            FFI-->>Repo: UdcError，任務依 4.3 的任務去向處理
        end
        opt 下載成功且來源為 MPEG-TS
            FFI->>FFI: remux 到 output.mp4.tmp，回呼 on_progress(Remuxing)，完成後改名並刪除 source.ts
        end
        FFI-->>Repo: 成功時回傳 TransferResult（recording_paused、recording_restored 等）
        alt 成功且 recording_restored 為 true
            Repo->>Store: 清除此機型的旗標
        else 仍有有效旗標，且 Session 未進入 Lost 或 Closed
            Note over Repo,Dev: Session 進入 Recovering，確認兩次後才清除旗標（6.3）
        end
    else source.ts 已完整
        Svc->>Repo: 執行任務（不需要連線）
        Repo->>FFI: remux_ts_to_mp4，成功後由 Kotlin 刪除 source.ts
    else output.mp4 已存在
        Note over Svc: 直接匯出
    end
    opt output.mp4 已完成
        Svc->>MS: 插入項目（IS_PENDING = 1）
        Svc->>Store: 在 onInserted 中立即記錄項目的 URI，返回後才複製
        Svc->>MS: 逐塊複製，每 256 KiB 檢查一次取消
        alt 複製完成且發布前未取消
            Svc->>MS: IS_PENDING = 0
            Svc->>Store: 任務標記為 Completed
            Svc->>Svc: 刪除工作檔
            Svc-->>UI: 通知「已存到相簿」
        else 取消、onTimeout 或錯誤
            Svc->>Svc: 等待複製確實停止
            Svc->>MS: 刪除未發布的項目
            Svc->>Store: 清除記錄的 URI，任務進入 Interrupted 或 Cleanup
        end
    end
```

- 下載一完成就恢復錄影，remux 在恢復之後才進行，把停錄時間縮到最短。恢復未能確認時仍繼續 remux，旗標保留，由 `transfer()` 返回後的 `Recovering` 處理。
- 收到的資料在到達 `size_bytes` 之前就中斷，屬於 `DeviceUnreachable`（可續傳），不是 `SizeMismatch`。
- 匯出必須先發布、再標記 `Completed`、最後刪除工作檔。App 在任何一步之間被終止，都由 §5.5 的啟動掃描收尾。
- 第一次下載不帶 Range，以單一 GET 串流讀完；只有中斷後續傳才帶 `Range`。續傳時回 `206` 且 `Content-Range` 起點等於 offset 才接受，否則從頭重下（v3.0.0 假設每個 chunk 都用 Range 請求，且假設裝置一定支援）。
- 是否 remux 由 `RemoteMediaFile.container` 決定，來源為 MP4 就不 remux（v3.0.0 假設所有檔案都是 TS）。

### 5.4 Session 狀態機

修正：D17, D32, D33, D36

```mermaid
stateDiagram-v2
    [*] --> Unbound
    Unbound --> Binding: 使用者從 Wi-Fi 面板返回
    Binding --> Unbound: 15 s 內未取得 Wi-Fi
    Binding --> Probing: 已綁定網路
    Probing --> Unbound: probe 失敗、onLost 或內部錯誤
    Probing --> Recovering: 此機型有未逾 24 小時的旗標
    Probing --> Ready: 沒有旗標、旗標已逾 24 小時，或只有其他機型的旗標
    Recovering --> Ready: 連續兩次確認在錄影，清除旗標
    Recovering --> Ready: 恢復失敗，保留旗標並顯示常駐警示
    Recovering --> Lost: onLost 或內部錯誤
    Ready --> LiveView: 開始呼叫 enter_live_view
    Ready --> Recovering: 使用者選擇恢復錄影
    LiveView --> Ready: 進入失敗或 exit_live_view 返回，且沒有有效旗標
    LiveView --> Recovering: 進入失敗或 exit_live_view 返回，且仍有有效旗標
    Ready --> Transferring: transfer 開始
    Transferring --> Ready: 返回且沒有有效旗標
    Transferring --> Recovering: 返回且仍有有效旗標
    Ready --> Lost: onLost、keepalive 連續 3 次失敗或內部錯誤
    LiveView --> Lost: onLost 或內部錯誤
    Transferring --> Lost: onLost 或內部錯誤
    Lost --> Binding: 網路恢復
    Lost --> Probing: 內部錯誤或 keepalive 失敗，且 Wi-Fi 仍綁定，自動重建一次
    Lost --> Unbound: 使用者離開或重建次數已用完
    Ready --> Closed: shutdown
    LiveView --> Closed: shutdown
    Transferring --> Closed: shutdown
    Recovering --> Closed: shutdown
    Lost --> Closed: shutdown
    Closed --> [*]
    note right of Ready
        LiveView 與 Transferring 互斥，
        兩者之間沒有直接轉移
    end note
```

- `LiveView` 從開始呼叫 `enter_live_view` 起算，`Transferring` 從開始呼叫 `transfer()` 起算，都不等呼叫成功。因為停錄發生在呼叫途中，互斥、取用佇列與警示按鈕的限制（§3.2、§5.5、§6.3）必須從這時就生效。
- **進入途中離開**：`enter_live_view` 尚未返回時，不論是使用者離開或 Repo 主動結束連線，都先等它返回，期間維持 `LiveView`。成功就接著呼叫 `exit_live_view()`；失敗就依狀態圖轉移，不另外呼叫。
- `Recovering` 期間不接受新的下載與 live view；排隊中的下載留在 `Queued`，回到 `Ready` 才開始。
- `NetworkLost` 一律進入 `Lost`，不進入 `Recovering`，因為此時無法對裝置送出指令。唯一的例外是 `Probing` 期間（包括重建後）：視為 probe 失敗，進入 `Unbound`。進入 `Lost` 時，只要有任何旗標就立即顯示警示並發通知（§6.3）。
- **內部錯誤**指 Rust 自建的執行緒 panic（API 回傳 `SessionClosed`，或 `health()` 回傳 `Broken`），或 `transfer()` 以外的 Session API 拋出 `InternalException`（§6.2）。此時 Wi-Fi 沒有中斷，不會有「網路恢復」事件，因此由 Repo 呼叫 `shutdown()` 後自動重建 Session，次數限制見下方「自動重建的次數」。恢復 API 遇到內部錯誤時進入 `Lost`，不算「恢復失敗」。`Probing` 期間（包括重建後的 `Probing`）的內部錯誤一律視為 probe 失敗，進入 `Unbound`，不自動重建。Repo 自己呼叫過 `shutdown()` 的 Session 回傳 `SessionClosed` 或 `Broken` 時，不是內部錯誤，不重建。
- **keepalive 連續 3 次失敗**：由 `health()` 回傳 `KeepaliveFailing` 得知（§4.2），只在 `Ready` 時改變狀態。Wi-Fi 仍綁定時比照內部錯誤，自動重建一次。`LiveView`、`Transferring`、`Recovering` 期間的 keepalive 失敗只記錄、不改變狀態，由該狀態自己的逾時與錯誤處理；回到 `Ready` 後，以下一次 `health()` 的結果判斷。
- **自動重建的次數**：每次經 `Binding` 建立連線後，最多自動重建一次（內部錯誤與 keepalive 失敗合計），下次經 `Binding` 建立連線時歸零。次數已用完又發生時，由 `Lost` 直接進入 `Unbound`，回到連線說明頁，避免無限重建。
- 內部錯誤與 keepalive 失敗都不是「斷線」，不停止取用佇列（§5.5）；`Queued` 任務留在佇列，等 Session 回到 `Ready`。
- 重建時的 `shutdown()` 只用來釋放舊的 `DashcamSession` 物件，不會讓狀態機進入 `Closed`；`Closed` 只用於 Repo 主動結束連線。
- **主動結束連線的順序**：先停止取用佇列（§5.5）；在 `LiveView` 時呼叫 `exit_live_view()`（進入途中則依上方「進入途中離開」）；在 `Transferring` 時以 `ServiceTimeout` 取消並等待 `transfer()` 返回；返回後依狀態圖進入 `Recovering` 時，等它完成，最後才呼叫 `shutdown()`。原本就在 `Ready` 時直接 `shutdown()`：此時若仍有有效旗標，表示先前已嘗試恢復但失敗，不再重試，保留旗標並警示。圖中從 `LiveView`、`Transferring`、`Recovering` 直接到 `Closed` 的轉移，只用於來不及照順序完成的情況（例如 App 即將結束）：此時除了 `shutdown()` 對進行中 `transfer()` 的恢復嘗試（§4.2），不再送出其他指令，旗標保留。
- 進入 `Closed` 時只要有任何旗標，就比照 `Lost` 立即顯示警示並發通知（§6.3）。

### 5.5 TransferTask 狀態機

修正：D14, D17, D23, D31, D38

```mermaid
stateDiagram-v2
    [*] --> Queued
    Queued --> CheckingSpace: 輪到執行（需要 transfer 時，Session 須為 Ready 且機型相同）
    Queued --> Interrupted: 服務停止、onTimeout、斷線或主動結束連線
    Queued --> Cleanup: 使用者取消
    CheckingSpace --> Pausing: 需要下載、需暫停且裝置正在錄影
    CheckingSpace --> Downloading: 需要下載但不需暫停，或 source.part 已完整
    CheckingSpace --> Remuxing: source.ts 已存在
    CheckingSpace --> Exporting: output.mp4 已存在
    CheckingSpace --> Completed: 相簿項目已發布
    CheckingSpace --> Interrupted: 空間不足、錄影狀態不明或可續做的錯誤
    CheckingSpace --> Failed: 不可續做的錯誤
    CheckingSpace --> Cleanup: 使用者取消
    Pausing --> Downloading: 旗標已寫入且暫停成功
    Pausing --> Interrupted: 可續做的錯誤
    Pausing --> Failed: 不可續做的錯誤
    Pausing --> Cleanup: 使用者取消
    Downloading --> Resuming: 下載完成且送出過暫停指令
    Downloading --> Remuxing: 下載完成，未暫停，來源為 MPEG-TS
    Downloading --> Exporting: 下載完成，未暫停，來源為 MP4
    Downloading --> Interrupted: 可續做的錯誤
    Downloading --> Failed: 不可續做的錯誤
    Downloading --> Cleanup: 使用者取消
    Resuming --> Remuxing: 來源為 MPEG-TS
    Resuming --> Exporting: 來源為 MP4
    Resuming --> Interrupted: 可續做的錯誤
    Resuming --> Failed: 不可續做的錯誤
    Resuming --> Cleanup: 使用者取消
    Remuxing --> Exporting: output.mp4 完成
    Remuxing --> Interrupted: 可續做的錯誤
    Remuxing --> Failed: 不可續做的錯誤
    Remuxing --> Cleanup: 使用者取消
    Exporting --> Completed: IS_PENDING 清為 0
    Exporting --> Interrupted: 服務停止、onTimeout 或任何錯誤，保留 output.mp4
    Exporting --> Cleanup: 使用者取消
    Interrupted --> Queued: 使用者重試
    Interrupted --> Cleanup: 使用者放棄，或超過 7 天未重試
    Failed --> Cleanup
    Cleanup --> [*]
    Completed --> [*]
    note right of Interrupted
        保留可沿用的檔案，
        重試時由檔案判斷續做階段
    end note
```

- 「可續做」與「不可續做」依 §4.3 的「任務去向」。斷線（`NetworkLost`）與前景服務逾時（`ServiceTimeout`）都屬於可續做。
- **`Resuming` 不影響任務去向**：恢復錄影未能確認時仍進入下一階段；旗標保留，由 Session 的 `Recovering` 處理（§6.3）。離開 `Pausing`、`Downloading`、`Resuming` 前的恢復嘗試，都在 §5.3 的 `critical` 區塊內完成。
- **`CheckingSpace` 的起始動作**是判斷續做階段，並刪除不可沿用的檔案，之後才計算所需空間（§6.6）。刪除失敗屬於 `IoError`。`output.mp4.tmp` 一律刪除，其他依下表由上而下判斷，先符合先用：

| 發現 | 續做方式 | 執行者 |
| :-- | :-- | :-- |
| 記錄的相簿項目已發布（`IS_PENDING = 0`） | 標記 `Completed`，只刪除工作檔 | Kotlin |
| `output.mp4` 存在 | 進入 `Exporting`；先刪除殘留的 `source.ts` 與未發布的舊項目 | Kotlin |
| `source.ts` 存在 | 進入 `Remuxing`，呼叫 `remux_ts_to_mp4`（不需要連線） | Kotlin |
| `source.part` 小於 `size_bytes` | `transfer()` 以 Range 續傳 | Rust |
| `source.part` 等於 `size_bytes` | `transfer()` 不發下載請求、不停錄（§4.2），直接改名並進入下一階段 | Rust |
| `source.part` 大於 `size_bytes`，或以上檔案都不存在 | 先刪除過大的 `source.part`，再由 `transfer()` 從 0 下載 | Kotlin 刪除，Rust 下載 |

- **持久化內容**：`model_id`、完整的 `RemoteMediaFile`（續傳與大小比對需要）、任務狀態、進入 `Interrupted` 的時間、`cancel_requested`、`work_dir`、輸出檔路徑、已插入的相簿項目 URI。續做階段與已下載大小由檔案本身決定，不另外記錄。`work_dir` 在建立之前先寫入 `TaskStore`；相簿項目的 URI 由 MediaStore 在插入時產生，因此在插入之後立即寫入（v3.1.0 要求建立前先寫入，做不到）。`paused_by_app` 旗標屬於機型，不屬於任務（§6.3）。
- **清理**：進入 `Cleanup` 時刪除工作檔，並以 `ContentResolver.delete` 刪除記錄中 `IS_PENDING = 1` 的項目。**已發布的影片絕不刪除**。
- **匯出的取消**：匯出在 Kotlin 端執行，`CancellationToken` 管不到，因此 `MediaStoreExporter.export` 另收取消訊號：每複製 256 KiB 檢查一次，設定 `IS_PENDING = 0` 之前再檢查一次。未發布就停止時，等複製確實停止後，立即刪除該項目並清除記錄的 URI，任務才轉移到 `Interrupted` 或 `Cleanup`。
- **啟動時掃描**：每個 App 程序只執行一次，由 App 或 `TransferService` 中先啟動者觸發，避免把剛排入的新任務誤判為中斷。完成之前不建立也不開始任何任務。每個任務由上而下判斷前四步，先符合先用：
  1. 記錄的相簿項目已發布 → 改為 `Completed` 並刪除工作檔。
  2. 有 `cancel_requested`，或狀態為 `Failed`、`Cleanup` → 續做清理。
  3. 原本就是 `Interrupted`，且進入該狀態已超過 7 天 → 進入 `Cleanup`。
  4. 其餘非終態任務 → 若有記錄的相簿項目且 `IS_PENDING = 1`，先刪除該項目並清除記錄的 URI；再改為 `Interrupted`，保留可沿用的檔案。原本就是 `Interrupted` 的任務不重設時間。
  5. 已是 `Completed` 但 `work_dir` 仍存在，或 `work_dir` 沒有對應任務 → 只刪除工作檔，不動相簿項目。
  6. MediaStore 中由本 App 建立、位於 `Movies/UDC`、`IS_PENDING = 1` 且 `TaskStore` 沒有記錄的項目 → 刪除（處理插入後、記錄前被終止的情況）。
- **取用佇列**：一次執行一個任務。離開 `Queued` 之前，先以唯讀方式依上表判斷續做階段：需要呼叫 `transfer()` 的任務，只在 Session 為 `Ready`，且目前機型與任務的 `model_id` 相同時取用；不符合就留在 `Queued`，且不擋住後面不需要連線的任務。離開 `Queued` 之後 Session 才變成不可用時，`transfer()` 會回傳對應的錯誤（例如 `DeviceBusy`、`NetworkUnavailable`），任務進入 `Interrupted`。
- **停止取用佇列**：服務停止、`onTimeout`、斷線或 Repo 主動結束連線時，把其餘 `Queued` 任務改為 `Interrupted`。進行中的任務依下列規則處理，並且都要等工作確實停止後才轉移狀態：
  - 服務停止或 `onTimeout`：取消進行中的工作，任務轉為 `Interrupted`。
  - 斷線或主動結束連線：只取消進行中的 `transfer()`（包含它的 remux 階段，`source.ts` 會保留）。獨立執行的 `remux_ts_to_mp4` 與匯出不需要連線，繼續執行。
- **`onTimeout`**：見 §6.3 的限時停機程序。

---

## 6. 風險與防禦

### 6.1 TS 轉 MP4 remux 規格

修正：D01, D04, D22

**範圍與定位**

- 只有來源為 MPEG-TS 時才 remux；來源為 MP4 不經過這一節。
- TSConverter 的定位（修正 D01）：它以 FFmpeg 執行三段 fallback（無損轉封裝 → 音訊轉 AAC → 全部重新編碼），並把 FFmpeg 錯誤歸類為斷電造成的時間戳損壞、缺 PAT/PMT、空檔等 [R1]。本版只參考這些分類來設計 `RemuxReport` 與錯誤訊息；Rust remuxer 只做第一段（無損轉封裝），不做任何重新編碼。
- 實作路線：Phase 1 評估 `transmux`、`ts-to-mp4`（只支援 H.264＋AAC）與自建三條路 [R10]。評估條件：授權為 MIT 或 Apache-2.0、支援 H.264 與 H.265 及 AAC、通過 §9 必過樣本。ffmpeg-kit 已退役 [R11]，不列為備案。

**規則**

| # | 項目 | 規則 |
| :-- | :-- | :-- |
| 1 | 同步與重新同步 | 封包 188 bytes；遺失同步時往後搜尋 `0x47`，連續 3 個封包都對齊才確認。每次重新同步計入 `resync_events`；重新同步跳過的資料超過檔案的 1% 時回傳 `TsStreamCorrupted` |
| 2 | PAT／PMT | 檔案開頭沒有 PAT／PMT（剪在中間）時，丟棄之前的封包直到找到為止；前 4 MiB 都找不到就回傳 `TsStreamCorrupted` |
| 3 | PES 重組 | 每個 PID 一個重組緩衝區，單一 PES 上限 8 MiB。PES 會跨多個 TS 封包，因此需要複製重組；v3.0.0 所寫的「零拷貝」不成立 |
| 4 | 33-bit 迴繞 | PTS／DTS 為 33 bit、90 kHz。新值比前值小超過 2^32 時加上 2^33 |
| 5 | 不連續 | 時間戳倒退或跳躍超過 10 s 時，以新的段落偏移量接續，使輸出單調遞增；計入 `discontinuities` |
| 6 | 共同時間基準 | 輸出從第一個 IDR（H.265 為 IRAP，NAL type 16–21）開始；兩軌都以該 IDR 的 DTS 為零點，PTS 早於零點的音訊樣本丟棄。有 B-frame 時以 `elst` 抵銷第一個樣本的組成時間偏移。v3.0.0 只以視訊為基準，音訊可能出現負時間 |
| 7 | 樣本表 | 必須產生 `stts`、`stsz`、`stsc`；PTS 不等於 DTS 時產生 `ctts`；以 IDR／IRAP 產生 `stss`；任何偏移量超過 2^32 − 1 時改用 `co64`；mdat 超過 4 GiB 時使用 64-bit `largesize` |
| 8 | Annex-B 轉長度前綴 | 起始碼改為 4-byte 大端長度。H.264 的 SPS（7）、PPS（8）放入 `avcC`；H.265 的 VPS（32）、SPS（33）、PPS（34）放入 `hvcC`。H.265 的 sample entry 必須用 `hvc1`（參數集只放在 `hvcC`，從樣本中移除），部分播放器不接受 `hev1`；TSConverter 也特別設定 `hvc1` [R1]。移除 AUD（H.264 type 9、H.265 type 35），保留 SEI |
| 9 | 參數集改變 | 本版不支援檔案中途更換參數集；遇到內容不同的 SPS 時，在該點結束輸出並設定 `truncated_tail = true` |
| 10 | 音訊 | ADTS AAC：去掉 7 byte（有 CRC 時 9 byte）標頭，產生 `AudioSpecificConfig` 放入 `esds`。其他音訊（MP2、PCM、G.711 等）：不輸出音軌，`audio_dropped = true`（決策 T3），UI 提示「此檔案的音訊格式不支援，已輸出無聲影片」 |
| 11 | 截斷檔 | 斷電造成的不完整最後一個 PES 或影格直接丟棄，`truncated_tail = true`，不視為失敗 |
| 12 | moov 位置 | 預設 moov 在檔尾，單次寫入；樣本表放記憶體（每個樣本約 24 bytes，3 分鐘 30 fps 約 5,400 個樣本）。`faststart = true` 時需第二次寫入，I/O 加倍 |
| 13 | 多鏡頭 | 前後鏡頭各自是獨立檔案時，各自輸出。若單一 TS 含多個視訊 PID，本版只輸出 PMT 中第一個視訊 PID 並記錄 log；Phase 0 若發現 Caper 屬於這種情況，於 Phase 1 增列需求 |
| 14 | 中繼資料 | 有 `recorded_at_epoch_s` 時寫入 `mvhd`／`tkhd` 的 `creation_time`；相簿的 `DATE_TAKEN` 由 Kotlin 端設定。GPS 資料本版不處理 |
| 15 | I/O | 讀寫緩衝預設 256 KiB（`io_buffer_kib`） |
| 16 | 效能 | 初始目標：中階 Android 實機 remux 吞吐 ≥ 50 MB/s、峰值記憶體 ≤ 64 MiB。v3.0.0 的「100 MB ≤ 3.0 s」不作為假設；Phase 1 實測後把數字寫回本節 |

### 6.2 FFI 防禦

修正：D11, D33, D36

- **panic**：UniFFI 產生的 scaffolding 已在每個匯出函式外層攔截 panic，並在 Kotlin 端拋出 `InternalException`。因此不需要在每個匯出函式手寫 `catch_unwind`（v3.0.0 的要求與 UniFFI 內建行為重複）。
- **`panic = "unwind"` 是硬性要求**：release profile 若設為 `panic = "abort"`（常見的縮小體積設定），panic 會直接終止整個 App，上述攔截失效。建置檢查見 §7.1。
- **Rust 自建的執行緒**（控制通道、keepalive）不經過 UniFFI 的攔截；每個執行緒的進入點都要以 `std::panic::catch_unwind` 包住，panic 時把錯誤送回 Session，Session 轉為 `Lost`（`Probing` 期間視為 probe 失敗，§5.4），進行中的呼叫回傳 `SessionClosed`（可續做，保留工作檔）。之後由 Repo 重建 Session（§5.4）。
- **`transfer()` 與 `remux_ts_to_mp4` 的 panic**：下載與 remux 在呼叫端的執行緒上執行（§3.2）。這兩個函式例外地在內部以 `catch_unwind` 攔截 panic，因為必須先完成 `critical` 區塊的恢復嘗試（視同一般錯誤，§4.4），再回傳 `IoError`（detail 以 `internal:` 開頭）；任務進入 `Failed`，Session 不受影響。
- **其他 API 拋出 `InternalException`**：Repo 視同內部錯誤，Session 進入 `Lost` 並依 §5.4 重建；`Probing` 期間除外，視為 probe 失敗（§5.4）。
- **回呼的一般規則**：不得在回呼中同步呼叫同一個 Session 的方法。
- **回呼必須宣告錯誤**：UniFFI 的回呼方法若沒有宣告錯誤，或錯誤型別沒有實作 `From<uniffi::UnexpectedUniFFICallbackError>`，Kotlin 拋出未預期的例外時會在 Rust 端 panic [R13]。因此兩個回呼介面都宣告 `[Throws=UdcError]`，且 `UdcError` 實作該轉換（對應 `CallbackFailed`）。
- **`on_progress` 失敗**：Rust 只記錄一次，然後繼續工作；進度顯示不影響傳輸結果。
- **`before_pause` 失敗必須擋下停錄**：只有收到 `true` 才送出停錄指令。收到 `false` 或任何錯誤（包括 Kotlin 拋出的具名 `UdcError` 變體），Rust 一律以 `map_err` 轉成 `CallbackFailed`，不送出指令。
- **為什麼用回傳值而不是只靠例外**：UniFFI 的 Kotlin 綁定只轉換 `kotlin.Exception`；拋出 `java.lang.Error` 時，Rust 端會收到型別的預設值而不是錯誤。布林的預設值是 `false`，因此任何未預期的情況都落在「不停錄」這一側。
- **物件生命週期**：`DashcamSession` 先呼叫 `shutdown()` 再呼叫 UniFFI 自動產生的 `close()`；其他物件以 `use {}` 或 `close()` 釋放。不依賴垃圾回收。UDL 不可定義名為 `close` 的方法，會與自動產生的方法衝突 [R12]。

### 6.3 錄影安全看門狗

修正：D07, D32, D34, D35, D36, D37, D38

**原則**：依 U4，預設不暫停錄影。v3.0.0 在每次下載前一律暫停，且只在使用者取消時補發恢復；App 閃退、被系統終止或 Wi-Fi 斷線時，記錄器可能一直停在不錄影狀態。

**何時允許停錄**

- **下載**：只有 profile `pause_recording_on_download = true`，**且** Driver 同時具備 `recording_state` 與 `set_recording` 能力時才允許（`pause_allowed`）。profile 要求暫停卻缺少能力時，載入就失敗（`ProfileInvalid`）。
- **live view**：`live_view_enter_stops_recording = true` 時適用；缺少上述任一能力的機型，停用即時畫面，其他功能照常（決策 U8）。為 `false` 時不適用本節，直接進入。
- **停錄前先查詢錄影狀態**（`RecordingGuard`，下載與 live view 共用）：

| 查詢結果 | 處理 |
| :-- | :-- |
| `Recording` | 呼叫 `before_pause`，回傳 `true` 後才送出停錄指令 |
| `Stopped` | 不送暫停指令、不寫旗標，直接繼續；本次操作結束後也不會替使用者開啟錄影。若先前已有有效旗標，仍依下方旗標規則進入 `Recovering` |
| `Unknown` | 回傳 `PauseNotAllowed`，不繼續 |
| 查詢失敗 | 回傳原本的錯誤（例如 `NetworkTimeout`），不繼續 |

**停錄期間的保護**

1. **先寫旗標再停錄**：`before_pause` 把 `paused_by_app`（含原因、機型、時間）同步寫入 `TaskStore`，成功後才送出停錄指令（§4.2、§6.2）。
2. **每檔暫停**：每個檔案下載完就恢復，不在整批下載期間持續停錄。
3. **送出過就必須恢復**：`critical` 區塊（§5.3）從送出暫停指令之前開始。只要送出過，不論結果是成功、被拒、逾時或被中斷，離開前都必須嘗試恢復，因為指令逾時的裝置可能其實已經停錄。
4. **恢復嘗試**：恢復是緊急請求。一次嘗試＝送出開啟指令＋查詢確認，最多 1.5 s；次數依結束原因而定，正常完成與一般錯誤最多 3 次（§4.4）。
5. **UI 警示**：停錄期間顯示常駐橫幅「行車記錄器已暫停錄影」；恢復失敗時立即顯示常駐警示並發出通知「行車記錄器可能未在錄影」，附「重試恢復」。

**旗標規則**

- 旗標以 `model_id` 為鍵，可以同時存在多筆。**有效旗標**指機型與目前 Session 相同、且未逾 24 小時的旗標。
- **有效旗標的自動清除只有兩種情況**（逾 24 小時的旗標另依下方規則）：
  1. `transfer()` 成功且 `recording_restored = true` → 立即清除。
  2. 其他情況只要有效旗標仍在（成功但未恢復、任何例外、離開 live view、連線時發現），且 Session 沒有進入 `Lost` 或 `Closed`（§5.4），就進入 `Recovering`：呼叫 `restore_recording_if_needed(true)`，間隔 3 s 再呼叫一次，兩次都回傳 `true` 才清除。等待期間旗標保留。間隔是為了涵蓋裝置延遲執行舊暫停指令的情況。
- **逾 24 小時、原因為 `LiveView` 的旗標**：使用者選擇「開啟錄影」而進入 `Recovering` 時，先呼叫一次 `exit_live_view()`（盡力而為），再做兩次確認。
- **`Recovering` 失敗**：回到 `Ready`，旗標保留並顯示常駐警示；使用者可按「重試恢復」再次進入 `Recovering`。按鈕只在 `Ready` 時可用，見下方「停錄進行中不可手動操作」。
- **斷線與內部錯誤**：Session 進入 `Lost`，旗標保留，重新連線或重建後再進入 `Recovering`。`NetworkLost` 時 `transfer()` 也不嘗試恢復；內部錯誤時依 §4.4。進入 `Lost`、進入 `Closed` 或 App 啟動時，只要有任何旗標，就立即顯示警示並發通知「行車記錄器可能未在錄影，請重新連線」。
- **其他機型的旗標**：保留，並顯示該機型名稱的警示；不對目前連線的裝置送出任何恢復指令。
- **逾 24 小時的旗標**：不自動恢復，只以 `recording_state()` 唯讀查詢。確認在錄影就清除；否則由使用者選擇「開啟錄影」（進入 `Recovering`）或「我已確認」（清除）。
- **手動清除**：所有旗標警示都提供「我已確認該記錄器正在錄影」，按下後清除該機型的旗標，避免換機或售出後永久警示。
- **停錄進行中不可手動操作**：Session 為 `LiveView`、`Transferring` 或 `Recovering` 時，目前機型的「重試恢復」「開啟錄影」「我已確認」都停用，避免清掉剛寫入的保護旗標。有效旗標的提示為「離開或處理完成後會自動確認」；逾 24 小時的旗標不會自動恢復，提示為「離開或處理完成後再選擇」，回到 `Ready` 後重新啟用按鈕。其他機型警示的「我已確認」不受影響。
- 同機型的兩台記錄器無法區分，見 §11.2 的 A9。

**`onTimeout` 限時停機程序**（Android 15 起前景服務 6 小時上限 [R9]）

1. `TransferService.onTimeout()` 立即停止取用佇列，並依目前階段取消：下載與 remux 呼叫 `token.cancel(ServiceTimeout)`；匯出則觸發 `MediaStoreExporter` 的取消訊號（§5.5）。都不等待資料執行緒。
2. Rust 在 0.5 s 內中斷資料 socket 與等待中的控制請求；送出過暫停指令時，`critical` 區塊以緊急請求嘗試恢復 1 次，最多 1.5 s。
3. 服務從 `onTimeout` 起最多等待 2 s，不論結果都呼叫 `stopSelf()`。
4. 其餘 `Queued` 任務立即轉為 `Interrupted`；進行中的任務在工作確實停止後轉為 `Interrupted`。未確認恢復時旗標保留：Session 仍連線就進入 `Recovering`，否則下次連線補救。匯出若未能在 2 s 內停止，任務維持 `Exporting`，不能重試；複製實際停止後，由匯出工作自行刪除未發布項目並轉為 `Interrupted`。若程序在此之前被終止，由下次的啟動掃描處理（§5.5）。

### 6.4 Android 平台政策與權限

修正：D12, D13, D14, D31, D38

**平台政策**

| 項目 | 本版要求 | 來源 |
| :-- | :-- | :-- |
| targetSdk | 36（Google Play 自 2026-08-31 起對新 App 與更新的要求） | [R8] |
| minSdk | 29（Android 10） | |
| 16 KB 頁面 | target 35 以上必須支援；2027-02-01 起不支援者無法發布更新。檢查方式見 §7.2 | [R8] |
| 前景服務 | 宣告 `dataSync\|mediaProcessing`；下載階段以 `dataSync` 啟動，remux 階段以 `startForeground` 切換為 `mediaProcessing`。兩者在 Android 15 起各有每 24 小時 6 小時上限，逾時處理見 §6.3 | [R9] |

**權限**

| 權限 | 用途 | 類型 |
| :-- | :-- | :-- |
| `INTERNET` | 所有連線 | 一般 |
| `ACCESS_NETWORK_STATE` | NetworkCallback | 一般 |
| `CHANGE_NETWORK_STATE` | `requestNetwork` | 一般 |
| `FOREGROUND_SERVICE` | 前景服務 | 一般 |
| `FOREGROUND_SERVICE_DATA_SYNC` | 下載階段 | 一般 |
| `FOREGROUND_SERVICE_MEDIA_PROCESSING` | remux 階段 | 一般 |
| `POST_NOTIFICATIONS` | 前景服務通知、恢復失敗警示（Android 13 起需執行時要求） | 執行時 |

- **不要求**：`ACCESS_FINE_LOCATION`、`NEARBY_WIFI_DEVICES`（本版不讀 SSID，決策 T5）；`WRITE_EXTERNAL_STORAGE`、`READ_MEDIA_VIDEO`（Android 10 起插入自己的媒體不需要）。

**網路綁定**

1. 以 `ConnectivityManager.requestNetwork` 要求 `TRANSPORT_WIFI`，並移除 `NET_CAPABILITY_INTERNET` 需求，因為記錄器 Wi-Fi 沒有網際網路。此時系統預設網路可能仍是行動數據，因此必須綁定。
2. `onAvailable(network)` 時呼叫 `bindProcessToNetwork(network)`；閘道 IP 取自 `LinkProperties` 的預設路由，取不到才用 profile 的 `default_gateway`（`DhcpInfo` 已棄用，不使用）。
3. 連到的是否為預期裝置，以 `probe()` 判斷，不以 SSID 判斷。
4. `onLost` 時呼叫 `bindProcessToNetwork(null)`，並以 `NetworkLost` 取消進行中的 `transfer()`；獨立的 remux 與匯出繼續執行（§5.5）。
5. **原生 socket**：預期 `bindProcessToNetwork` 也作用於 Rust 建立的 socket，由 Phase 1 驗證（開著行動數據時連線閘道）。備案：Kotlin 把 `Network.getNetworkHandle()` 放進 `NetworkInfo.network_handle`，Rust 對每個 socket 呼叫 NDK 的 `android_setsocknetwork`（API 23 起提供）。Media3 RTSP 若受影響，以 `setSocketFactory(network.socketFactory)` 處理 [R5]。
6. 開啟 Wi-Fi 設定使用 `Settings.Panel.ACTION_WIFI`（Android 10 起的系統面板），失敗時改用 `Settings.ACTION_WIFI_SETTINGS`。

**明文 HTTP**：Rust 的 socket 與 Media3 RTSP 不受 network security config 影響。本版所有對記錄器的 HTTP 請求都經 Rust；若日後 Kotlin 端需要直接發 HTTP（例如縮圖），network security config 只對閘道 IP 允許明文。

**寫入相簿**：`MediaStore.Video.Media` 的 primary external volume，`RELATIVE_PATH = Movies/UDC`，`IS_PENDING = 1` 時寫入、完成後設為 0；`DATE_TAKEN` 依錄影時間設定。插入項目後立即把 URI 記錄到 `TaskStore`，再開始複製（§5.5）。

**背景執行**：傳輸任務屬於 `TransferService`；ViewModel 被清除不影響傳輸（§3.2）；任務狀態持久化，App 被終止後重開可續傳（§5.5）。

### 6.5 安全與隱私

修正：D24

- **路徑穿越**：記錄器回傳的路徑一律經 §2.5 正規化；本機檔名只用淨化後的檔名，輸出只寫在 App 私有目錄，再由 MediaStore 匯出。
- **回應大小上限**：檔案清單回應 ≤ `max_list_bytes`（預設 8 MiB）；HTTP 標頭 ≤ 64 KiB。超過就中止並回傳 `DeviceCommandRejected`。
- **XML 解析**：拒絕含 `DOCTYPE` 的回應，不展開任何實體。
- **連線目標**：profile 的端點都是相對路徑，主機固定為閘道 IP；不跟隨轉址。
- **不可信二進位輸入**：remuxer 與 XML 解析器以 cargo-fuzz 測試（§9），所有配置都有上限（§6.1 第 3 項）。
- **隱私**：影像含車牌、人臉與位置，App 不上傳任何影像或清單；log 不記錄影像內容與 GPS；Phase 3 的診斷匯出不含影像，且使用者在分享前可檢視內容。
- **Wi-Fi 密碼**：App 不儲存，只顯示提示。
- **Profile 熱更新**：本版不提供（決策 T2）；日後若提供，須以 ed25519 簽章驗證、保留上一版以便回滾，且只允許相對端點。

### 6.6 儲存空間

修正：D23, D31, D38

- **事前檢查**：需要空間 = `size_bytes × 2.1 + 64 MiB − 可沿用檔案的大小`，下限 64 MiB。可沿用檔案指 §5.5 判斷續做階段後保留的 `source.part`、`source.ts` 或 `output.mp4`；不可沿用的檔案在計算之前就已刪除。以 `StatFs` 檢查 App 私有目錄所在的磁碟區。不足時回傳 `LocalStorageFull`，任務進入 `Interrupted`，保留可沿用的檔案，使用者清出空間後可以續做。
- **峰值約為檔案大小的 2 倍**：MPEG-TS 來源在 remux 時 TS 與 MP4 並存；remux 成功後、匯出**之前**先刪除 `source.ts`，因此匯出時只有 MP4 與相簿複本並存。MP4 來源只有輸出檔與相簿複本並存。若匯出前不刪除 TS，峰值會是 3 倍。
- **最佳化（Phase 2 評估）**：MP4 來源直接寫入 MediaStore pending 項目，峰值可降為約 1 倍。
- **清理規則**：
  - 成功：任務標記為 `Completed` 之後刪除工作檔。
  - 使用者取消，或進入 `Failed`：刪除工作檔與未發布的相簿項目。
  - `Interrupted`：保留可沿用的檔案 7 天以便續做，逾期由啟動時掃描清理（§5.5）；使用者可以提前放棄。未發布的相簿項目不保留，匯出停止時就刪除。
  - App 程序啟動：依 §5.5 的啟動時掃描清理殘留的工作檔與未發布項目。
  - 任何清理都不得刪除已發布到相簿的影片。

---

## 7. 建置與發布

### 7.1 工具鏈與版本鎖定

修正：D11, D26

| 項目 | 規定 |
| :-- | :-- |
| Rust | 以 `rust-toolchain.toml` 鎖定 stable 版本；targets：`aarch64-linux-android`、`x86_64-linux-android` |
| NDK | r28 以上（預設產生 16 KB 對齊的 ELF） |
| 交叉編譯 | cargo-ndk |
| UniFFI | 0.32.x [R7]；`uniffi` crate 與產生綁定用的 bindgen 必須同版本，bindgen 以 workspace 內的 binary 執行，由 `Cargo.lock` 鎖定 |
| JNA | ≥ 5.17.0（16 KB 頁面修正）[R8]，以 `@aar` 形式引入 |
| Cargo release profile | `panic = "unwind"`（必要，§6.2）、`lto = "thin"`、`codegen-units = 1`、`strip = "symbols"`；另保留未 strip 的版本以便解析當機堆疊 |
| 建置檢查 | CI 檢查所有 Cargo profile 不得出現 `panic = "abort"`，出現就失敗 |

### 7.2 16 KB 對齊與 .so 檢查

修正：D26

- 對每個 ABI 的 `libudc_core.so` 與 `libjnidispatch.so` 執行 `llvm-readelf -l`，所有 `LOAD` segment 的 Align 都必須 ≥ `0x4000`；另以 APK Analyzer 或 lint 的 16 KB 檢查確認 [R8]。
- 若因故使用 r28 以前的 NDK，加上 `-C link-arg=-Wl,-z,max-page-size=16384`。
- 在 16 KB 頁面的 Android 15 以上模擬器映像檔執行 smoke test：App 啟動、`core_version()` 呼叫成功。

### 7.3 體積與 R8 keep 規則

修正：D26

- R8 規則保留 JNA（`-keep class com.sun.jna.** { *; }`、`-keep class * implements com.sun.jna.** { *; }`）與 UniFFI 產生的套件。
- 以 App Bundle 依 ABI 拆分；每次發布記錄各 ABI 的 `.so` 大小，初始目標 `arm64-v8a` ≤ 6 MiB。

---

## 8. 路線圖

時程皆為估算，以單人開發計；每個 Phase 結束時依「出口條件」判定是否進入下一階段，未達成時依「決策點」處理。

### 8.1 Phase 0：Caper S5+ 實機偵察（估 1 週）

修正：D05, D27, D28, D35

**安全規則**

- 先備份 SD 卡內容，偵察期間改用測試用記憶卡。
- 先被動側錄原廠 App 的流量（例如以 PCAPdroid 免 root 擷取）；只送出側錄中出現過的指令。
- 若擷取不到，只以 PC 測試 [R2] 中的唯讀查詢指令（3012、3014、3015、3016、3017、3024）。
- 禁止盲掃 cmd 編號；永不送出 3010（格式化）、3011（重設）、3013（韌體更新）、4003、4004（刪檔）。社群資料指出部分指令可能讓機器當機或重開 [R2]。

**工作**

1. 確認 V01–V11（§11.1）。側錄中沒有出現 `set_recording` 指令時，視為裝置不具備該能力，不自行試送。
2. 以 ffprobe 確認錄影檔格式、視訊與音訊編碼、前後鏡頭是否為獨立檔案。
3. 建立樣本語料：正常錄影、斷電截斷（錄影中拔電源）、事件鎖定、停車模式。

#### 出口條件

- 產出：`Caper S5+ 協定實測紀錄.md`，V01–V11 每項都有結論（確認的值，或「不支援」）。
- 產出：樣本語料至少 10 個檔案，其中至少 2 個為斷電截斷檔，每個附 ffprobe 輸出。
- V01–V11 的結論已回寫到 §2.4 範例 profile 與 §11.1，共 11 項。

#### 決策點

- 晶片不是 Novatek（V09）→ 新增 `DashcamDriver` 實作，重估 Phase 1 範圍。
- 錄影檔為 MP4（V05）→ remux 移出 MVP 的關鍵路徑（保留給 TS 機型）。
- live view 為 H.265（V06）→ 評估 `retina`＋MediaCodec 備案，或本版不支援即時畫面，回問使用者。
- 下載不需暫停錄影（V10）→ `pause_recording_on_download` 維持 `false`，看門狗只套用在 live view（若 V02 顯示會停錄）。
- 已在錄影時再送開啟指令會有副作用（V11）→ §4.4 的恢復嘗試改為「先查詢，停錄才送出開啟指令，再查詢確認」，並重新評估 1.5 s 的上限。

### 8.2 Phase 1：Rust core PoC（估 2–3 週）

修正：D01, D21, D33, D36

**工作**

1. 從第一天就使用單一 profile 的 TOML（Caper S5+），由 `ProfileCatalog` 載入；不先寫死再於後期抽離（v3.0.0 把 TOML 抽離放在 Phase 3，但架構從一開始就依賴 profile 解析）。
2. remuxer 路線評估（§6.1）：`transmux`、`ts-to-mp4`、自建；記錄授權、功能、樣本通過率。TSConverter 只作為 fallback 分類與錯誤訊息的參考，不移植（修正 D01）。
3. UniFFI＋cargo-ndk＋JNA 建置鏈與 16 KB 檢查（§7）。
4. 原生 socket 綁定 PoC：開著行動數據時，Rust socket 連閘道。
5. Mock Novatek HTTP server 整合測試（§9）。

#### 出口條件

- §9 的必過樣本 100% 通過（與 ffprobe 對照，時長誤差 ≤ 1 個影格時間，影格數相同）。
- 中階 Android 實機 remux 吞吐 ≥ 50 MB/s、峰值記憶體 ≤ 64 MiB（初始目標；實測值寫回 §6.1 第 16 項）。
- `llvm-readelf -l` 檢查 2 個 `.so`（`libudc_core.so`、`libjnidispatch.so`），`LOAD` 對齊皆 ≥ `0x4000`。
- 開著行動數據時，Rust socket 連線閘道成功 10/10 次。
- UniFFI 產生的 Kotlin 綁定可以編譯，沒有重複的方法。
- §9 的 T3、T4 在真正的 Kotlin 綁定上通過（只用 Rust 測試無法驗證 Kotlin 例外的轉換）。

#### 決策點

- 候選 crate 授權不合 → 自建 remuxer，Phase 1 延長。
- remuxer 無法通過必過樣本 → 觸發 §1.2 放棄條件，回問使用者是否改評估 Media3 Transformer（牴觸 U3）。
- 原生 socket 不受綁定影響 → 採用 §6.4 的 `android_setsocknetwork` 備案。

### 8.3 Phase 2：Android MVP（估 3–4 週）

修正：D34

**工作**：完整使用者流程（§3.3）、`TransferService`、MediaStore 匯出、看門狗、live view。

#### 出口條件

- 端到端：選機型 → 連線 → 下載 3 個檔案 → 系統相簿可播放到結尾，連續 5 次成功。
- 取消時限：依 §4.4 的表，每種情境量測 20 次，從 `cancel()` 到 `transfer()` 返回的 P95：未送出過暫停指令 ≤ 1 s、`User` ≤ 5 s、`ServiceTimeout` ≤ 2 s、`NetworkLost` ≤ 1 s。後三項在「送出過暫停指令」的情況下，不需要停錄的機型以 Mock 伺服器量測。
- `onTimeout`：以測試用的縮短逾時模擬 10 次，10/10 在 2 s 內呼叫 `stopSelf()`。
- 看門狗（僅在 V02 或 V10 顯示需要停錄時）：停錄期間強制結束 App 5 次，下次連線 5/5 確認恢復錄影；不需要停錄時記為 0 個適用情境並寫明理由。

### 8.4 Phase 3：多 profile 與診斷匯出（估 2–3 週）

修正：D29

**工作**

1. 診斷匯出：記錄 probe、韌體版本、清單回應的結構（不含影像），供撰寫新 profile；使用者分享前可檢視內容。
2. 其他品牌必須先做與 Phase 0 相同的偵察，才新增 profile（v3.0.0 未查證就列入 Mio、VIOFO、70邁）。

#### 出口條件

- 產出：診斷匯出檔的格式說明與 1 份範例。
- 新增至少 1 個非 Caper 機型的 profile，並通過 §9 的 profile 測試。

---

## 9. 測試與驗收策略

修正：D27, D31, D32, D33, D34, D35, D36, D37, D38

| 層級 | 內容 | 工具 |
| :-- | :-- | :-- |
| Rust 單元測試 | TOML 解析與驗證、模板變數、路徑正規化、前後鏡頭分類、33-bit 迴繞 | `cargo test`、property test |
| remux 黃金測試 | 樣本語料逐檔 remux，與 ffprobe 對照 | `cargo test`＋ffprobe |
| Fuzz | TS demux、XML 清單解析，每個目標每次發布前至少執行 1 小時 | cargo-fuzz |
| 整合測試 | Mock Novatek HTTP server：支援與不支援 Range、續傳回 200、慢速回應、中途斷線、超大清單、錯誤狀態碼 | Rust 測試伺服器 |
| Android 儀器測試 | `NetworkBinder`（開著行動數據時綁定）、`TaskStore` 持久化、啟動時掃描、匯出取消、回呼例外轉換 | AndroidX Test |
| 實機手動測試 | Phase 2 出口條件中的端到端、看門狗、取消、`onTimeout` | Caper S5+ |

**失敗路徑與錄影安全測試**（必過；「Mock」指 Mock Novatek HTTP server）

| ID | 情境 | 通過標準 | 層級 |
| :-- | :-- | :-- | :-- |
| T1 | 暫停指令逾時，但裝置已停錄 | 送出恢復指令；旗標保留到兩次確認都成功 | Mock＋儀器測試 |
| T2 | 裝置在第一次確認之後、3 s 內才停錄 | 第二次確認時恢復錄影，之後才清除旗標 | Mock＋儀器測試 |
| T3 | `before_pause` 回傳 `false`、拋出 `RuntimeException`、拋出具名的 `UdcException`、拋出 `Error` | 四種情況下，Mock 收到的暫停指令數都是 0，API 回傳 `CallbackFailed` | 儀器測試（真正的 Kotlin 綁定） |
| T4 | `on_progress` 拋出例外 | 不 panic，傳輸完成 | 儀器測試（真正的 Kotlin 綁定） |
| T5 | 暫停指令或錄影狀態查詢卡住時，以 `User`、`ServiceTimeout` 取消 | 返回時間符合 §4.4 的表 | Mock |
| T6 | `ServiceTimeout`、`NetworkLost` 覆蓋 `User`，包含恢復進行中才斷線 | 恢復次數與返回時間符合 §4.4；任務仍進入 `Cleanup` | Mock＋儀器測試 |
| T7 | keepalive 卡住時需要恢復錄影 | 恢復指令立即送出，keepalive 得到 `Cancelled(Preempted)` | Mock |
| T8 | §5.5 續做表的每一列，以及續做時空間不足 | 從正確的階段續做；`source.part` 已完整時，Mock 沒有收到錄影查詢、停錄或下載請求；空間不足時不刪除可沿用的檔案 | Mock＋儀器測試 |
| T9 | live view 進入前的錄影狀態為 `Stopped`、`Unknown`；以及不會停錄的機型 | `Stopped` 直接進入且不寫旗標；`Unknown` 回傳 `PauseNotAllowed`；不會停錄的機型不送查詢 | Mock |
| T10 | profile 的 live view 會停錄，但缺少錄影查詢或控制能力 | profile 載入成功，`live_transport` 為 `None`，下載正常 | Rust 單元測試＋Mock |
| T11 | 有 A 機型的旗標時，連上 B 機型 | 旗標不自動清除，B 沒有收到開啟錄影的指令；連著 B 時重試 A 機型未完成的下載，任務留在 `Queued`，沒有向 B 發出請求；按「我已確認」後清除旗標 | 儀器測試 |
| T12 | 旗標已逾 24 小時 | 不自動送出開啟指令；查到在錄影時清除旗標 | 儀器測試 |
| T13 | `before_pause` 返回後立即終止 App 程序 | 重新啟動後旗標仍在，並顯示警示 | 儀器測試 |
| T14 | 在四個時點終止 App 程序：發布後、標記完成前；標記完成後、刪工作檔前；插入相簿項目後、記錄 URI 前；記錄 URI 後、複製途中 | 重新啟動後，已發布的影片保留且不重複匯出；未發布項目都已刪除；已完成任務的工作檔沒有殘留；未完成的任務保留 `output.mp4`、可以續做 | 儀器測試 |
| T15 | 匯出途中取消，以及匯出途中 `onTimeout` | 複製停止，沒有殘留的未發布項目；`onTimeout` 後 `output.mp4` 保留、可以續做 | 儀器測試 |
| T16 | `shutdown()` 重複呼叫、在 `transfer()` 執行中呼叫、呼叫之後再使用 API；以及只呼叫 `close()` | 2 s 內結束，不當機；執行中的 `transfer()` 嘗試恢復 1 次後回傳 `Cancelled(ServiceTimeout)`；之後的 API 回傳 `SessionClosed`，`health()` 回傳 `Broken`；只呼叫 `close()` 時執行緒也會停止 | Mock＋儀器測試 |
| T17 | `Ready` 閒置時，記錄器停止回應 keepalive；以及自建執行緒 panic | `health()` 分別回傳 `KeepaliveFailing` 與 `Broken`；Repo 自動重建一次，再次發生時進入 `Unbound`，沒有無限重建 | Mock＋儀器測試 |

**樣本語料與必過標準**

- 語料來自 Phase 0：正常、斷電截斷、事件鎖定、停車模式；另加入人工製作的檔案（開頭缺 PAT／PMT、時間戳跳躍、含 B-frame）。
- 必過標準：輸出可由 ffprobe 解析；視訊影格數與來源相同（截斷檔以可解碼的完整影格為準）；時長誤差 ≤ 1 個影格時間；`ffprobe -show_packets` 的 DTS 單調遞增；Android 系統相簿與 ExoPlayer 都能播放到結尾。
- 效能量測：在指定的中階實機量測吞吐（MB/s）與峰值記憶體（RSS），各量 5 次取中位數。

**Profile 測試**：每個內建 profile 都要通過解析與驗證，並以至少 5 個真實檔名測試前後鏡頭分類。

---

## 10. iOS 未來版本

修正：D02

本版不做 iOS。以下是已查證的限制，供未來版本規劃參考：

| 項目 | 限制 | 來源 |
| :-- | :-- | :-- |
| 即時畫面 | AVPlayer 不支援 RTSP，v3.0.0 的設計不可行。候選方案：Rust 端解 RTSP（`retina`）後交給 VideoToolbox／`AVSampleBufferDisplayLayer` 硬體解碼，或使用 VLCKit（LGPL） | [R6]、[R10] |
| 開啟 Wi-Fi 設定 | `App-Prefs:` 等私有 URL scheme 會依審核指南 2.5.1 被拒；可評估 `NEHotspotConfiguration`（待驗證） | [R6] |
| 區域網路權限 | iOS 14 起連線區網裝置需要 `NSLocalNetworkUsageDescription`，並會跳出權限提示 | [R6] |
| TS 檔 | AVFoundation 無法讀取 TS，必須使用自有 remuxer；Rust core 的 remuxer 可直接共用 | |
| 上架工具 | 2026-04-28 起上傳 App Store Connect 須使用 Xcode 26 與 iOS 26 SDK | [R6] |
| 背景執行 | 背景下載與轉檔的時間極為有限，需另行設計 | |

**可共用的 Rust core**：profile 解析、Driver、控制通道、下載引擎、remuxer、錄影看門狗規則；需另以 UniFFI 產生 Swift 綁定。

---

## 11. 未決事項與假設

### 11.1 待實機驗證表

修正：D03, D35

| ID | 項目 | 目前假設 | 驗證方式（Phase 0） | 影響章節 |
| :-- | :-- | :-- | :-- | :-- |
| V01 | RTSP URL 路徑 | `rtsp://{host}/xxx.mov`（社群資料 [R2]）；v3.0.0 的 `liveRTSP/av4`、`av5` 無法證實 [R4] | 側錄原廠 App 的 RTSP DESCRIBE | §2.4、§5.2 |
| V02 | live view 進入與離開序列，及進入後是否停錄 | 進入：模式切換＋開啟 live view；離開：關閉 live view；不停錄 | 側錄原廠 App；進入後查詢錄影狀態 | §2.3、§5.2、§6.3 |
| V03 | CGI 指令編號（probe、版本、清單、錄影狀態、錄影開關） | 依 [R2] | 側錄或唯讀指令測試 | §2.4 |
| V04 | 清單路徑格式、目錄與檔名規則（前後鏡頭、鎖定檔） | `A:\` 格式；檔名尾碼 F／R 或 Front／Back 目錄 | 取得清單回應並比對 SD 卡內容 | §2.4、§2.5 |
| V05 | 錄影檔容器（TS 或 MP4） | 未知（Novatek 機型多為 MP4 [R3]） | ffprobe 樣本 | §2.4、§5.3、§6.1 |
| V06 | live view 編碼（H.264 或 H.265） | H.264 | 側錄 SDP | §5.2 |
| V07 | HTTP Range 支援 | 未知 | 以 Range 請求下載並檢查 `206` 與 `Content-Range` | §5.3 |
| V08 | 下載期間能否同時處理 CGI 請求（keepalive） | 不送 keepalive | 下載時送查詢指令並觀察 | §3.2 |
| V09 | 晶片家族 | Novatek | 韌體版本字串、HTTP 回應特徵 | §2.2、§2.4 |
| V10 | 下載時是否必須暫停錄影 | 不需要 | 錄影中下載已關閉的檔案，檢查完整性與錄影是否中斷 | §6.3 |
| V11 | 已在錄影時再送出開啟錄影指令，有無副作用（例如切斷目前的檔案） | 沒有副作用 | 只在側錄中出現過 `set_recording` 時，以測試用記憶卡驗證 | §4.4、§6.3 |

### 11.2 假設

修正：D32, D33, D35, D36

| ID | 假設 | 若不成立 |
| :-- | :-- | :-- |
| A1 | 「只做 Android」指本版範圍，iOS 列未來版本 | 重新規劃 §10 |
| A2 | Caper S5+ 使用 Novatek 晶片（V09） | 新增 Driver（§8.1 決策點） |
| A3 | [R2] 的 CGI 編號適用 Caper S5+（V03） | 依側錄結果改寫 profile |
| A4 | 文件中的 Mermaid 圖以 Mermaid 11 語法為準 | 調整語法 |
| A5 | 平台政策以 2026-11-06 查證結果為準 | 依最新政策更新 §6.4、§7 |
| A6 | 手機與記錄器之間只有一個 HTTP 用戶端（本 App） | 原廠 App 同時連線時可能互相干擾，於說明頁提醒關閉原廠 App |
| A7 | UniFFI 0.32.x 的 Kotlin 綁定行為與 v0.32.0 原始碼一致：自動產生 `close()`，回呼錯誤依 §6.2 的規則轉換 | 依 Phase 1 的 T3、T4 結果調整 §4.2、§6.2 |
| A8 | 裝置已在錄影時，再送出開啟指令沒有副作用（V11） | 恢復嘗試改為先查詢再送出（§8.1 決策點） |
| A9 | 同機型的兩台記錄器無法區分，因為本版不讀取 SSID（決策 T5） | 同時使用兩台同機型時，旗標可能對應到錯的一台；需要改用裝置識別碼作為鍵 |

---

## 附錄 A 參考資料

查證日期：[R1]–[R11] 為 2026-11-06；[R12]、[R13] 為 2026-12-31。

- [R1] DreamOver9183/TSConverter（Python＋FFmpeg 的 TS 轉 MP4 工具，MIT）：https://github.com/DreamOver9183/TSConverter
- [R2] DashCamTalk「Reverse engineering, Web API, Live feed」討論串（Novatek CGI 社群逆向資料，非官方）：https://dashcamtalk.com/forum/threads/reverse-engineering-web-api-live-feed-etc.21057/
- [R3] RobXYZ/viofosync（Novatek／VIOFO 同步工具，MIT）：https://github.com/RobXYZ/viofosync
- [R4] VLCKit issue 705（`liveRTSP/av4` 路徑的唯一出處，裝置不明）：https://code.videolan.org/videolan/VLCKit/-/issues/705
- [R5] Android Developers：Media3 ExoPlayer RTSP：https://developer.android.com/media/media3/exoplayer/rtsp
- [R6] Apple：NSLocalNetworkUsageDescription：https://developer.apple.com/documentation/bundleresources/information-property-list/nslocalnetworkusagedescription ；Upcoming requirements：https://developer.apple.com/news/upcoming-requirements/ ；Guideline 2.5.1 討論：https://developer.apple.com/forums/thread/94665
- [R7] mozilla/uniffi-rs CHANGELOG：https://github.com/mozilla/uniffi-rs/blob/main/CHANGELOG.md
- [R8] Google Play target API 要求：https://developer.android.com/google/play/requirements/target-sdk ；16 KB 頁面：https://developer.android.com/guide/practices/page-sizes ；JNA CHANGES（16 KB 修正）：https://sources.debian.org/src/libjna-java/5.18.1-1/CHANGES.md
- [R9] Android Developers：前景服務逾時：https://developer.android.com/develop/background-work/services/fgs/timeout
- [R10] transmux：https://docs.rs/crate/transmux/latest ；ts-to-mp4：https://rust-digger.code-maven.com/crates/ts-to-mp4 ；retina：https://docs.rs/crate/retina/latest
- [R11] ffmpeg-kit（已退役）：https://github.com/arthenica/ffmpeg-kit ；退役說明（第三方整理）：https://www.itpathsolutions.com/ffmpegkit-shutdown-what-to-do-next
- [R12] mozilla/uniffi-rs issue 2955（Kotlin 綁定不能有名為 `close` 的方法；查證時仍未解決）：https://github.com/mozilla/uniffi-rs/issues/2955
- [R13] UniFFI 使用手冊：Foreign traits（回呼的錯誤處理與 `UnexpectedUniFFICallbackError`）：https://mozilla.github.io/uniffi-rs/latest/foreign_traits.html
