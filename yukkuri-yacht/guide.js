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
