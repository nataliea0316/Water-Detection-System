from flask import Flask, jsonify, render_template_string
import serial
import threading
import time
import requests
import csv
from datetime import datetime
from flask import send_file

app = Flask(__name__)


moisture_value = 0
IFTTT_KEY = "OBb66tA0Li3-cplToraiK"
IFTTT_EVENT = "plant_dry"
IFTTT_URL = f"https://maker.ifttt.com/trigger/plant_dry/with/key/OBb66tA0Li3-cplToraiK"
notified = False

while True:
	try:
		ser = serial.Serial("/dev/serial/by-id/usb-Arduino__www.arduino.cc__0042_14231313235351C03212-if00", 9600)
		print("Connected to Arduino!")
		break

	except serial.SerialException:
		print("Arduino isn't ready. Retrying in 3 seconds...")
		time.sleep(3)

# Read from Arduino in the background
def read_sensor():
	global moisture_value
	global notified
	time.sleep(2)
	while True:
		try:
			line = ser.readline().decode('utf-8').strip()
			if line.isdigit():
				moisture_value = int(line)

				if moisture_value < 70 and not notified:
					response = requests.post(IFTTT_URL, json={"value1": moisture_value})
					print("Dry! Notification sent.")
					print("IFTTT response status:", response.status_code)
					notified = True

				elif moisture_value >= 70:
					notified = False


		except Exception as e:
			print("Sensor read error:", e)
			moisture_value = -1
		time.sleep(2)

def log_moisture():
	while True:
		try:
			with open("/home/natxxiii/moisture_log.csv", "a", newline="") as csvfile:
				writer = csv.writer(csvfile)
				now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
				writer.writerow([now, moisture_value])
				print(f"Logged at {now}: {moisture_value}")
		except Exception as e:
			print("Logging error:", e)

		time.sleep(1800)


threading.Thread(target=read_sensor, daemon=True).start()
threading.Thread(target=log_moisture, daemon=True).start()


HTML = """
<!DOCTYPE html>
<html>
<head>
	<title>🌿 Plant Moisture Status</title>
	<meta http-equiv="refresh" content="5">
	<style>
		body { font-family: Arial; text-align: center; padding-top: 50px; }
		.reading { font-size: 3em; color: {{ color }}; }
	</style>
</head>
<body>
	<h1>🌱 Live Plant Moisture Monitor</h1>
	<p class="reading">{{ moisture }} / 1023</p>
	<p>Status: <strong>{{ status }}</strong></p>
	<br>
	<a href="/download" download>
		<button>Download Log CSV</button>
	</a>
</body>
</html>
"""

@app.route("/")
def home():
	global moisture_value
	status = "Good 😊"
	color = "green"
	if moisture_value < 70:
		status = "Too Dry! 💧"
		color = "red"
	elif moisture_value > 300:
		status = "Too Wet! 🫗"
		color = "blue"
	return render_template_string(HTML, moisture=moisture_value, status=status, color=color)

@app.route("/download")
def download_log():
        return send_file(
                "/home/natxxiii/moisture_log.csv",
                as_attachment=True,
                download_name="moisture_log.csv"
        )



if __name__ == "__main__":
	app.run(host="0.0.0.0", port=5000)
