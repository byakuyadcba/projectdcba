const target = document.getElementById('sheetRows');
Yacht.names.forEach((name,i) => {
  const row = target.insertRow();
  const label = document.createElement('th'); label.scope = 'row'; label.textContent = name;
  row.append(label); row.insertCell().textContent = Yacht.conditions[i];
  for (let n=0;n<4;n++) row.insertCell();
});
