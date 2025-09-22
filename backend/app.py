from flask import Flask, request, jsonify
from datetime import datetime
import json, os

app = Flask(__name__)

# Load room rules from rooms.json
rooms_file = os.path.join(os.path.dirname(__file__), "rooms.json")
with open(rooms_file) as f:
    rooms_data = json.load(f)

room_rules = {room["name"]: room for room in rooms_data}

# Track last access times
last_access = {}

def parse_time(timestr):
    return datetime.strptime(timestr, "%H:%M")

@app.route("/simulate", methods=["POST"])
def simulate_access():
    employees = request.get_json(silent=True)

    if not employees:
        return jsonify({"error": "No employee data provided"}), 400
    
    results = []

    for emp in employees:
        emp_id = emp["id"]
        room = emp["room"]
        access_level = emp["access_level"]
        request_time = parse_time(emp["request_time"])

        if room not in room_rules:
            results.append({"id": emp_id, "status": "Denied", "reason": "Unknown room"})
            continue

        rules = room_rules[room]

        # Access level check
        if access_level < rules["min_level"]:
            results.append({"id": emp_id, "status": "Denied", "reason": "Below required level"})
            continue

        # Time window check
        open_time = parse_time(rules["open"])
        close_time = parse_time(rules["close"])
        if not (open_time <= request_time <= close_time):
            results.append({"id": emp_id, "status": "Denied", "reason": "Room closed"})
            continue

        # Cooldown check
        last_key = (emp_id, room)
        if last_key in last_access:
            elapsed = (request_time - last_access[last_key]).total_seconds() / 60
            if elapsed < rules["cooldown"]:
                results.append({"id": emp_id, "status": "Denied", "reason": "Cooldown not expired"})
                continue

        # Grant access
        last_access[last_key] = request_time
        results.append({"id": emp_id, "status": "Granted", "reason": f"Access granted to {room}"})

    return jsonify(results)

if __name__ == "__main__":
    app.run(debug=True)
