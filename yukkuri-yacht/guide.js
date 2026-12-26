for (const box of document.querySelectorAll('[data-rules]')) {
  box.innerHTML = Yacht.names.map((name, i) => '<tr><th scope="row">' + name + '</th><td>' + Yacht.conditions[i] + '</td></tr>').join('');
}
for (const key of ['steps','examples','bonus','cheer','fight','timing','face']) {
  for (const el of document.querySelectorAll('[data-' + key + ']')) {
    if (key === 'steps') el.innerHTML = Yacht.steps.map(s => '<li>' + s + '</li>').join('');
    else if (key === 'examples') el.innerHTML = Yacht.examples.map(([roll, result]) => '<div><dt>' + roll + '</dt><dd>' + result + '</dd></div>').join('');
    else el.textContent = Yacht[key];
  }
}

for (const list of document.querySelectorAll('[data-slot-names]')) {
  for (const name of Yacht.names) {
    const row = document.createElement('li');
    row.textContent = name;
    list.append(row);
  }
}

// The score page is the only place that writes a saved game.
const playLabel = document.getElementById('play-label');
if (playLabel) {
  const initial = playLabel.textContent;
  const showResume = () => {
    playLabel.textContent = initial;
    try {
      const saved = JSON.parse(localStorage.getItem('dcba.yukkuri-yacht.v1'));
      if (saved?.version === 1 && saved.players?.length) {
        playLabel.textContent = saved.players.some(p => p.scores.includes(null))
          ? '続きから得点をつける' : '前回の結果・新しいゲーム';
      }
    } catch { /* Keep the standard link if storage is unavailable. */ }
  };
  showResume();
  window.addEventListener('pageshow', showResume);
  window.addEventListener('storage', showResume);
}
