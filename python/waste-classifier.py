import time
from datetime import datetime
from PIL import Image
import google.generativeai as genai
from picamera2 import Picamera2
import os
import io
import base64
import cv2
import numpy as np

API_KEY = "AIzaSyBYEhFxdyTGAZHCHHmQIurDzJXnwwvuPOM"
MODEL_NAME = "gemini-2.5-flash"
CAPTURE_INTERVAL = 10# seconds

# Setup folders for saving classified images
for folder in ["dry", "wet", "metal"]:
    os.makedirs(folder, exist_ok=True)

genai.configure(api_key=API_KEY)
model = genai.GenerativeModel(MODEL_NAME)

picam2 = Picamera2()
picam2.configure(picam2.create_preview_configuration(main={"size": (640, 480)}))
picam2.start()
time.sleep(2)  # warm-up

prompt = (
    "Classify the object in the image as either dry, wet or metal"
    "Reply with ONLY one word: dry, wet, metal."
)

print("📷 Live classification started. Press 'q' to quit.")

last_classification = "Waiting for classification..."
last_capture_time = 0

try:
    while True:
        now = time.time()
        frame = picam2.capture_array()

        # Check if it's time to classify again
        if now - last_capture_time > CAPTURE_INTERVAL:
            img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))

            buffered = io.BytesIO()
            img.save(buffered, format="JPEG")
            img_str = base64.b64encode(buffered.getvalue()).decode()

            full_prompt = f"{prompt}\nImage in base64 JPEG format:\n{img_str}"

            print("\n⏳ Classifying object...")
            response = model.generate_content([full_prompt])
            classification = response.text.strip().lower()
            print(f"🗑️ Waste type detected: {classification}")

            # Validate classification output
            if classification in ["dry", "wet", "metal"]:
                last_classification = classification

                # Save image with timestamp in corresponding folder
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"{classification}/{classification}_{timestamp}.jpg"
                img.save(filename)
                print(f"💾 Saved image to {filename}")
            else:
                print("⚠️ Unexpected classification result, ignoring save.")

            last_capture_time = now

        # Overlay texts: classification and timestamp and countdown
        timestamp_text = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        countdown = int(CAPTURE_INTERVAL - (now - last_capture_time))
        countdown = max(0, countdown)

        cv2.putText(frame, f"Classification: {last_classification}", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2, cv2.LINE_AA)
        cv2.putText(frame, f"Time: {timestamp_text}", (10, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(frame, f"Next capture in: {countdown}s", (10, 90),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA)

        cv2.imshow("Live Waste Classification", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            print("👋 Exiting...")
            break

finally:
    picam2.stop()
    cv2.destroyAllWindows()

