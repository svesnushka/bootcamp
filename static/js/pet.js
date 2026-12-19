api("/state").then((s) => {
  const pet = s.pet;
  document.getElementById("pet-name").textContent = "Имя: " + pet.name;
  document.getElementById("pet-level").textContent = "Уровень: " + pet.level;
  document.getElementById("pet-xp").textContent = "Опыт: " + pet.xp + " XP";
});