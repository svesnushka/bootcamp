// Эмодзи по уровням: индекс = level - 1, дальше — последний
const EMOJI_BY_LEVEL = ["🐣", "🐥", "🐤", "🐔", "🦆", "🦅", "🐉"];

function emojiForLevel(level) {
  const idx = Math.min(Math.max(level - 1, 0), EMOJI_BY_LEVEL.length - 1);
  return EMOJI_BY_LEVEL[idx];
}

function updatePetImage(level) {
  const big = document.getElementById("pet-big");
  if (big) big.textContent = emojiForLevel(level);
}

async function refresh() {
  const s = await api("/state");
  const p = s.pet;
  document.getElementById("pet-name").textContent = p.name;
  document.getElementById("pet-level").textContent = p.level;
  document.getElementById("pet-xp").textContent = p.xp;
  document.getElementById("pet-hunger").textContent = p.hunger;
  document.getElementById("pet-happy").textContent = p.happiness;

  const bar = document.getElementById("pet-xp-bar");
  if (bar) bar.style.width = (p.xp % 100) + "%";

  updatePetImage(p.level);
}

async function action(path) {
  const res = await api(path, { method: "POST" });
  if (res.new_achievements?.length) {
    alert("Новые награды: " + res.new_achievements.map(a => a.icon + " " + a.title).join(", "));
  }
  refresh();
}

function feedPet() { action("/pet/feed"); }
function playPet() { action("/pet/play"); }

function renamePet() {
  const name = prompt("Новое имя питомца:", document.getElementById("pet-name").textContent);
  if (!name) return;
  api("/pet/rename", {
    method: "POST",
    body: JSON.stringify({ name }),
  }).then(refresh);
}

refresh();