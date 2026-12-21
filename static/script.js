const taskForm = document.getElementById("taskForm");
const taskList = document.getElementById("taskList");
const upcomingTaskList = document.getElementById("upcomingTaskList");
const completedTaskList = document.getElementById("completedTaskList");

// Audio setup
let audioContext = null;

// Play Reminder Sound
function playReminderSound() {
    if (!audioContext) {
        return;
    }

    const oscillator = audioContext.createOscillator();
    const gainNode = audioContext.createGain();

    oscillator.connect(gainNode);
    gainNode.connect(audioContext.destination);

    oscillator.frequency.value = 800;
    gainNode.gain.value = 0.3;

    oscillator.start();

    setTimeout(function() {
        oscillator.stop();
    }, 1000);
}

// Enable Browser Notifications
const notificationButton = document.getElementById("enableNotifications");

if (notificationButton) {
    notificationButton.addEventListener("click", async function() {
        try {
            // Start Audio
            audioContext = new (window.AudioContext || window.webkitAudioContext)();
            await audioContext.resume();
            playReminderSound();

            // Enable Notifications
            const permission = await Notification.requestPermission();

            if (permission === "granted") {
                alert("Notifications and Sound enabled successfully!");

                new Notification("TaskFlow", {
                    body: "Your reminders are enabled!"
                });
            } else {
                alert("Please allow notifications.");
            }
        } catch (error) {
            console.error(error);
            alert("Unable to enable sound or notifications.");
        }
    });
}

// Load tasks
async function loadTasks() {
    try {
        const response = await fetch("/tasks");

        if (!response.ok) {
            throw new Error("Unable to load tasks");
        }

        const tasks = await response.json();
        displayTasks(tasks);
        await loadUpcomingTasks();
    } catch (error) {
        console.error(error);
        taskList.innerHTML =
            '<p class="empty">Unable to load tasks.</p>';
    }
}

// Load Upcoming Tasks
async function loadUpcomingTasks() {
    try {
        const response = await fetch("/upcoming_tasks");

        if (!response.ok) {
            throw new Error("Unable to load upcoming tasks");
        }

        const tasks = await response.json();
        displayUpcomingTasks(tasks);
    } catch (error) {
        console.error(error);
        upcomingTaskList.innerHTML =
            '<p class="empty">Unable to load upcoming tasks.</p>';
    }
}

// Display Upcoming Tasks
function displayUpcomingTasks(tasks) {
    upcomingTaskList.innerHTML = "";

    if (tasks.length === 0) {
        upcomingTaskList.innerHTML =
            '<p class="empty">No upcoming tasks.</p>';
        return;
    }

    tasks.forEach(function(task) {
        const item = document.createElement("div");
        item.className = "task-item";

        const title = document.createElement("h3");
        title.textContent = task.name;

        const dateTime = document.createElement("p");
        dateTime.textContent = "Due: " + task.date + " | " + task.time;

        const status = document.createElement("p");
        status.textContent = "Upcoming";

        item.append(title, dateTime, status);
        upcomingTaskList.appendChild(item);
    });
}

// Add task
taskForm.addEventListener("submit", async function(event) {
    event.preventDefault();

    const name = document.getElementById("task").value.trim();
    const date = document.getElementById("date").value;
    let time = document.getElementById("time").value.trim().toUpperCase();
    const timeMatch = time.match(/^(\d{1,2}):(\d{2})\s*(AM|PM)$/);

    if (!timeMatch) {
        alert("Enter time like 09:30 AM or 02:30 PM");
        return;
    }

    let taskHours = parseInt(timeMatch[1]);
    const taskMinutes = timeMatch[2];
    const taskPeriod = timeMatch[3];

    if (taskHours < 1 || taskHours > 12) {
        alert("Enter valid hour");
        return;
    }

    if (taskPeriod === "PM" && taskHours !== 12) taskHours += 12;
    if (taskPeriod === "AM" && taskHours === 12) taskHours = 0;

    time = String(taskHours).padStart(2, "0") + ":" + taskMinutes;

    const reminder_date = document.getElementById("reminderDate").value;
    let reminder_time = document.getElementById("reminderTime").value.trim().toUpperCase();

    if (reminder_time) {
        const match = reminder_time.match(/^(\d{1,2}):(\d{2})\s*(AM|PM)$/);

        if (!match) {
            alert("Enter reminder time like 09:30 AM or 02:30 PM");
            return;
        }

        let hours = parseInt(match[1]);
        const minutes = match[2];
        const period = match[3];

        if (hours < 1 || hours > 12) {
            alert("Enter a valid hour");
            return;
        }

        if (period === "PM" && hours !== 12) {
            hours += 12;
        }

        if (period === "AM" && hours === 12) {
            hours = 0;
        }

        reminder_time =
            String(hours).padStart(2, "0") + ":" + minutes;
    }

    if (!name || !date || !time) {
        alert("Please fill all fields!");
        return;
    }

    try {
        const response = await fetch("/add_task", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                name,
                date,
                time,
                reminder_date,
                reminder_time
            })
        });

        if (!response.ok) {
            throw new Error("Unable to add task");
        }

        taskForm.reset();
        await loadTasks();

        alert("Task added successfully!");
    } catch (error) {
        alert("Something went wrong!");
        console.error(error);
    }
});

