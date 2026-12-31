# 通用型行車記錄器行動端控制系統
## 軟體系統分析與設計規格書 (UML Software Architecture Specification)

---

### 文件資訊 (Document Metadata)
- **專案名稱**：Universal Dashcam Client (UDC-Mobile)
- **文件版本**：v3.0.0 (Kotlin / Swift + Rust 混合架構與動態設定檔重構版)
- **架構模式**：Three-Tier Hybrid Architecture (Native UI & OS + UniFFI Bridge + Rust Core)
- **目標平台**：Android 10+ (`arm64-v8a`) / iOS 14+ (`aarch64-apple-ios`)
- **關鍵技術參考**：MPEG-TS 轉 MP4 封裝參考 [DreamOver9183/TSConverter](https://github.com/DreamOver9183/TSConverter) 並以 Rust 重構核心

---

## 1. 系統架構總覽與工程決策 (Architecture Overview & Decisions)

### 1.1 「Kotlin / Swift + Rust」三層混合架構職責劃分
為兼顧行動作業系統底層 API 的高相容性與二進位資料處理的高效能，系統摒棄極端的「純原生雙倍開發」與不切實際的「全 Rust 跨平台 UI」，採納職責邊界清晰的三層混合架構：

| 架構分層 | 採用技術棧 | 核心職責範疇 | 架構邊界原則 |
| :--- | :--- | :--- | :--- |
| **原生層 (Native Layer)** | **Kotlin** (Jetpack Compose) / **Swift** (SwiftUI) | 1. 使用者介面渲染與頁面導航<br/>2. App 生命週期監聽 (`onResume` / `scenePhase`)<br/>3. 系統級網路 API（跳轉系統 Wi-Fi 設定、`bindProcessToNetwork`）<br/>4. 硬體加速解碼與串流播放（`ExoPlayer` / `AVPlayer`）<br/>5. 系統相簿寫入（`MediaStore` / `PhotoKit`） | **嚴禁由 Rust 透過 FFI 反向硬調系統網路或硬體解碼 API**，將系統耦合留在原生層解決。 |
| **介接層 (Bridge Layer)** | **UniFFI** (Mozilla) / **C ABI** | 1. 自動生成 Kotlin / Swift 強型別綁定碼<br/>2. 跨語言異常攔截（將 Rust `Panic` 轉為型別安全之 `Result/Error`）<br/>3. 非同步任務取消控制（`CancellationToken`）與進度回呼 | 保持介面粗粒度（Coarse-grained FFI），避免在單一 $188\text{-byte}$ 封包迴圈上頻繁跨越 FFI 邊界。 |
| **跨平台核心層 (Rust Core)** | **Rust** (`udc-core` crate) | 1. 動態設定檔解析（JSON / TOML Profile Engine）<br/>2. 行車記錄器通訊協定狀態機（HTTP CGI / JSON-RPC / XML 解析）<br/>3. 具備斷點續傳、重試與 I/O 抑制之分塊下載引擎<br/>4. **TS $\rightarrow$ MP4 二進位解封裝與重封裝引擎**（Demux / Remux） | 純計算與純網路協定邏輯，零平台 UI 依賴，單一源碼同時編譯為 Android `.so` 與 iOS `.xcframework`。 |

### 1.2 拒絕「全 Rust 架構」之三大工程痛點分析
1. **原生系統 API 整合成本極高**：行動端 Wi-Fi 掃描、DHCP 資訊讀取與無外網通道強制綁定（如 Android `ConnectivityManager`、iOS `NEHotspotConfiguration`）深度依賴作業系統框架與權限模型，若強行在 Rust 層封裝，將引入大量脆弱的 JNI / Objective-C Runtime 反射代碼。
2. **避免重複造輪子（硬體解碼生態）**：Android 的 `MediaCodec`（透過 `ExoPlayer`）與 iOS 的 `VideoToolbox`（透過 `AVPlayer`）已針對 H.264 / H.265 直播串流提供極低功耗的硬體加速解碼與 `SurfaceView` / `Metal` 直接渲染。在 Rust 內自建軟解或跨 FFI 傳遞解碼幀會造成嚴重的記憶體頻寬瓶頸與發熱。
3. **FFI 維護與除錯複雜度**：跨語言邊界會引入複雜的型別轉換、非同步 Runtime（Tokio vs Kotlin Coroutines / Swift Concurrency）生命週期對齊，以及跨 FFI 邊界的 Unwind Panic 未定義行為（UB）風險。因此必須將 FFI 接觸面收斂至最小。

---

## 2. 動態設定檔映射模型 (Decoupled Profile Resolution Architecture)

### 2.1 修正「品牌直接對應晶片」之架構隱患
在實際硬體生態中，**相同的 SoC 晶片（例如聯詠 Novatek NT96675）在不同品牌、甚至同品牌不同代工型號與韌體版本之間，其 HTTP CGI 編號、RTSP 串流路徑、Basic Auth 驗證機制及 MicroSD 卡目錄結構（如 `/DCIM/Movie` vs `/Movie/Front`）往往存在顯著差異**。

因此，系統廢除寫死的 $\text{Brand} \rightarrow \text{Chipset}$ 硬編碼邏輯，改為四階動態解析鏈，並外置為可獨立熱更新與版本化管理的 **TOML / JSON 設定檔**：

$$\text{Brand (品牌)} \longrightarrow \text{Device Model (機型)} \longrightarrow \text{Firmware Profile (韌體特徵檔)} \longrightarrow \text{Protocol Driver (通訊驅動)}$$

- **對使用者保持極簡**：使用者在 UI 上依然只需選擇「品牌」與「型號」（甚至僅選品牌後由設定檔提供預設型號），底層的 `Firmware Profile` 與 `Protocol Driver` 映射完全由 Rust Core 讀取設定檔動態裝載。

### 2.2 版本化裝置設定檔規格範例 (`device_profiles.toml`)

```toml
schema_version = "1.0.0"

# 第一層：品牌與機型定義 (供 Native UI 渲染選擇清單)
[[brands]]
brand_id = "caper"
display_name = "Caper"
models = [
    { model_id = "caper_s5_plus", display_name = "S5+ (前後雙錄)", profile_ref = "novatek_caper_v1" },
    { model_id = "caper_s3_plus", display_name = "S3+ (單前鏡)", profile_ref = "novatek_single_v1" }
]

[[brands]]
brand_id = "mio"
display_name = "Mio"
models = [
    { model_id = "mivue_868w", display_name = "MiVue 868W / 935W", profile_ref = "novatek_mio_v2" }
]

# 第二層：Firmware Profile 與 Protocol Driver 參數映射 (由 Rust Core 解析執行)
[profiles.novatek_caper_v1]
protocol_driver = "novatek_http_cgi"
default_gateway = "192.168.1.254"
dual_camera_supported = true
pause_recording_on_download = true
container_format = "MPEG_TS"

[profiles.novatek_caper_v1.endpoints]
heartbeat_cmd = "/?custom=1&cmd=3016"
file_list_cmd = "/?custom=1&cmd=3015"
record_ctrl_cmd = "/?custom=1&cmd=2001&par={state}"
rtsp_front_url = "rtsp://{ip}/liveRTSP/av4"
rtsp_rear_url = "rtsp://{ip}/liveRTSP/av5"
sd_front_dir_pattern = "^/Movie/Front/.*\\.(TS|ts)$"
sd_rear_dir_pattern = "^/Movie/Back/.*\\.(TS|ts)$"
```

---

## 3. 系統元件塑模與操作動線 (Component & Activity Modeling)

### 3.1 混合架構系統元件圖 (UML Component Diagram)

```
+===================================================================================+
|                        行動端應用程式 (Mobile Application)                        |
|                                                                                   |
|  +-----------------------------------------------------------------------------+  |
|  | 原生層 Native Layer (Kotlin / Jetpack Compose | Swift / SwiftUI)            |  |
|  |                                                                             |  |
|  |  +----------------------+  +-----------------------+  +------------------+  |  |
|  |  | UI & Navigation      |  | OS Network Integrator |  | Hardware Player  |  |  |
|  |  | - 品牌/機型選擇頁    |  | - 跳轉系統 Wi-Fi 介面 |  | (ExoPlayer /     |  |  |
|  |  | - 密碼小字提醒引導頁 |  | - onResume 狀態偵測   |  |  AVPlayer)       |  |  |
|  |  | - 即時畫面/紀錄雙模式|  | - bindProcessToNetwork|  | - 單前/單後/雙鏡 |  |  |
|  |  +----------+-----------+  +-----------+-----------+  +--------+---------+  |  |
|  +-------------|--------------------------|-----------------------|------------+  |
|                |                          |                       | (RTSP URL)    |
|  +=============v==========================v=======================|============+  |
|  | 跨語言介接層 Bridge Layer (UniFFI / C ABI)                     |            |  |
|  |  - 型別轉換 / Error Mapping / Panic 攔截 (`catch_unwind`)      |            |  |
|  |  - 非同步任務取消控制 (`CancellationToken`) 與進度 Callback    |            |  |
|  +=============|==========================|=======================|============+  |
|                |                          |                       |               |
|  +-------------v--------------------------v-----------------------v------------+  |
|  | 跨平台核心層 Rust Core (`udc-core` Static/Dynamic Library)                  |  |
|  |                                                                             |  |
|  |  +----------------------+  +-----------------------+  +------------------+  |  |
|  |  | Profile Engine       |  | Protocol & Download   |  | TS -> MP4 Engine |  |  |
|  |  | - TOML/JSON 解析     |  | - CGI / XML / JSON    |  | (TSConverterCore)|  |  |
|  |  | - Brand -> Model ->  |  | - 錄影抑制狀態保護    |  | - 188B TS Demux  |  |  |
|  |  |   Profile -> Driver  |  | - HTTP Range 斷點續傳 |  | - SPS/PPS & PTS  |  |  |
|  |  +----------------------+  +-----------------------+  | - ISO MP4 Remux  |  |  |
|  |                                                       +------------------+  |  |
|  +-----------------------------------------------------------------------------+  |
+===================================================================================+
```

#### Mermaid 元件圖語法
```mermaid
flowchart TB
    subgraph Native ["原生層 Native Layer (Kotlin / Swift)"]
        UI["UI 導航與狀態<br/>(品牌選擇 / 密碼提示 / 模式切換)"]
        OSNet["OS 網路整合模組<br/>(跳轉系統 Wi-Fi / bindProcessToNetwork)"]
        HWPlayer["硬體解碼播放器<br/>(ExoPlayer / AVPlayer)<br/>支援：單前 / 單後 / 前後同框"]
    end

    subgraph Bridge ["介接層 Bridge Layer (UniFFI / C ABI)"]
        FFI["UniFFI 綁定介面<br/>(Panic 攔截 / CancellationToken / 進度回呼)"]
    end

    subgraph RustCore ["跨平台核心層 Rust Core (udc-core)"]
        ProfEng["設定檔解析引擎<br/>(Brand -> Model -> Profile -> Driver)"]
        ProtoEng["通訊協定與續傳下載器<br/>(CGI 控制 / HTTP Range / 重試狀態機)"]
        RemuxEng["TS -> MP4 轉封裝引擎<br/>(188B Demux / PTS-DTS 對齊 / MP4 Mux)"]
    end

    UI --> OSNet
    UI --> HWPlayer
    UI --> FFI
    OSNet --> FFI
    FFI --> ProfEng
    FFI --> ProtoEng
    FFI --> RemuxEng
    ProfEng -.->|提供 RTSP 模板| HWPlayer
    ProfEng --> ProtoEng
```

---

### 3.2 使用者操作流程活動圖 (UML Activity Diagram)

完整保留您定義的操作動線，並標註「原生層」與「Rust 核心層」的協作邊界：

```mermaid
flowchart TD
    Start(["使用者開啟 APP (Native UI)"]) --> LoadTOML["Rust Core 載入 TOML 設定檔<br/>回傳品牌與機型清單"]
    LoadTOML --> SelectBrand["1. 使用者選擇品牌/機型<br/>(UI 完全隱藏晶片組與底層協定資訊)"]
    SelectBrand --> WifiGuide["2. 顯示網路登入說明介面<br/>(小字提示：若網路有密碼，請查閱官方說明書)"]
    WifiGuide --> JumpOS["Native 調用系統 Intent<br/>跳轉手機系統 Wi-Fi 設定介面"]
    JumpOS --> UserConnect["使用者選擇行車記錄器 Wi-Fi 並返回 APP"]
    UserConnect --> NativeBind["Native 偵測 onResume<br/>執行 bindProcessToNetwork 並讀取 Gateway IP"]
    NativeBind --> InitRustSession["透過 UniFFI 初始化 Rust ProtocolDriver"]
    InitRustSession --> ModeHub{"3. 模式選擇介面"}

    ModeHub -->|選擇：即時畫面| LiveMode["4A. 即時畫面模式 (Native HW Player)"]
    LiveMode --> GetRtsp["向 Rust Core 取得當前 Profile 之 RTSP URL"]
    GetRtsp --> LensView["切換檢視模式 (ExoPlayer / AVPlayer)：<br/>1. 單獨前鏡頭顯示<br/>2. 單獨後鏡頭顯示<br/>3. 前後鏡頭同時顯示"]

    ModeHub -->|選擇：影像紀錄| RecordMode["4B. 影像紀錄模式 (Rust Core 主導)"]
    RecordMode --> ListFiles["Rust Driver 解析 SD 卡目錄並回傳影片清單"]
    ListFiles --> DownloadTS["Rust 下載引擎執行：<br/>1. 發送暫停錄影指令<br/>2. HTTP Range 分段下載 .TS 至手機暫存<br/>3. 恢復錄影狀態"]
    DownloadTS --> RustRemux["Rust TSConverter 引擎執行：<br/>解析 188B TS 封包、校正 PTS/DTS、<br/>無損重封裝匯出 .MP4"]
    RustRemux --> SaveGallery["Native 將 .MP4 寫入系統相簿"]
```

---

## 4. 靜態結構與跨語言介面設計 (Static Structure & FFI Contract)

### 4.1 系統類別圖 (UML Class Diagram)

```mermaid
classDiagram
    direction TB

    namespace NativeLayer_Kotlin_Swift {
        class AppNavigationViewModel {
            +selectBrandAndModel(brandId: String, modelId: String)
            +onWifiSettingsReturned()
        }
        class SystemWifiCoordinator {
            +String passwordHintText
            +openSystemWifiSettings()
            +bindToActiveWifiNetwork() String?
        }
        class DualCamPlayerController {
            -ExoPlayer frontPlayer
            -ExoPlayer rearPlayer
            +switchDisplayMode(mode: DisplayMode)
            +playStreams(frontRtsp: String, rearRtsp: String?)
        }
    }

    namespace UniFFI_Bridge {
        class UdcCoreFacade {
            <<UniFFI Interface>>
            +loadBrandCatalog(tomlPath: String) List~BrandNode~
            +createSession(modelId: String, gatewayIp: String) Arc~DashcamSession~
            +remuxTsToMp4(inputPath: String, outputPath: String, listener: RemuxProgressListener, token: CancelToken) Result~Unit, UdcError~
        }
    }

    namespace RustCore_udc_core {
        class ProfileRegistry {
            -HashMap~String, FirmwareProfile~ profiles
            +resolveProfile(modelId: String) FirmwareProfile
        }
        class ProtocolDriverTrait {
            <<Rust Trait>>
            +fetchMediaList() Result~Vec~RemoteFile~~
            +setRecording(active: bool) Result~Unit~
            +buildRtspUrls() StreamUrls
        }
        class RangeDownloadEngine {
            +downloadWithPauseGuard(file: RemoteFile, dest: PathBuf, token: CancelToken) Result~PathBuf~
        }
        class TsRemuxEngine {
            +remuxFile(tsPath: PathBuf, mp4Path: PathBuf) Result~RemuxStats~
            -parsePatPmt(packet: &[u8; 188])
            -extractNalAndRebuildPtsDts()
            -writeMoovAndMdatBoxes()
        }
    }

    AppNavigationViewModel --> SystemWifiCoordinator : Controls OS Wi-Fi
    AppNavigationViewModel --> UdcCoreFacade : Calls via UniFFI
    DualCamPlayerController --> UdcCoreFacade : Gets RTSP URLs
    UdcCoreFacade --> ProfileRegistry : Resolves Config
    UdcCoreFacade --> ProtocolDriverTrait : Dispatches Commands
    UdcCoreFacade --> RangeDownloadEngine : Triggers Download
    UdcCoreFacade --> TsRemuxEngine : Triggers TS -> MP4
```

### 4.2 UniFFI 跨語言介面契約定義 (`udc_core.udl`)
為確保 Kotlin 與 Swift 雙端呼叫的安全性与可取消性，介面定義如下：

```idl
namespace udc_core {
    [Throws=UdcError]
    sequence<BrandItem> load_brand_catalog(string toml_content);
};

[Error]
enum UdcError {
    "NetworkTimeout",
    "DeviceCommandRejected",
    "UnsupportedFirmwareProfile",
    "TsSyncByteCorrupted",
    "MissingSpsPpsHeaders",
    "IoError",
    "CancelledByUser",
    "InternalPanic"
};

enum LensViewMode {
    "FrontOnly",
    "RearOnly",
    "DualSimultaneous"
};

dictionary LiveStreamUrls {
    string front_rtsp_url;
    string? rear_rtsp_url;
    boolean supports_concurrent_rtsp;
};

callback interface TransferProgressCallback {
    void on_progress(u64 processed_bytes, u64 total_bytes, string phase);
};

interface CancellationToken {
    constructor();
    void cancel();
    boolean is_cancelled();
};

interface DashcamSession {
    [Throws=UdcError]
    constructor(string model_id, string gateway_ip);

    LiveStreamUrls get_live_stream_urls();

    [Throws=UdcError]
    sequence<RemoteMediaFile> fetch_sd_card_files();

    [Throws=UdcError]
    void download_and_export_mp4(
        RemoteMediaFile file,
        string temp_ts_path,
        string output_mp4_path,
        TransferProgressCallback callback,
        CancellationToken cancel_token
    );
};
```

---

## 5. 動態行為塑模 (Dynamic Behavioral Modeling)

### 5.1 循序圖一：選品牌、跳轉系統 Wi-Fi 與初始化 Rust Session

```mermaid
sequenceDiagram
    autonumber
    actor User as 使用者
    participant UI as Native UI<br/>(Compose / SwiftUI)
    participant OSNet as Native OSWiFi<br/>(Kotlin / Swift)
    participant FFI as UniFFI Bridge
    participant Rust as Rust Core<br/>(ProfileRegistry)

    User->>UI: 開啟 APP
    UI->>FFI: load_brand_catalog(device_profiles.toml)
    FFI->>Rust: 解析 Brand -> Model 樹狀清單
    Rust-->>UI: 回傳品牌清單 (隱藏晶片與協定細節)
    User->>UI: 選擇品牌與機型 (如 Caper -> S5+)
    UI-->>User: 顯示網路登入說明頁<br/>小字：「若網路有密碼，請查閱官方說明書」
    User->>UI: 點擊「前往手機 Wi-Fi 設定」
    UI->>OSNet: openSystemWifiSettings()
    User->>OSNet: 於系統設定連上行車記錄器 Wi-Fi 並返回 APP
    OSNet->>OSNet: onResume 觸發 bindProcessToNetwork()<br/>取得 DHCP Gateway IP (如 192.168.1.254)
    UI->>FFI: DashcamSession::new("caper_s5_plus", "192.168.1.254")
    FFI->>Rust: 載入 novatek_caper_v1 Profile 並實例化 Driver
    Rust-->>UI: Session 就緒
    UI-->>User: 自動進入【模式選擇頁：即時畫面 / 影像紀錄】
```

### 5.2 循序圖二：即時畫面模式（原生硬體解碼 + 前後鏡頭視角切換）

```mermaid
sequenceDiagram
    autonumber
    actor User as 使用者
    participant UI as Native 即時畫面 UI
    participant Player as Native 硬體播放器<br/>(ExoPlayer / AVPlayer)
    participant FFI as UniFFI Bridge
    participant Cam as 行車記錄器 RTSP

    User->>UI: 點選【即時畫面】
    UI->>FFI: session.get_live_stream_urls()
    FFI-->>UI: LiveStreamUrls (front: av4, rear: av5)
    UI->>Player: 預設啟動【單獨前鏡頭】(FrontOnly)
    Player->>Cam: RTSP PLAY av4 (RTP-over-TCP, 硬體解碼)
    Cam-->>UI: 渲染前鏡頭畫面

    User->>UI: 點選切換【單獨後鏡頭】(RearOnly)
    UI->>Player: 釋放 av4，載入 av5
    Player->>Cam: RTSP PLAY av5 (RTP-over-TCP)
    Cam-->>UI: 渲染後鏡頭畫面

    User->>UI: 點選切換【前後同時顯示】(DualSimultaneous)
    UI->>Player: 切換為上下分割 / 子母畫面佈局
    Player->>Cam: 根據 supports_concurrent_rtsp 同步拉流或雙軌渲染
    Cam-->>UI: 同時顯示前鏡頭 + 後鏡頭即時影像
```

### 5.3 循序圖三：SD 卡紀錄回傳與 Rust `TSConverter` 匯出 MP4

```mermaid
sequenceDiagram
    autonumber
    actor User as 使用者
    participant UI as Native 影像紀錄 UI
    participant FFI as UniFFI Bridge
    participant DlEng as Rust 下載引擎
    participant Remux as Rust TS->MP4 引擎
    participant Cam as 行車記錄器 (SD 卡)

    User->>UI: 點選【影像紀錄】
    UI->>FFI: session.fetch_sd_card_files()
    FFI->>DlEng: 請求目錄並依正規表示式過濾前後鏡頭檔案
    DlEng->>Cam: HTTP GET /?custom=1&cmd=3015
    Cam-->>UI: 顯示 SD 卡影片清單

    User->>UI: 選取影片並點擊「回傳手機並匯出 MP4」
    UI->>FFI: download_and_export_mp4(file, temp.ts, out.mp4, cb, token)
    
    Note over DlEng,Cam: 階段一：Rust 斷點續傳與 I/O 保護
    DlEng->>Cam: 暫停錄影 (cmd=2001&par=0)
    loop 分塊讀取與回呼進度 (檢查 token.is_cancelled())
        DlEng->>Cam: HTTP GET *.TS (Range: bytes=offset-)
        Cam-->>DlEng: 206 Partial Content (寫入 temp.ts)
        DlEng-->>UI: cb.on_progress(downloaded, total, "DOWNLOADING")
    end
    DlEng->>Cam: 恢復錄影 (cmd=2001&par=1)

    Note over DlEng,Remux: 階段二：Rust 二進位無損轉封裝 (TS -> MP4)
    DlEng->>Remux: remux_file(temp.ts, out.mp4)
    Remux->>Remux: 1. 188-byte Sync(0x47) 對齊與 PID 分離<br/>2. 解析 SPS/PPS 並處理 PTS/DTS 時間戳單調遞增<br/>3. 封裝 ftyp / moov(前置) / mdat 寫入 out.mp4
    Remux-->>UI: cb.on_progress(100%, "COMPLETED")
    UI->>UI: 將 out.mp4 寫入系統 MediaStore / PhotoKit 並刪除 temp.ts
    UI-->>User: 提示「已匯出 MP4 至手機相簿」
```

---

## 6. 關鍵工程風險評估與防禦設計 (Engineering Risks & Mitigations)

### 6.1 Rust TS $\rightarrow$ MP4 轉封裝引擎之深層技術風險
將 `.TS`（MPEG-2 Transport Stream）轉為 `.MP4`（ISO Base Media File Format）雖不涉及影像重編碼（Transcoding），但絕非單純剝除 $188\text{-byte}$ 標頭即可播放。參考 `DreamOver9183/TSConverter` 並以 Rust 實作時，必須處理以下四個核心難點：

1. **PTS / DTS 時間戳迴繞與不連續 (Timestamp Rollover & Discontinuity)**：
   - MPEG-TS 的 PTS/DTS 為 $33\text{-bit}$ 計數器（時鐘頻率 $90\text{ kHz}$），行車記錄器在循環錄影切檔或壓縮延遲時，常出現首幀時間戳非零、DTS 大於 PTS、或時間戳跳變。
   - **對策**：Rust 引擎必須記錄首個有效 Video PES 的 `base_dts`，將所有後續封包正規化歸零（$\text{Normalized DTS} = \text{DTS} - \text{base\_dts}$），並強制檢查單調遞增（Monotonicity），否則 iOS `AVPlayer` 會拒絕播放或黑畫面。
2. **B-Frame 與 Composition Time Offset (`ctts` Box)**：
   - 若行車記錄器 H.264/H.265 編碼含有 B-Frame，其顯示順序（PTS）與解碼順序（DTS）不同。
   - **對策**：在封裝 MP4 `stbl` 表時，除計算 `stts`（Decoding Time to Sample）外，當 $\text{PTS} \neq \text{DTS}$ 時必須生成 `ctts`（Composition Time to Sample）Box，確保畫面不發生前後跳幀抖動。
3. **SPS / PPS / VPS 參數集萃取與 Annex-B 轉 AVCC/HVCC**：
   - TS 流採用的是 **Annex-B** 格式（以起始碼 `0x000001` 或 `0x00000001` 分隔 NALU，且 SPS/PPS 散落在每個 IDR 關鍵幀前）；而標準 MP4 容器要求 **AVCC / HVCC** 格式（以 $4\text{-byte}$ 大端序長度欄位取代起始碼，且必須將 SPS/PPS/VPS 集中寫入 `stsd` 內的 `avcC` / `hvcC` Box）。
   - **對策**：Rust 掃描器需在首個 IDR 幀前攔截 NALU Type $7$ (SPS) 與 Type $8$ (PPS)（或 HEVC 之 Type $32, 33, 34$），使用零拷貝切片（Slice）將起始碼改寫為 NALU 長度。
4. **音訊軌相容性 (Audio Stream Compatibility)**：
   - 部分低階機型音訊採用 MP2、PCM (G.711 $\mu$-law) 或含 ADTS 標頭的 AAC。
   - **對策**：若為 ADTS AAC，需剝除 $7\text{-byte}$ (或 $9\text{-byte}$) ADTS Header 並生成 $2\text{-byte}$ `AudioSpecificConfig` (`esds` Box)；若為非 MP4 標準相容之 G.711 PCM，Rust 層需內建輕量級 PCM 轉 AAC 或支援靜音軌封裝降級，避免因音訊軌格式不合法導致整支 MP4 無法匯入系統相簿。
5. **效能指標與實機 Benchmark 驗證**：
   - 轉檔速度高度受限於手機 Flash I/O 吞吐量（特別是同時讀寫檔案與計算 `moov` 偏移）。規格中之目標（如 $100\text{ MB} \le 3.0\text{ s}$）**不得作為預設假設**，必須在第一階段 PoC 透過中階 Android 實機執行 I/O Buffering（建議使用 $64\text{ KB} \sim 256\text{ KB}$ `BufReader`/`BufWriter`）與 Benchmark 實測驗證。

### 6.2 跨語言 FFI 邊界防禦守則
- **Panic 隔離保護**：所有暴露於 C ABI / UniFFI 的 Rust 函式，內部必須受到 `std::panic::catch_unwind` 保護。任何未預期的陣列越界或 `unwrap()` 均須轉換為 `UdcError::InternalPanic`，嚴禁讓 Rust Panic 跨越 FFI 邊界導致 Android JVM / iOS 主執行緒直接閃退（SIGABRT）。
- **防止殭屍任務（Cancellation Safety）**：當使用者在下載或轉檔途中按返回鍵離開頁面，Native 層於 `ViewModel.onCleared()` 或 `deinit` 必須立即呼叫 `cancel_token.cancel()`，Rust 迴圈會在下一個 Chunk 立即中斷並釋放檔案控制代碼，且**確保在退出前向行車記錄器補發「恢復錄影」指令**。

---

## 7. 階段性落地實施藍圖 (Phased Implementation Roadmap)

為降低跨語言與多機型開發風險，專案採三階段漸進式交付：

```
+-------------------------------------------------------------------------+
| Phase 1: Rust 核心 PoC 驗證 (Week 1 - Week 2)                           |
|  - 獨立開發 `ts-remuxer` Rust Crate (參考 TSConverter 邏輯)             |
|  - 收集真實機台 (如 Caper S5+) 錄製之 .TS 樣本進行單元測試              |
|  - 驗證 Android (cargo-ndk) 與 iOS (xcframework) ARM64 交叉編譯與 UniFFI|
|  - 於實機執行 100MB ~ 500MB 檔案轉檔 Benchmark，確立真實耗時與記憶體峰值|
+------------------------------------+------------------------------------+
                                     |
                                     v
+-------------------------------------------------------------------------+
| Phase 2: 單一機種 Android MVP 閉環 (Week 3 - Week 5)                    |
|  - 以 Kotlin + Jetpack Compose 建立 Android 端完整使用者流程：          |
|    [選品牌] -> [密碼小字提醒與系統 Wi-Fi 跳轉] -> [自動綁定網路]        |
|  - 使用 ExoPlayer 實作 Caper S5+ 單前 / 單後 / 前後同時顯示即時畫面     |
|  - 串接 Rust 下載與轉檔引擎，打通「SD卡讀取 -> 回傳 -> 匯出MP4」完整動線|
+------------------------------------+------------------------------------+
                                     |
                                     v
+-------------------------------------------------------------------------+
| Phase 3: 設定檔抽象化與 iOS 雙平台擴展 (Week 6 - Week 8)                |
|  - 將通訊協定抽離為 `device_profiles.toml`，納入 Rust `udc-core`        |
|  - 擴充支援 Mio / VIOFO / 70邁 等不同目錄與 CGI 格式之 Profile          |
|  - 以 Swift + SwiftUI + AVPlayer 建立 iOS 外殼，直接複用 100% Rust Core |
+-------------------------------------------------------------------------+
```