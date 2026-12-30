// static/js/pet.js

function showToast(msg, type = "") {
  const toast = document.getElementById("toast");
  if (!toast) return;
  toast.textContent = msg;
  toast.className = `toast show ${type}`.trim();
  setTimeout(() => { toast.className = "toast"; }, 2500);
}

function applyPet(pet) {
  if (!pet) return;

  const setText = (id, val) => {
    const el = document.getElementById(id);
    if (el) el.textContent = val;
  };

  setText("pet-name", pet.name ?? "Кодик");
  setText("pet-level", pet.level ?? 1);
  setText("pet-total-xp", pet.xp ?? 0);
  setText("pet-xp-in-level", pet.xp_in_level ?? 0);
  setText("pet-study-xp", pet.study_xp ?? 0);
  setText("pet-game-xp", pet.game_xp ?? 0);
  setText("pet-hunger", pet.hunger ?? 0);
  setText("pet-happy", pet.happiness ?? 0);
  setText("pet-mood", pet.mood ?? "спокоен");

  const bar = document.getElementById("pet-xp-bar");
  if (bar) {
    bar.style.width = Math.min(100, Math.max(0, Number(pet.xp_in_level ?? 0))) + "%";
  }

  if (typeof window.updateXPWidget === "function") {
    window.updateXPWidget(pet);
  }
}

async function feedPet() {
  try {
    const res = await fetch("/api/pet/feed", { method: "POST" });
    if (!res.ok) { showToast("Не удалось покормить", "error"); return; }
    const data = await res.json();
    applyPet(data.pet);
    showToast("Питомец покормлен! +5 🎮 XP");

    if (data.new_achievements && data.new_achievements.length) {
      if (typeof window.showRewardPopups === "function") {
        window.showRewardPopups(data.new_achievements);
      }
    }
  } catch (e) {
    showToast("Ошибка сети", "error");
  }
}

async function playPet() {
  try {
    const res = await fetch("/api/pet/play", { method: "POST" });
    if (!res.ok) { showToast("Не удалось поиграть", "error"); return; }
    const data = await res.json();
    applyPet(data.pet);
    showToast("Поиграли с питомцем! +5 🎮 XP");

    if (data.new_achievements && data.new_achievements.length) {
      if (typeof window.showRewardPopups === "function") {
        window.showRewardPopups(data.new_achievements);
      }
    }
  } catch (e) {
    showToast("Ошибка сети", "error");
  }
}

async function renamePet() {
  const current = document.getElementById("pet-name")?.textContent || "Кодик";
  const name = prompt("Как назвать питомца?", current);
  if (!name || !name.trim()) return;

  try {
    const res = await fetch("/api/pet/rename", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name: name.trim() }),
    });
    if (!res.ok) { showToast("Не удалось переименовать", "error"); return; }
    const pet = await res.json();
    applyPet(pet);
    showToast("Имя изменено");
  } catch (e) {
    showToast("Ошибка сети", "error");
  }
}

document.addEventListener("DOMContentLoaded", () => {
  if (typeof window.refreshXP === "function") window.refreshXP();
});