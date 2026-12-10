from pathlib import Path

path = Path("security_engine.py")
source = path.read_text(encoding="utf-8")

def replace_one(old, new, label):
    global source
    count = source.count(old)
    if count != 1:
        raise SystemExit("STOP: " + label + " matched " + str(count) + " times. File not saved.")
    source = source.replace(old, new, 1)

replace_one(
'''                self.total_rejected += 1
                self.update_reasoning(
                    "BLOCKED", "HIGH", "REJECTED",
                    "Resource budget limit exceeded.",
                    ["Insufficient available resource budget."]
                )''',
'''                self.total_rejected += 1
                self.events.append({
                    "time": datetime.now().strftime("%H:%M:%S"),
                    "type": "RESOURCE LIMIT",
                    "message": "Request blocked: resource budget exceeded."
                })
                self.update_reasoning(
                    "BLOCKED", "HIGH", "REJECTED",
                    "Resource budget limit exceeded.",
                    ["Insufficient available resource budget."]
                )''',
"resource limit"
)

old_queue = '''                    if len(self.waiting_requests) >= self.max_queue_size:
                        self.total_rejected += 1
                        return False'''

new_queue = '''                    if len(self.waiting_requests) >= self.max_queue_size:
                        self.total_rejected += 1
                        self.events.append({
                            "time": datetime.now().strftime("%H:%M:%S"),
                            "type": "QUEUE FULL",
                            "message": "Request rejected: waiting queue is full."
                        })
                        return False'''

if source.count(old_queue) != 2:
    raise SystemExit("STOP: Queue-full sections were not exactly 2. File not saved.")

source = source.replace(old_queue, new_queue)

replace_one(
'''                self.update_reasoning(
                    "QUEUED", "MEDIUM", "WAITING",
                    "Request is waiting for execution capacity.",
                    ["Concurrency limit reached."]
                )''',
'''                self.events.append({
                    "time": datetime.now().strftime("%H:%M:%S"),
                    "type": "REQUEST QUEUED",
                    "message": "Request " + request_id + " is waiting for capacity."
                })
                self.update_reasoning(
                    "QUEUED", "MEDIUM", "WAITING",
                    "Request is waiting for execution capacity.",
                    ["Concurrency limit reached."]
                )''',
"request queued"
)

replace_one(
'''                self.update_reasoning(
                    "PROTECTED", "LOW", "ACCEPTED",
                    "Request admitted for processing.",
                    ["Concurrency and resource checks passed."]
                )''',
'''                self.events.append({
                    "time": datetime.now().strftime("%H:%M:%S"),
                    "type": "REQUEST ACCEPTED",
                    "message": "Request " + request_id + " admitted for processing."
                })
                self.update_reasoning(
                    "PROTECTED", "LOW", "ACCEPTED",
                    "Request admitted for processing.",
                    ["Concurrency and resource checks passed."]
                )''',
"request accepted"
)

replace_one(
'''                                self.update_reasoning(
                                    "PROTECTED", "LOW", "ACCEPTED",
                                    "Waiting request moved to active processing.",
                                    ["Execution capacity became available."]
                                )''',
'''                                self.events.append({
                                    "time": datetime.now().strftime("%H:%M:%S"),
                                    "type": "REQUEST ACCEPTED",
                                    "message": "Queued request " + request_id + " admitted for processing."
                                })
                                self.update_reasoning(
                                    "PROTECTED", "LOW", "ACCEPTED",
                                    "Waiting request moved to active processing.",
                                    ["Execution capacity became available."]
                                )''',
"queued request accepted"
)

replace_one(
'''                    self.total_rejected += 1
                    self.update_reasoning(
                        "BLOCKED", "MEDIUM", "REJECTED",
                        "Queue waiting timeout reached.",
                        ["Request waited longer than 5 seconds."]
                    )''',
'''                    self.total_rejected += 1
                    self.events.append({
                        "time": datetime.now().strftime("%H:%M:%S"),
                        "type": "QUEUE TIMEOUT",
                        "message": "Request " + request_id + " exceeded the 5-second waiting limit."
                    })
                    self.update_reasoning(
                        "BLOCKED", "MEDIUM", "REJECTED",
                        "Queue waiting timeout reached.",
                        ["Request waited longer than 5 seconds."]
                    )''',
"queue timeout"
)

path.write_text(source, encoding="utf-8")
print("SUCCESS: Security event recording updated.")
