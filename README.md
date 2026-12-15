# Q寶 — UNO Q 桌面虛擬寵物

一隻住在 Arduino UNO Q 上的桌面虛擬寵物，零外接材料：輸入使用電腦的鏡頭與麥克風，輸出使用板載 8×13 LED 點陣與 RGB LED。

回到座位它會醒來顯示愛心，拍手它會興奮，按餵食它會開心，離開座位一段時間它會睡著。飽足、精力與親密度會存檔，重啟後延續。

## 架構

| 層 | 位置 | 職責 |
|---|---|---|
| 前端 | 電腦瀏覽器 `assets/index.html` | 鏡頭動態偵測（畫面差異，非人臉辨識）、麥克風音量拍手偵測、按鈕備援 |
| 邏輯 | UNO Q Linux 端 `python/main.py` | 狀態機（sleep / idle / happy / hungry / excited / lonely）、數值與 JSON 存檔 |
| 硬體 | STM32 端 `sketch/sketch.ino` | LED 點陣表情、RGB 狀態燈，透過 Bridge 接收指令 |

## 執行方式

1. 在 Arduino App Lab 建立 App，加入 WebUI Brick（`arduino:web_ui`）。
2. 將 `python/main.py`、`assets/index.html`、`sketch/sketch.ino` 分別貼入 App 對應檔案（保留 scaffold 的 `assets/libs/socket.io.min.js`）。
3. 按 Run，用瀏覽器開 `http://localhost:7000`（鏡頭/麥克風需要 secure context，區網 IP 的 HTTP 會被擋）。
4. 按「啟動鏡頭與麥克風」並允許授權。

## 已實測（Arduino App Lab 0.12.0）

- 網頁按鈕控制 LED 點陣表情與 RGB 燈，數值同步更新
- 電腦鏡頭與麥克風授權開啟，拍手觸發興奮狀態
- 離開 / 回到座位的動態偵測判斷正常
- 重啟後親密度保留（100，未存檔預設 10），JSON 存檔讀回正常

## 注意事項

- Bridge 傳點陣圖案時 Python 必須傳 `bytes(frame)` 對應 sketch 的 `std::vector<uint8_t>`，傳 list 會出現 Wrong type parameter 錯誤。
- 人在判斷是畫面動態偵測，不是人臉辨識；坐著完全不動太久可能被判離開。
