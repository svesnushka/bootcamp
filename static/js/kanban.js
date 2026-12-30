// static/js/kanban.js

const board = document.getElementById("kanbanBoard");
const toast = document.getElementById("toast");
const form  = document.getElementById("task-form");
const input = document.getElementById("task-title");

let draggedEl = null;

function showToast(msg, type = "") {
  if (!toast) return;
  toast.textContent = msg;
  toast.className = `toast show ${type}`.trim();
  setTimeout(() => { toast.className = "toast"; }, 2500);
}

function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  }[c]));
}

function createTaskEl(task) {
  const li = document.createElement("li");
  li.className = "kanban-card";
  li.dataset.id = task.id;
  li.draggable = true;
  li.innerHTML = `
    <strong>${escapeHtml(task.title)}</strong>
    <div class="task-actions">
      <button class="del" type="button" title="Удалить">✕</button>
    </div>`;
  return li;
}

function renderEmptyStates() {
  document.querySelectorAll(".kanban-list").forEach((ul) => {
    if (ul.children.length === 0) {
      const empty = document.createElement("div");
      empty.className = "empty-state";
      empty.textContent = "Пусто";
      ul.appendChild(empty);
    }
  });
}

function renderKanban(kanban) {
  document.querySelectorAll(".kanban-list").forEach((ul) => (ul.innerHTML = ""));
  for (const col of ["todo", "doing", "done"]) {
    const list = document.querySelector(`[data-list="${col}"]`);
    if (!list) continue;
    (kanban[col] || []).forEach((t) => list.appendChild(createTaskEl(t)));
  }
  renderEmptyStates();
}

async function loadAll() {
  try {
    const res = await fetch("/api/tasks");
    const kanban = await res.json();
    renderKanban(kanban);
  } catch (err) {
    showToast("Ошибка загрузки", "error");
  }
}

if (form && input) {
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const title = input.value.trim();
    if (!title) return;

    const res = await fetch("/api/tasks", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title, column: "todo" }),
    });
    if (!res.ok) { showToast("Не удалось добавить", "error"); return; }

    input.value = "";
    await loadAll();
    showToast("Задача добавлена");
  });
}

if (board) {
  board.addEventListener("click", async (e) => {
    if (!e.target.classList.contains("del")) return;
    const li = e.target.closest(".kanban-card");
    if (!li) return;
    const id = li.dataset.id;

    const res = await fetch(`/api/tasks/${id}`, { method: "DELETE" });
    if (!res.ok) { showToast("Не удалось удалить", "error"); return; }

    li.remove();
    renderEmptyStates();
    showToast("Задача удалена");
  });
}

if (board) {
  board.addEventListener("dragstart", (e) => {
    const li = e.target.closest(".kanban-card");
    if (!li) return;
    draggedEl = li;
    li.classList.add("dragging");
    e.dataTransfer.effectAllowed = "move";
    e.dataTransfer.setData("text/plain", li.dataset.id);
  });

  board.addEventListener("dragend", () => {
    if (draggedEl) draggedEl.classList.remove("dragging");
    draggedEl = null;
    document.querySelectorAll(".kanban-list")
      .forEach((ul) => ul.classList.remove("drag-over"));
  });
}

document.querySelectorAll(".kanban-list").forEach((list) => {
  list.addEventListener("dragover", (e) => {
    e.preventDefault();
    e.dataTransfer.dropEffect = "move";
    list.classList.add("drag-over");
  });

  list.addEventListener("dragleave", (e) => {
    if (!list.contains(e.relatedTarget)) list.classList.remove("drag-over");
  });

  list.addEventListener("drop", async (e) => {
    e.preventDefault();
    list.classList.remove("drag-over");
    if (!draggedEl) return;

    const to   = list.closest(".kanban-col").dataset.status;
    const from = draggedEl.closest(".kanban-col").dataset.status;
    if (to === from) return;

    const id = draggedEl.dataset.id;

    const empty = list.querySelector(".empty-state");
    if (empty) empty.remove();

    list.appendChild(draggedEl);

    const res = await fetch(`/api/tasks/${id}/move`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ to }),
    });

    if (!res.ok) {
      showToast("Не удалось переместить", "error");
      await loadAll();
      return;
    }

    const data = await res.json();

    if (data.pet && typeof window.updateXPWidget === "function") {
      window.updateXPWidget(data.pet);
    } else if (typeof window.refreshXP === "function") {
      window.refreshXP();
    }

    if (data.new_achievements && data.new_achievements.length) {
      if (typeof window.showRewardPopups === "function") {
        window.showRewardPopups(data.new_achievements);
      }
    }

    if (to === "done") showToast("Задача выполнена! +10 XP за учёбу");
  });
});

loadAll();