import cv2
import pyautogui
import mediapipe as mp
import math
import time
import threading

# ================= GLOBAL FLAGS =================
keyboard_running = False
keyboard_thread = None
caps = False

# ================= MEDIAPIPE =================
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(max_num_hands=1)

# ================= KEYBOARD LAYOUT =================
KEYS = [
    ["1","2","3","4","5","6","7","8","9","0"],
    ["Q","W","E","R","T","Y","U","I","O","P"],
    ["A","S","D","F","G","H","J","K","L"],
    ["CAPS","Z","X","C","V","B","N","M","BACK"],
    ["SPACE","ENTER"]
]

# ================= UTILS =================
def distance(p1, p2):
    return math.hypot(p1[0]-p2[0], p1[1]-p2[1])

def draw_keyboard(img, width):
    key_h = 70
    gap = 10
    y = 80
    positions = []

    for row in KEYS:
        key_w = (width - (len(row)+1)*gap) // len(row)
        x = gap
        row_pos = []

        for key in row:
            color = (0,255,0) if key == "CAPS" and caps else (255,0,0)
            cv2.rectangle(img, (x,y), (x+key_w,y+key_h), color, 2)

            font = 0.6 if len(key)<=2 else 0.5
            cv2.putText(img, key, (x+10,y+45),
                        cv2.FONT_HERSHEY_SIMPLEX, font, (255,255,255), 2)

            row_pos.append((key,x,y,key_w,key_h))
            x += key_w + gap

        positions.append(row_pos)
        y += key_h + gap

    return positions

def get_key(pos, x, y):
    for row in pos:
        for key,kx,ky,kw,kh in row:
            if kx < x < kx+kw and ky < y < ky+kh:
                return key
    return None

# ================= KEYBOARD LOOP =================
def _keyboard_loop():
    global keyboard_running, caps
    cap = cv2.VideoCapture(0)
    last_press = 0
    keyboard_running = True

    while keyboard_running:
        ret, frame = cap.read()
        if not ret:
            break

        frame = cv2.flip(frame,1)
        h, w, _ = frame.shape

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        res = hands.process(rgb)

        key_positions = draw_keyboard(frame, w)

        if res.multi_hand_landmarks:
            lm = res.multi_hand_landmarks[0].landmark
            ix, iy = int(lm[8].x*w), int(lm[8].y*h)
            tx, ty = int(lm[4].x*w), int(lm[4].y*h)

            cv2.circle(frame, (ix,iy), 8, (0,255,0), -1)
            key = get_key(key_positions, ix, iy)

            if key and distance((ix,iy),(tx,ty)) < 40:
                if time.time() - last_press > 0.7:
                    if key == "SPACE":
                        pyautogui.press("space")
                    elif key == "ENTER":
                        pyautogui.press("enter")
                    elif key == "BACK":
                        pyautogui.press("backspace")
                    elif key == "CAPS":
                        caps = not caps
                    else:
                        pyautogui.press(key if caps else key.lower())

                    last_press = time.time()

        cv2.putText(frame,
            "Pinch=Type | Say 'Proton close keyboard'",
            (20,40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,255), 2)

        cv2.imshow("Virtual Keyboard", frame)

        if cv2.waitKey(1) & 0xFF == 27:
            break

    cap.release()
    cv2.destroyWindow("Virtual Keyboard")

# ================= PUBLIC FUNCTIONS =================
def open_keyboard():
    global keyboard_thread
    if keyboard_thread is None or not keyboard_thread.is_alive():
        keyboard_thread = threading.Thread(
            target=_keyboard_loop,
            daemon=True
        )
        keyboard_thread.start()

def close_keyboard():
    global keyboard_running
    keyboard_running = False
