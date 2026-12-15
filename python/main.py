"""
Q寶 — UNO Q 桌面虛擬寵物（Linux 端 Python）

已對照的 App Lab 寫法（2026-12-13 查證，仍以你手邊 App Lab 內建
WebUI Brick 文件與範例為準，Brick API 還在演進）：
- from arduino.app_utils import App, Bridge
- from arduino.app_bricks.web_ui import WebUI
- ui.on_message("pet_event", handler)   # handler(client, data)
- ui.send_message("pet_state", snapshot)
- Bridge.call("draw", frame) / Bridge.call("set_status", r, g, b)
- App.run(user_loop=loop) 必須在檔案最底部

前置：在 App Lab 建立 App 後，用 Add Brick 加入 WebUI（arduino:web_ui），
讓 App Lab 自己寫 app.yaml，不要手改 bricks 欄位。
"""

import json
import os
import time

try:
    from arduino.app_utils import App, Bridge
    from arduino.app_bricks.web_ui import WebUI
except ImportError as exc:  # 在一般電腦上做邏輯測試時走這條
    App = Bridge = WebUI = None
    print(f"[pet] App Lab 模組不可用，進入本機測試模式：{exc}")

SAVE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pet_state.json")
DEMO_MODE = True
# Demo：每秒 tick 一次、飢餓 -1，約 50 秒從 80 掉到 hungry 門檻，方便 90 秒 Demo。
# 一般模式：每 60 秒才 -1。舊骨架 DEMO 每秒 -20，3 秒就餓了，已修正。
TICK_SECONDS = 1 if DEMO_MODE else 60
TRANSIENT_SECONDS = 4  # happy / excited / lonely 顯示幾秒後回到 idle 或 sleep

PATTERNS = {
    "sleep": [
        ".............",
        "..##....###..",
        ".#..#......#.",
        ".#..#.....#..",
        "..##.....#...",
        "........###..",
        ".............",
        ".............",
    ],
    "idle": [
        ".............",
        ".##.......##.",
        ".##.......##.",
        ".............",
        "....#####....",
        ".....###.....",
        ".............",
        ".............",
    ],
    "happy": [
        ".............",
        ".##.......##.",
        ".##.......##.",
        ".............",
        "..#.......#..",
        "...#######...",
        "....#####....",
        ".............",
    ],
    "hungry": [
        ".............",
        ".##.......##.",
        ".##.......##.",
        ".............",
        "....#####....",
        "...#.....#...",
        "..#.......#..",
        ".............",
    ],
    "heart": [
        ".##.......##.",
        "####.....####",
        "#############",
        "#############",
        ".###########.",
        "..#########..",
        "...#######...",
        ".....###.....",
    ],
}

RGB = {
    "sleep": (False, False, True),
    "idle": (False, True, False),
    "happy": (True, True, False),
    "hungry": (True, False, False),
    "excited": (True, False, True),
    "lonely": (True, False, True),
}

MESSAGES = {
    "sleep": "Q寶睡著了",
    "idle": "Q寶在看著你",
    "happy": "Q寶很開心",
    "hungry": "Q寶肚子餓了",
    "excited": "Q寶超興奮",
    "lonely": "你回來了，Q寶好想你",
}


def pattern_to_frame(rows):
    frame = []
    for row in rows:
        assert len(row) == 13, row
        frame.extend(7 if ch == "#" else 0 for ch in row)
    assert len(frame) == 104
    return frame


