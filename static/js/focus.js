const DURATION = 25 * 60;
let remaining = DURATION;
let timer = null;

const display = document.getElementById("timer-display");
const btnStart = document.getElementById("btn-start");
const btnPause = document.getElementById("btn-pause");
const btnReset = document.getElementById("btn-reset");

function render() {
  const m = String(Math.floor(remaining / 60)).padStart(2, "0");
  const s = String(remaining % 60).padStart(2, "0");
  display.textContent = `${m}:${s}`;
}

function tick() {
  remaining -= 1;
  render();
  if (remaining <= 0) {
    stop();
    api("/focus/complete", {
      method: "POST",
      body: JSON.stringify({ minutes: 25 }),
    }).then(() => {
      remaining = DURATION;
      render();
    });
  }
}

function start() {
  if (timer) return;
  timer = setInterval(tick, 1000);
  btnStart.disabled = true;
  btnPause.disabled = false;
}

function stop() {
  clearInterval(timer);
  timer = null;
  btnStart.disabled = false;
  btnPause.disabled = true;
}

btnStart.onclick = start;
btnPause.onclick = stop;
btnReset.onclick = () => {
  stop();
  remaining = DURATION;
  render();
};

render();
btnPause.disabled = true;