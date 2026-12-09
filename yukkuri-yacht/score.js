'use strict';
const $ = id => document.getElementById(id);
const key = 'dcba.yukkuri-yacht.v1';
const blank = () => Array(12).fill(null);
const total = player => player.scores.reduce((sum, v) => sum + (v ?? 0), 0);
let game, dice = [], target, storageIssue = '';
function valid(g) {
  return g?.version === 1 && Array.isArray(g.players) && g.players.length >= 1 && g.players.length <= 4 &&
    Number.isInteger(g.active) && g.active >= 0 && g.active < g.players.length &&
    g.players.every(p => typeof p?.name === 'string' && Array.isArray(p.scores) && p.scores.length === 12 &&
      p.scores.every((v,i) => v === null || Yacht.allowed[i].has(v)));
}
try {
  const raw = localStorage.getItem(key);
  if (raw) {
    const loaded = JSON.parse(raw);
    if (!valid(loaded)) throw Error();
    game = loaded;
  }
} catch { storageIssue = '保存記録を読み込めませんでした。'; }
function persist() {
  try {
    localStorage.setItem(key, JSON.stringify(game));
    storageIssue = '';
  } catch { storageIssue = 'このブラウザーに保存できません。画面を閉じる前に記録を控えてください。'; }
}
function button(text, action) {
  const b = document.createElement('button');
  b.type = 'button'; b.textContent = text; b.onclick = action;
  return b;
}
function renderNames() {
  const inputs = [...$('names').querySelectorAll('input')].map(n => n.value);
  $('names').replaceChildren();
  for (let i = 0; i < Number($('count').value); i++) {
    const label = document.createElement('label');
    label.textContent = 'P' + (i + 1) + ' 名前';
    const input = document.createElement('input');
    input.maxLength = 30; input.placeholder = 'プレイヤー' + (i + 1); input.value = inputs[i] ?? game?.players[i]?.name ?? '';
    label.append(input); $('names').append(label);
  }
}
$('count').onchange = renderNames;
$('start').onsubmit = e => {
  e.preventDefault();
  if (game && !confirm('今の得点表を消して、新しいゲームを始めますか？')) return;
  game = {version:1, active:0, last:null, players:[...$('names').querySelectorAll('input')].map(n => ({name:n.value.trim() || n.placeholder, scores:blank()}))};
  dice = []; persist(); render();
};
$('new').onclick = () => {
  $('board').hidden = true; $('setup').hidden = false; $('back').hidden = false;
  $('count').value = String(game.players.length); $('names').replaceChildren(); renderNames(); $('count').focus();
};
$('back').onclick = () => render();
function render() {
  $('save').textContent = storageIssue || (game ? 'このブラウザーに自動保存済み' : '名前は空欄でも始められます。');
  $('setup').hidden = !!game; $('board').hidden = !game;
  if (!game) return;
  const player = game.players[game.active];
  $('who').textContent = 'P' + (game.active + 1) + '　' + player.name;
  $('progress').textContent = total(player) + ' 点　／　記録済み ' + player.scores.filter(v => v !== null).length + ' / 12';
  $('tabs').replaceChildren(...game.players.map((p,i) => {
    const b = button('P' + (i+1) + ' ' + p.name + ' · ' + total(p) + '点', () => {
      game.active = i; dice = []; persist(); render();
    });
    b.setAttribute('aria-pressed', String(i === game.active)); return b;
  }));
  $('scores').replaceChildren(...player.scores.map((value,i) => {
    const b = button(Yacht.names[i], () => openEntry(i));
    const info = document.createElement('small');
    info.textContent = value === null ? '＋ 未記入' : value + '点・記録済み';
    b.classList.toggle('filled', value !== null); b.append(info); return b;
  }));
  $('undo').disabled = !game.last;
  renderResult(); renderDice();
}
function renderResult() {
  const box = $('result');
  box.hidden = game.players.some(p => p.scores.includes(null));
  box.replaceChildren();
  if (box.hidden) return;
  const order = game.players.map((p,i) => ({label:'P'+(i+1)+' '+p.name, points:total(p)})).sort((a,b) => b.points-a.points);
  const title = document.createElement('h2');
  const winners = order.filter(p => p.points === order[0].points);
  title.textContent = order.length === 1 ? 'ゲーム終了！ '+order[0].points+'点' :
    'ゲーム終了！ '+winners.map(p => p.label).join('・')+(winners.length > 1 ? ' 同時優勝' : ' 優勝');
  box.append(title);
  if (order.length > 1) for (const p of order) {
    const line = document.createElement('p');
    line.textContent = (1 + order.findIndex(q => q.points === p.points))+'位　'+p.label+'　'+p.points+'点';
    box.append(line);
  }
}
function openEntry(i, calculated) {
  const player = game.players[game.active], old = player.scores[i], fromDice = calculated !== undefined;
  if (fromDice && old !== null) return;
  target = {player:game.active, slot:i, fromDice};
  $('title').textContent = 'P'+(game.active+1)+' '+player.name+' ／ '+Yacht.names[i];
  $('condition').textContent = Yacht.conditions[i] + (i>=1 && i<=5 ? ' '+Yacht.bonus : '');
  $('points').value = calculated ?? old ?? '';
  $('points').readOnly = fromDice;
  $('hint').textContent = fromDice ? 'このプレイヤー・欄・得点で記録します。' : '応援を含む最終得点を入力してください。';
  $('error').textContent = ''; $('erase').hidden = old === null;
  $('choices').replaceChildren();
  const choices = [...Yacht.allowed[i]].sort((a,b) => a-b);
  if (!fromDice && choices.length <= 8) $('choices').append(...choices.map(v => button(String(v), () => { $('points').value = v; $('error').textContent = ''; })));
  $('edit').showModal();
}
function update(value) {
  const {player, slot, fromDice} = target;
  const scores = game.players[player].scores;
  if (fromDice && scores[slot] !== null) return;
  game.last = {player, slot, previous:scores[slot]};
  scores[slot] = value; dice = []; persist(); $('edit').close(); render();
}
$('entry').onsubmit = e => {
  e.preventDefault();
  const n = $('points').valueAsNumber;
  if (!Yacht.allowed[target.slot].has(n)) { $('error').textContent = 'この欄で記録できる点数を入力してください。'; return; }
  update(n);
};
$('erase').onclick = () => { if (confirm('この欄を未記入に戻しますか？')) update(null); };
$('cancel').onclick = () => $('edit').close();
$('undo').onclick = () => {
  const last = game.last;
  if (!last || !confirm(game.players[last.player].name+'の「'+Yacht.names[last.slot]+'」を変更前に戻しますか？')) return;
  game.players[last.player].scores[last.slot] = last.previous; game.active = last.player; game.last = null; dice = []; persist(); render();
};
function renderDice() {
  const labels = ['ゆ','２','３','４','５','６'];
  $('keys').replaceChildren(...labels.map((label,i) => {
    const b = button(label, () => { if (dice.length < 5) dice.push(i+1); renderDice(); });
    b.disabled = dice.length >= 5; return b;
  }));
  $('rolled').textContent = dice.length+' / 5　'+dice.map(n => labels[n-1]).join('・');
  $('clear').disabled = $('pop').disabled = !dice.length;
  $('options').replaceChildren();
  if (dice.length !== 5) return;
  Yacht.score(dice).forEach((v,i) => {
    const row = document.createElement('div'); row.className = 'helper-row';
    const info = document.createElement('span');
    info.textContent = Yacht.names[i]+'　'+(v ? '成立・'+v+'点' : '該当なし・０点');
    const used = game.players[game.active].scores[i] !== null;
    const b = button(used ? '記録済み' : '選ぶ', () => openEntry(i,v)); b.disabled = used;
    row.append(info,b); $('options').append(row);
  });
}
$('clear').onclick = () => { dice = []; renderDice(); };
$('pop').onclick = () => { dice.pop(); renderDice(); };
renderNames(); render();
$('offline').textContent = '読み込み後は、この画面を開いたまま圏外で使えます。';
if ('serviceWorker' in navigator && ['https:','http:'].includes(location.protocol)) {
  navigator.serviceWorker.register('sw.js').then(() => navigator.serviceWorker.ready).then(() => {
    $('offline').textContent = 'オフライン準備完了。この得点表をブックマークすると、同じブラウザーで圏外でも開けます。案内ページとPDFはオンラインで開いてください。';
  }).catch(() => {});
}
