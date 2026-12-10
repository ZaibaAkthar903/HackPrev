
let trafficChart = null;

// ======================================
// HACKPREV DASHBOARD INITIALIZATION
// ======================================

document.addEventListener("DOMContentLoaded", function () {

    const ctx = document.getElementById("trafficChart");

    if (ctx && typeof Chart !== "undefined") {

        trafficChart = new Chart(ctx, {
            type: "bar",

            data: {
                labels: ["Accepted", "Blocked"],

                datasets: [{
                    label: "API Requests",
                    data: [0, 0],

                    backgroundColor: [
                        "#16c79a",
                        "#ff5c5c"
                    ],

                    borderRadius: 8
                }]
            },

            options: {
                responsive: true,
                maintainAspectRatio: false,

                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            precision: 0
                        }
                    }
                }
            }
        });
    }

    const runButton = document.getElementById("runTestButton");

    if (runButton) {
        runButton.addEventListener("click", runTest);
    }

    updateDashboard();
    updateEvents();

    // Refresh dashboard every 2 seconds
    setInterval(updateDashboard, 2000);

    // Refresh security events every 2 seconds
    setInterval(updateEvents, 2000);

});


// ======================================
// LIVE DASHBOARD STATISTICS
// ======================================

async function updateDashboard() {

    try {

        const response = await fetch("/api/security/stats");

        if (!response.ok) {
            throw new Error("Unable to retrieve statistics");
        }

        const stats = await response.json();

        // GENERAL STATISTICS

        setText(
            "totalRequests",
            stats.accepted_requests + stats.rejected_requests
        );

        setText("accepted", stats.accepted_requests);
        setText("rejected", stats.rejected_requests);
        setText("active", stats.active_requests);

        // PRIORITY STATISTICS

        setText("normalActive", stats.normal_active);
        setText("criticalActive", stats.critical_active);

        setText(
            "normalLimit",
            stats.normal_concurrent_limit
        );

        setText(
            "criticalLimit",
            stats.critical_concurrent_limit
        );

        setText(
            "criticalRequests",
            stats.critical_requests
        );

        setText(
            "criticalQueue",
            stats.critical_queue_size
        );

        // RESOURCE BUDGET

        setText("usedBudget", stats.used_budget);
        setText("maxBudget", stats.max_budget);

        setText(
            "normalBudgetLimit",
            stats.normal_budget_limit
        );

        setText(
            "criticalReserve",
            stats.critical_reserve
        );

        // QUEUE AND CONCURRENCY

        setText("maxConcurrent", stats.max_concurrent);
        setText("queueSize", stats.queue_size);

        // RESOURCE PROGRESS BAR

        const percentage = stats.max_budget > 0
            ? (stats.used_budget / stats.max_budget) * 100
            : 0;

        const budgetBar = document.getElementById("budgetBar");

        if (budgetBar) {

            budgetBar.style.width =
                Math.min(percentage, 100) + "%";

            if (percentage >= 80) {
                budgetBar.style.background = "#ff5c5c";
            } else {
                budgetBar.style.background = "#16c79a";
            }
        }

        // REQUEST ANALYTICS CHART

        if (trafficChart) {

            trafficChart.data.datasets[0].data = [
                stats.accepted_requests,
                stats.rejected_requests
            ];

            trafficChart.update();
        }

    } catch (error) {

        console.error(
            "Dashboard update failed:",
            error
        );
    }
}


// ======================================
// SECURITY EVENT MONITOR
// ======================================

async function updateEvents() {

    try {

        const response = await fetch("/api/security/events");

        if (!response.ok) {
            throw new Error("Unable to retrieve security events");
        }

        const data = await response.json();

        const eventLog = document.getElementById("eventLog");

        if (!eventLog) {
            return;
        }

        eventLog.innerHTML = "";

        if (!data.events || data.events.length === 0) {

            eventLog.textContent =
                "No security events recorded yet.";

            return;
        }

        data.events.forEach(function (event) {

            const item = document.createElement("div");

            item.className = "event-item";

            const title = document.createElement("strong");

            title.textContent = event.event_type;

            const message = document.createElement("p");

            message.textContent = event.message;

            const details = document.createElement("small");

            const timestamp = new Date(event.timestamp)
                .toLocaleTimeString();

            details.textContent =
                "Cost: " + event.resource_cost +
                " | Status: " + event.status +
                " | " + timestamp;

            item.appendChild(title);
            item.appendChild(message);
            item.appendChild(details);

            eventLog.appendChild(item);

        });

    } catch (error) {

        console.error(
            "Event loading failed:",
            error
        );
    }
}


// ======================================
// API REQUEST SIMULATOR
// ======================================

async function runTest() {

    const costInput =
        document.getElementById("testCost");

    const priorityInput =
        document.getElementById("testPriority");

    const result =
        document.getElementById("testResult");

    const button =
        document.getElementById("runTestButton");

    const cost = Number(costInput.value);

    const priority = priorityInput.value;

    // VALIDATE RESOURCE COST

    if (
        !Number.isInteger(cost) ||
        cost < 1 ||
        cost > 1000
    ) {

        result.textContent =
            "Enter a valid resource cost between 1 and 1000.";

        return;
    }

    result.textContent =
        "Testing " + priority.toUpperCase() + " request...";

    if (button) {
        button.disabled = true;
        button.textContent = "TESTING...";
    }

    try {

        const url =
            "/api/demo?cost=" + cost +
            "&priority=" + encodeURIComponent(priority);

        const response = await fetch(url);

        const data = await response.json();

        result.textContent =
            data.status + ": " + data.message;

        if (data.status === "SUCCESS") {

            result.style.borderLeft =
                "4px solid #16c79a";

        } else {

            result.style.borderLeft =
                "4px solid #ff5c5c";
        }

        // Refresh immediately after simulation

        await updateDashboard();

        await updateEvents();

    } catch (error) {

        result.textContent =
            "Unable to connect to HACKPREV server.";

        console.error(
            "Simulation failed:",
            error
        );

    } finally {

        if (button) {
            button.disabled = false;
            button.textContent = "RUN TEST";
        }
    }
}


// ======================================
// SAFE DASHBOARD TEXT UPDATER
// ======================================

function setText(id, value) {

    const element = document.getElementById(id);

    if (element) {

        element.textContent =
            value === undefined || value === null
                ? 0
                : value;
    }
}
