import cv2
import mediapipe as mp
import numpy as np
import time
import math

# Initialize MediaPipe
mp_pose = mp.solutions.pose
pose = mp_pose.Pose(
    static_image_mode=False,
    model_complexity=0,
    smooth_landmarks=True,
    min_detection_confidence=0.5,
    min_tracking_confidence=0.5
)

# Camera
cap = cv2.VideoCapture(0)
cap.set(3, 640)
cap.set(4, 480)

# Pose connections
POSE_CONNECTIONS = [
    (11, 12), (11, 13), (13, 15), (12, 14), (14, 16),
    (11, 23), (12, 24), (23, 24), (23, 25), (24, 26),
    (25, 27), (26, 28), (27, 31), (28, 32)
]

start_time = time.time()
frame_count = 0
trail_points = []
max_trail_length = 10


#  Neon color animation
def get_gradient_color(t):
    hue = (t * 120) % 360
    c = 1
    x = c * (1 - abs((hue / 60) % 2 - 1))

    if 0 <= hue < 60:
        r, g, b = c, x, 0
    elif 60 <= hue < 120:
        r, g, b = x, c, 0
    elif 120 <= hue < 180:
        r, g, b = 0, c, x
    elif 180 <= hue < 240:
        r, g, b = 0, x, c
    elif 240 <= hue < 300:
        r, g, b = x, 0, c
    else:
        r, g, b = c, 0, x

    return (int(r * 255), int(g * 255), int(b * 255))


def draw_smooth_line(img, pt1, pt2, color, thickness):
    cv2.line(img, pt1, pt2, color, thickness)
    cv2.line(img, pt1, pt2, tuple(c // 2 for c in color), thickness + 2)


def draw_smooth_circle(img, center, radius, color):
    cv2.circle(img, center, radius, color, -1)
    cv2.circle(img, center, radius // 2, (255, 255, 255), -1)


while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break

    frame = cv2.flip(frame, 1)
    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = pose.process(frame_rgb)

    current_time = time.time()
    wave_time = current_time - start_time

    gradient_color = get_gradient_color(wave_time)
    pulse = 0.8 + 0.2 * math.sin(wave_time * 6)
    neon_color = tuple(int(c * pulse) for c in gradient_color)

    if results.pose_landmarks:
        h, w, _ = frame.shape

        # Mirror clone
        clone_landmarks = [
            (int((1 - lm.x) * w), int(lm.y * h))
            for lm in results.pose_landmarks.landmark
        ]

        glow = np.zeros_like(frame)

        # Draw skeleton
        for i, j in POSE_CONNECTIONS:
            x1, y1 = clone_landmarks[i]
            x2, y2 = clone_landmarks[j]
            draw_smooth_line(glow, (x1, y1), (x2, y2), neon_color, 6)

        joints = []

        # Draw joints
        for (x, y) in clone_landmarks:
            if 0 <= x < w and 0 <= y < h:
                joints.append((x, y))
                draw_smooth_circle(glow, (x, y), 8, neon_color)

        # Trail effect 
        trail_points.append(joints.copy())
        if len(trail_points) > max_trail_length:
            trail_points.pop(0)

        for i, trail in enumerate(trail_points[:-1]):
            alpha = (i / len(trail_points)) * 0.5
            color = tuple(int(c * alpha) for c in neon_color)

            for (x, y) in trail:
                cv2.circle(glow, (x, y), 3, color, -1)

        # Blend
        frame = cv2.addWeighted(frame, 0.7, glow, 0.7, 0)

    else:
        cv2.putText(frame, "SCANNING...", (200, 240),
                    cv2.FONT_HERSHEY_SIMPLEX, 1,
                    (0, 255, 255), 2)

    # FPS
    if frame_count % 20 == 0:
        fps = int(1 / (time.time() - current_time + 0.001))
        cv2.putText(frame, f"FPS: {fps}", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6,
                    (0, 255, 0), 2)

    cv2.imshow("ACTING CLONE", frame)
    frame_count += 1

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()