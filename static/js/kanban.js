const COLUMNS = ["todo", "doing", "done"];

async function loadTasks() {
  const tasks = await api("/tasks");
  for (const col of COLUMNS) {
    const ul = document.getElementById("col-" + col);
    ul.innerHTML = "";
    for (const task of tasks[col]) {
      const li = document.createElement("li");
      const title = document.createElement("span");
      title.textContent = task.title;
      li.appendChild(title);

      for (const next of COLUMNS) {
        if (next === col) continue;
        const btn = document.createElement("button");
        btn.textContent = "→ " + next;
        btn.onclick = async () => {
          await api(`/tasks/${task.id}/move`, {
            method: "POST",
            body: JSON.stringify({ to: next }),
          });
          loadTasks();
        };
        li.appendChild(btn);
      }
      ul.appendChild(li);
    }
  }
}

document.getElementById("task-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const input = document.getElementById("task-title");
  const title = input.value.trim();
  if (!title) return;
  await api("/tasks", {
    method: "POST",
    body: JSON.stringify({ title, column: "todo" }),
  });
  input.value = "";
  loadTasks();
});

loadTasks();