// UNO Q 虛擬寵物 — STM32 端骨架
// 任務：接收 Python 傳來的 8x13 圖案，顯示在 LED 點陣；接收 RGB 指令，控制板載 LED4。
// 參考寫法：Arduino_RouterBridge + Arduino_LED_Matrix，Bridge.provide / provide_safe。

#include <Arduino_RouterBridge.h>
#include <Arduino_LED_Matrix.h>
#include <vector>

Arduino_LED_Matrix matrix;
uint8_t frame[104] = {0};  // 8 rows x 13 cols，亮度 0-7

// Python 呼叫 draw 時只複製記憶體，不直接碰硬體
void draw(std::vector<uint8_t> newFrame) {
  size_t len = min(newFrame.size(), (size_t)104);
  memcpy(frame, newFrame.data(), len);
}

// 碰腳位的函式用 provide_safe，讓它在 loop 脈絡執行
// 注意：LED4 是 active low，LOW 才是亮
void set_status(bool red, bool green, bool blue) {
  digitalWrite(LED4_R, red ? LOW : HIGH);
  digitalWrite(LED4_G, green ? LOW : HIGH);
  digitalWrite(LED4_B, blue ? LOW : HIGH);
}

void setup() {
  pinMode(LED4_R, OUTPUT);
  pinMode(LED4_G, OUTPUT);
  pinMode(LED4_B, OUTPUT);
  set_status(false, false, false);

  matrix.begin();
  matrix.setGrayscaleBits(3);
  matrix.clear();

  Bridge.begin();
  Bridge.provide("draw", draw);
  Bridge.provide_safe("set_status", set_status);
}

void loop() {
  matrix.draw(frame);
  delay(10);
}
