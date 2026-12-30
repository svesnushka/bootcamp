// static/js/timer.js
// Таймер Помодоро с сохранением в localStorage

const STORAGE_KEY = "studyflow_timer";

let timer = null;
let state = {
  mode: 25,
  remaining: 25 * 60,
  running: false,
  endsAt: null,
  label: "Работа",
};

// ---------- Toast ----------
function ensureToastEl() {
  let toast = document.getElementById("toast");
  if (!toast) {
    toast = document.createElement("div");
    toast.id = "toast";
    toast.className = "toast";
    document.body.appendChild(toast);
  }
  return toast;
}

function showToast(msg, type = "") {
  const toast = ensureToastEl();
  toast.textContent = msg;
  toast.className = `toast show ${type}`.trim();
  setTimeout(() => {
    toast.className = "toast";
  }, 2800);
}

// ---------- Таймер ----------
function load() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) state = JSON.parse(raw);
  } catch (e) {
    // игнорируем битые данные
  }
  if (state.running && state.endsAt && Date.now() >= state.endsAt) {
    finishSession();
  }
}

function save() {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  } catch (e) {
    // ignore
  }
}

function render() {
  const display = document.getElementById("timer-display");
  const modeEl = document.getElementById("timer-mode");
  if (!display) return;

  const m = String(Math.floor(state.remaining / 60)).padStart(2, "0");
  const s = String(state.remaining % 60).padStart(2, "0");
  display.textContent = `${m}:${s}`;

  if (modeEl) modeEl.textContent = state.label;

  const btnStart = document.getElementById("btn-start");
  if (btnStart) btnStart.disabled = state.running;
}

function tick() {
  if (!state.running) return;

  const left = Math.max(0, Math.round((state.endsAt - Date.now()) / 1000));
  state.remaining = left;

  if (left <= 0) {
    finishSession();
  } else {
    render();
    save();
  }
}

async function finishSession() {
  state.running = false;
  state.endsAt = null;
  state.remaining = state.mode * 60;
  save();
  render();

  try {
    const res = await fetch("/api/focus/complete", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ minutes: state.mode }),
    });

    if (!res.ok) {
      throw new Error("Ошибка сервера");
    }

    const data = await res.json();

    // 1. Обновляем XP-виджет в шапке
    if (data.pet && typeof window.updateXPWidget === "function") {
      window.updateXPWidget(data.pet);
    } else if (typeof window.refreshXP === "function") {
      window.refreshXP();
    }

    // 2. Зелёный toast о завершении сессии
    showToast("Сессия завершена! +25 XP за учёбу");

    // 3. Модальное окно с новыми наградами (если открылись)
    if (data.new_achievements && data.new_achievements.length) {
      if (typeof window.showRewardPopups === "function") {
        window.showRewardPopups(data.new_achievements);
      }
    }

    // 4. Обновляем счётчики минут и помидоров на странице таймера
    const stRes = await fetch("/api/state");
    if (stRes.ok) {
      const st = await stRes.json();
      const totalEl = document.getElementById("timer-total");
      const countEl = document.getElementById("timer-count");
      if (totalEl && st.stats) totalEl.textContent = st.stats.total_minutes;
      if (countEl && st.stats) countEl.textContent = st.stats.pomodoros;
    }
  } catch (e) {
    console.error("Не удалось записать сессию:", e);
    showToast("Не удалось сохранить сессию", "error");
  }
}

function startTimer() {
  if (state.running) return;

  state.running = true;
  state.endsAt = Date.now() + state.remaining * 1000;
  save();
  render();

  if (timer) clearInterval(timer);
  timer = setInterval(tick, 250);
}

function pauseTimer() {
  if (!state.running) return;

  state.running = false;
  state.endsAt = null;
  save();
  render();

  if (timer) clearInterval(timer);
  timer = null;
}

function resetTimer() {
  if (timer) clearInterval(timer);
  timer = null;

  state.running = false;
  state.endsAt = null;
  state.remaining = state.mode * 60;
  save();
  render();
}

function setMode(minutes, btn) {
  if (timer) clearInterval(timer);
  timer = null;

  state.mode = minutes;
  state.remaining = minutes * 60;
  state.running = false;
  state.endsAt = null;
  state.label = minutes === 5
    ? "Перерыв"
    : minutes === 50
      ? "Глубокая работа"
      : "Работа";

  save();
  render();

  document.querySelectorAll(".timer-modes .btn").forEach((b) => b.classList.remove("active"));
  if (btn) btn.classList.add("active");
}

load();
render();

if (state.running) {
  timer = setInterval(tick, 250);
}