import asyncio
import time
from datetime import datetime
from collections import deque


class SecurityEngine:

    def __init__(self):
        self.max_concurrent_requests = 10
        self.normal_concurrent_limit = 8
        self.critical_concurrent_limit = 2
        self.max_queue_size = 20

        self.max_resource_budget = 100
        self.critical_reserve = 20
        self.budget_window = 60

        self.burst_window = 5
        self.max_requests_per_window = 30

        self.identity_window_seconds = 10
        self.max_unique_emails = 5
        self.max_unique_ips = 4

        self.active_requests = {}
        self.waiting_requests = deque()
        self.recent_activity = deque(maxlen=500)
        self.recent_requests = deque()

        self.used_budget = 0
        self.budget_started = time.time()

        self.total_accepted = 0
        self.total_rejected = 0
        self.total_critical = 0

        self.events = deque(maxlen=100)
        self.latest_reasoning = {
            "status": "MONITORING",
            "risk_level": "LOW",
            "decision": "READY",
            "summary": "Security engine is monitoring requests.",
            "evidence": [],
            "timestamp": datetime.now().strftime("%H:%M:%S")
        }

        self.lock = asyncio.Lock()
        self.normal_active = 0
        self.critical_active = 0

    def update_reasoning(self, status, risk, decision, summary, evidence):
        self.latest_reasoning = {
            "status": status,
            "risk_level": risk,
            "decision": decision,
            "summary": summary,
            "evidence": evidence,
            "timestamp": datetime.now().strftime("%H:%M:%S")
        }

    def get_reasoning(self):
        return dict(self.latest_reasoning)

    def get_queue_status(self):
        now = time.time()

        active = []
        for request_id, item in list(self.active_requests.items()):
            active.append({
                "request_id": request_id,
                "priority": item["priority"],
                "status": "PROCESSING",
                "started_at": item["started_at"],
                "elapsed": round(now - item["start_time"], 2)
            })

        waiting = []
        for position, item in enumerate(list(self.waiting_requests), 1):
            waiting.append({
                "request_id": item["request_id"],
                "priority": item["priority"],
                "status": "WAITING",
                "position": position,
                "waited": round(now - item["queued_at"], 2)
            })

        return {
            "active_count": len(active),
            "waiting_count": len(waiting),
            "rejected_count": self.total_rejected,
            "active_requests": active,
            "waiting_requests": waiting,
            "max_concurrent": self.max_concurrent_requests,
            "max_queue": self.max_queue_size
        }

    def get_stats(self):
        return {
            "total_requests": self.total_accepted + self.total_rejected,
            "accepted_requests": self.total_accepted,
            "rejected_requests": self.total_rejected,
            "active_requests": len(self.active_requests),
            "queued_requests": len(self.waiting_requests),
            "used_budget": self.used_budget,
            "max_budget": self.max_resource_budget
        }

    def get_events(self):
        return list(self.events)

    def reset_stats(self):
        if self.active_requests or self.waiting_requests:
            return False

        self.total_accepted = 0
        self.total_rejected = 0
        self.total_critical = 0
        self.used_budget = 0
        self.budget_started = time.time()
        self.recent_requests.clear()
        self.recent_activity.clear()
        self.events.clear()

        self.update_reasoning(
            "MONITORING", "LOW", "READY",
            "Security engine reset successfully.", []
        )
        return True

    async def check_and_acquire(self, cost=5, priority="normal",
                                email=None, source_ip=None):

        priority = str(priority).lower()
        if priority not in ("normal", "critical"):
            priority = "normal"

        try:
            cost = int(cost)
        except (ValueError, TypeError):
            cost = 101

        async with self.lock:
            now = time.time()

            while self.recent_requests and now - self.recent_requests[0] > self.burst_window:
                self.recent_requests.popleft()

            while self.recent_activity and now - self.recent_activity[0]["time"] > self.identity_window_seconds:
                self.recent_activity.popleft()

            if cost < 1 or cost > 100:
                self.total_rejected += 1
                self.update_reasoning(
                    "BLOCKED", "HIGH", "REJECTED",
                    "Invalid resource cost.", ["Cost must be between 1 and 100."]
                )
                return False

            self.recent_activity.append({
                "time": now,
                "email": email or "",
                "ip": source_ip or ""
            })

            emails = set(x["email"] for x in self.recent_activity if x["email"])
            ips = set(x["ip"] for x in self.recent_activity if x["ip"])

            evidence = []

            if len(emails) >= self.max_unique_emails:
                evidence.append("Unique email identity threshold reached.")

            if len(ips) >= self.max_unique_ips:
                evidence.append("Unique IP address threshold reached.")

            if evidence:
                self.total_rejected += 1
                self.events.append({
                    "time": datetime.now().strftime("%H:%M:%S"),
                    "type": "IDENTITY ROTATION",
                    "message": "Suspicious identity pattern detected."
                })
                self.update_reasoning(
                    "BLOCKED", "HIGH", "REJECTED",
                    "Identity rotation rule triggered.", evidence
                )
                return False

            if len(self.recent_requests) >= self.max_requests_per_window:
                self.total_rejected += 1
                self.events.append({
                    "time": datetime.now().strftime("%H:%M:%S"),
                    "type": "BURST DETECTED",
                    "message": "Request burst threshold exceeded."
                })
                self.update_reasoning(
                    "BLOCKED", "HIGH", "REJECTED",
                    "Excessive request burst detected.",
                    ["More than 30 requests in 5 seconds."]
                )
                return False

            if now - self.budget_started >= self.budget_window:
                self.used_budget = 0
                self.budget_started = now

            budget_limit = self.max_resource_budget
            if priority == "normal":
                budget_limit -= self.critical_reserve

            if self.used_budget + cost > budget_limit:
                self.total_rejected += 1
                self.events.append({
                    "time": datetime.now().strftime("%H:%M:%S"),
                    "type": "RESOURCE LIMIT",
                    "message": "Request blocked: resource budget exceeded."
                })
                self.update_reasoning(
                    "BLOCKED", "HIGH", "REJECTED",
                    "Resource budget limit exceeded.",
                    ["Insufficient available resource budget."]
                )
                return False

            if priority == "normal":
                if self.normal_active >= self.normal_concurrent_limit:
                    if len(self.waiting_requests) >= self.max_queue_size:
                        self.total_rejected += 1
                        self.events.append({
                            "time": datetime.now().strftime("%H:%M:%S"),
                            "type": "QUEUE FULL",
                            "message": "Request rejected: waiting queue is full."
                        })
                        return False
                    request_id = "REQ-" + str(int(now * 1000000))
                    self.waiting_requests.append({
                        "request_id": request_id,
                        "priority": priority,
                        "queued_at": now
                    })
                    queued_item = self.waiting_requests[-1]
                else:
                    queued_item = None
            else:
                if self.critical_active >= self.critical_concurrent_limit:
                    if len(self.waiting_requests) >= self.max_queue_size:
                        self.total_rejected += 1
                        self.events.append({
                            "time": datetime.now().strftime("%H:%M:%S"),
                            "type": "QUEUE FULL",
                            "message": "Request rejected: waiting queue is full."
                        })
                        return False
                    request_id = "REQ-" + str(int(now * 1000000))
                    self.waiting_requests.append({
                        "request_id": request_id,
                        "priority": priority,
                        "queued_at": now
                    })
                    queued_item = self.waiting_requests[-1]
                else:
                    queued_item = None

            if queued_item is not None:
                request_id = queued_item["request_id"]
                self.recent_requests.append(now)
                self.events.append({
                    "time": datetime.now().strftime("%H:%M:%S"),
                    "type": "REQUEST QUEUED",
                    "message": "Request " + request_id + " is waiting for capacity."
                })
                self.update_reasoning(
                    "QUEUED", "MEDIUM", "WAITING",
                    "Request is waiting for execution capacity.",
                    ["Concurrency limit reached."]
                )

            else:
                request_id = "REQ-" + str(int(now * 1000000))
                self.active_requests[request_id] = {
                    "priority": priority,
                    "started_at": datetime.now().strftime("%H:%M:%S"),
                    "start_time": now,
                    "cost": cost
                }
                if priority == "normal":
                    self.normal_active += 1
                else:
                    self.critical_active += 1

                self.used_budget += cost
                self.total_accepted += 1
                self.recent_requests.append(now)
                self.events.append({
                    "time": datetime.now().strftime("%H:%M:%S"),
                    "type": "REQUEST ACCEPTED",
                    "message": "Request " + request_id + " admitted for processing."
                })
                self.update_reasoning(
                    "PROTECTED", "LOW", "ACCEPTED",
                    "Request admitted for processing.",
                    ["Concurrency and resource checks passed."]
                )

        if queued_item is not None:
            try:
                # Wait for an available slot, with a maximum wait of 5 seconds.
                deadline = time.time() + 5
                while time.time() < deadline:
                    async with self.lock:
                        if queued_item in self.waiting_requests:
                            available = (
                                self.normal_active < self.normal_concurrent_limit
                                if priority == "normal"
                                else self.critical_active < self.critical_concurrent_limit
                            )
                            if available and self.waiting_requests[0] == queued_item:
                                self.waiting_requests.remove(queued_item)
                                self.active_requests[request_id] = {
                                    "priority": priority,
                                    "started_at": datetime.now().strftime("%H:%M:%S"),
                                    "start_time": time.time(),
                                    "cost": cost
                                }
                                if priority == "normal":
                                    self.normal_active += 1
                                else:
                                    self.critical_active += 1
                                self.used_budget += cost
                                self.total_accepted += 1
                                self.events.append({
                                    "time": datetime.now().strftime("%H:%M:%S"),
                                    "type": "REQUEST ACCEPTED",
                                    "message": "Queued request " + request_id + " admitted for processing."
                                })
                                self.update_reasoning(
                                    "PROTECTED", "LOW", "ACCEPTED",
                                    "Waiting request moved to active processing.",
                                    ["Execution capacity became available."]
                                )
                                return True
                    await asyncio.sleep(0.05)

                async with self.lock:
                    if queued_item in self.waiting_requests:
                        self.waiting_requests.remove(queued_item)
                    self.total_rejected += 1
                    self.events.append({
                        "time": datetime.now().strftime("%H:%M:%S"),
                        "type": "QUEUE TIMEOUT",
                        "message": "Request " + request_id + " exceeded the 5-second waiting limit."
                    })
                    self.update_reasoning(
                        "BLOCKED", "MEDIUM", "REJECTED",
                        "Queue waiting timeout reached.",
                        ["Request waited longer than 5 seconds."]
                    )
                return False
            except BaseException:
                async with self.lock:
                    if queued_item in self.waiting_requests:
                        self.waiting_requests.remove(queued_item)
                raise

        return True

    async def release(self, request_id=None):
        async with self.lock:
            if request_id and request_id in self.active_requests:
                item = self.active_requests.pop(request_id)
                if item["priority"] == "normal":
                    self.normal_active = max(0, self.normal_active - 1)
                else:
                    self.critical_active = max(0, self.critical_active - 1)
                self.used_budget = max(0, self.used_budget - item["cost"])
            elif not request_id and self.active_requests:
                key = next(iter(self.active_requests))
                item = self.active_requests.pop(key)
                if item["priority"] == "normal":
                    self.normal_active = max(0, self.normal_active - 1)
                else:
                    self.critical_active = max(0, self.critical_active - 1)
                self.used_budget = max(0, self.used_budget - item["cost"])

    async def process_request(self, cost=5, priority="normal",
                              email=None, source_ip=None):
        acquired = await self.check_and_acquire(cost, priority, email, source_ip)
        if not acquired:
            return False
        await asyncio.sleep(3)
        await self.release()
        return True


security_engine = SecurityEngine()