class Pet:
    def __init__(self):
        self.state = "sleep"
        self.hunger = 80  # 越高越飽
        self.energy = 80
        self.affection = 10
        self.present = False
        self.state_until = 0.0
        self.load()

    def load(self):
        try:
            with open(SAVE_PATH, encoding="utf-8") as fh:
                data = json.load(fh)
            self.hunger = int(data.get("hunger", self.hunger))
            self.energy = int(data.get("energy", self.energy))
            self.affection = int(data.get("affection", self.affection))
        except Exception:
            pass  # 第一次執行沒有存檔是正常的

    def save(self):
        try:
            with open(SAVE_PATH, "w", encoding="utf-8") as fh:
                json.dump(
                    {
                        "hunger": self.hunger,
                        "energy": self.energy,
                        "affection": self.affection,
                    },
                    fh,
                )
        except Exception as exc:
            print(f"[pet] 存檔失敗（不影響 Demo）：{exc}")

    def snapshot(self):
        return {
            "state": self.state,
            "message": MESSAGES.get(self.state, ""),
            "hunger": self.hunger,
            "energy": self.energy,
            "affection": self.affection,
            "present": self.present,
            "demo_mode": DEMO_MODE,
        }

    def set_state(self, state):
        self.state = state
        if state in ("happy", "excited", "lonely"):
            self.state_until = time.time() + TRANSIENT_SECONDS
        pattern = PATTERNS["heart"] if state in ("excited", "lonely") else PATTERNS.get(state, PATTERNS["idle"])
        frame = pattern_to_frame(pattern)
        r, g, b = RGB.get(state, RGB["idle"])
        if Bridge is not None:
            try:
                Bridge.call("draw", bytes(frame))  # bytes 才對應 sketch 的 vector<uint8_t>，list 會報 Wrong type
                Bridge.call("set_status", r, g, b)
            except Exception as exc:
                # sketch 還沒起來時先不要讓整個 App 掛掉，看 Console 訊息排查
                print(f"[pet] Bridge 呼叫失敗：{exc}")
        print(f"[pet] {self.snapshot()}")
        broadcast()

    def handle_event(self, event):
        if event == "present":
            was_absent = not self.present
            self.present = True
            self.set_state("lonely" if was_absent else "idle")
        elif event == "absent":
            self.present = False
            self.set_state("sleep")
        elif event == "feed":
            self.hunger = min(100, self.hunger + 30)
            self.affection = min(100, self.affection + 3)
            self.set_state("happy")
        elif event == "play":
            self.energy = max(0, self.energy - 10)
            self.affection = min(100, self.affection + 5)
            self.set_state("excited")
        elif event == "clap":
            self.affection = min(100, self.affection + 2)
            self.set_state("excited")
        elif event == "sleep":
            self.set_state("sleep")
        else:
            print(f"[pet] 未知事件：{event!r}")
            return
        self.save()

    def tick(self):
        # 短暫狀態到期後回到常態
        if self.state in ("happy", "excited", "lonely") and time.time() >= self.state_until:
            self.set_state("idle" if self.present else "sleep")
        if self.state == "sleep":
            self.energy = min(100, self.energy + 1)
        elif self.state not in ("happy", "excited", "lonely"):
            self.hunger = max(0, self.hunger - 1)
            if self.hunger < 30 and self.state != "hungry":
                self.set_state("hungry")
                return
        self.save()
        broadcast()


pet = Pet()
ui = WebUI() if WebUI is not None else None


def broadcast():
    if ui is not None:
        try:
            ui.send_message("pet_state", pet.snapshot())
        except Exception as exc:
            print(f"[pet] send_message 失敗：{exc}")


def on_pet_event(client, data):
    # 前端送 {"event": "feed"}；也容忍直接送字串，方便除錯
    event = data.get("event") if isinstance(data, dict) else data
    pet.handle_event(event)


def loop():
    pet.tick()
    time.sleep(TICK_SECONDS)


if ui is not None:
    ui.on_message("pet_event", on_pet_event)

if __name__ == "__main__":
    pet.set_state("sleep")
    if App is not None:
        App.run(user_loop=loop)
    else:
        for ev in ["present", "clap", "feed", "play", "absent"]:
            pet.handle_event(ev)
            time.sleep(0.2)
        print("[pet] 本機測試完成", pet.snapshot())