// Display Pending and Completed Tasks
function displayTasks(tasks) {
    taskList.innerHTML = "";
    completedTaskList.innerHTML = "";

    const pendingTasks = tasks.filter(task => !task.completed);
    const completedTasks = tasks.filter(task => task.completed);

    // Display Pending Tasks
    if (pendingTasks.length === 0) {
        taskList.innerHTML =
            '<p class="empty">No pending tasks.</p>';
    }

    pendingTasks.forEach(function(task) {
        const item = document.createElement("div");
        item.className = "task-item";

        const details = document.createElement("div");

        const title = document.createElement("h3");
        title.textContent = task.name;

        const dateTime = document.createElement("p");
        dateTime.textContent = task.date + " | " + task.time;

        const status = document.createElement("p");
        status.textContent = "Pending";

        details.append(title, dateTime, status);

        const actions = document.createElement("div");
        actions.className = "task-actions";

        // Complete Button
        const completeButton = document.createElement("button");
        completeButton.textContent = "Complete";
        completeButton.onclick = () => completeTask(task.id);

        // Edit Button
        const editButton = document.createElement("button");
        editButton.textContent = "Edit";
        editButton.onclick = () => {
            window.location.href = "/edit_task/" + task.id;
        };

        // Delete Button
        const deleteButton = document.createElement("button");
        deleteButton.textContent = "Delete";
        deleteButton.onclick = () => deleteTask(task.id);

        actions.append(completeButton, editButton, deleteButton);

        item.append(details, actions);
        taskList.appendChild(item);
    });

    // Display Completed Tasks
    if (completedTasks.length === 0) {
        completedTaskList.innerHTML =
            '<p class="empty">No completed tasks yet.</p>';
    }

    completedTasks.forEach(function(task) {
        const item = document.createElement("div");
        item.className = "task-item";

        const title = document.createElement("h3");
        title.textContent = task.name;
        title.classList.add("completed");

        const dateTime = document.createElement("p");
        dateTime.textContent = task.date + " | " + task.time;

        const status = document.createElement("p");
        status.textContent = "Completed";

        const actions = document.createElement("div");
        actions.className = "task-actions";

        // Undo Button
        const undoButton = document.createElement("button");
        undoButton.textContent = "Undo";
        undoButton.onclick = () => completeTask(task.id);

        // Delete Button
        const deleteButton = document.createElement("button");
        deleteButton.textContent = "Delete";
        deleteButton.onclick = () => deleteTask(task.id);

        actions.append(undoButton, deleteButton);

        item.append(title, dateTime, status, actions);
        completedTaskList.appendChild(item);
    });

    updateStatistics(tasks);
}

// Complete task
async function completeTask(id) {
    try {
        const response = await fetch("/complete_task/" + id, {
            method: "PUT"
        });
        const result = await response.json();
        console.log("Completed status:", result.completed);
        if (!response.ok) {
            throw new Error("Update failed");
        }

        await loadTasks();
    } catch (error) {
        alert("Unable to update task");
    }
}

// Delete task
async function deleteTask(id) {
    if (!confirm("Are you sure you want to delete this task?")) {
        return;
    }

    try {
        const response = await fetch("/delete_task/" + id, {
            method: "DELETE"
        });

        if (!response.ok) {
            throw new Error("Delete failed");
        }

        await loadTasks();
    } catch (error) {
alert("Unable to delete task");
}
}
// Update statistics
function updateStatistics(tasks) {
document.getElementById("total").textContent = tasks.length;
document.getElementById("pending").textContent =
tasks.filter(task => !task.completed).length;
document.getElementById("completed-count").textContent =
tasks.filter(task => task.completed).length;
}
/// Automatic Reminder Checking
const notifiedReminders = new Set();
async function checkReminders() {
try {
const response = await fetch("/tasks");
if (!response.ok) {
return;
}
const tasks = await response.json();
const now = new Date();
for (const task of tasks) {
if (
!task.reminder_date ||
!task.reminder_time ||
task.completed
) {
continue;
}
const reminderDateTime = new Date(
task.reminder_date + "T" +
task.reminder_time + ":00"
);
const reminderKey =
task.id + task.reminder_date + task.reminder_time;
if (
reminderDateTime <= now &&
!notifiedReminders.has(reminderKey)
) {
notifiedReminders.add(reminderKey);
// Send Email Reminder
try {
const emailResponse = await fetch(
"/send_reminder_email/" + task.id
);
const emailResult = await emailResponse.json();
if (!emailResponse.ok) {
console.error("Email failed:", emailResult);
} else {
console.log("Email sent successfully!");
}
} catch (error) {
console.error("Email sending error:", error);
}
// Browser Notification
if (
"Notification" in window &&
Notification.permission === "granted"
) {
new Notification("TaskFlow Reminder", {
body: "Reminder: " + task.name
});
playReminderSound();
}
}
}
} catch (error) {
console.error("Reminder checking error:", error);
}
}
// Check every 5 second
setInterval(checkReminders, 5000);
// Start
loadTasks();