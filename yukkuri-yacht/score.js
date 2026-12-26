'use strict';
const $ = id => document.getElementById(id);
const key = 'dcba.yukkuri-yacht.v1';
const blank = () => Array(12).fill(null);
const total = player => player.scores.reduce((sum, v) => sum + (v ?? 0), 0);
const complete = player => !player.scores.includes(null);
const playerLabel = (p, i) => 'P' + (i + 1) + ' ' + p.name;
const tabLabel = (p, i) => p.name === 'プレイヤー' + (i + 1) ? 'P' + (i + 1) : playerLabel(p, i);
let game, target, dice = [], storageIssue = '';

function valid(g) {
  return g?.version === 1 && Array.isArray(g.players) && g.players.length >= 1 && g.players.length <= 4 &&
    Number.isInteger(g.active) && g.active >= 0 && g.active < g.players.length &&
    g.players.every(p => typeof p?.name === 'string' && Array.isArray(p.scores) && p.scores.length === 12 &&
      p.scores.every((v, i) => v === null || Yacht.allowed[i].has(v)));
}

function restore(raw) {
  const g = JSON.parse(raw);
  if (!valid(g)) throw Error();
  const last = g.last;
  if (last && !(Number.isInteger(last.player) && g.players[last.player] &&
    Number.isInteger(last.slot) && Yacht.allowed[last.slot] &&
    (last.previous === null || Yacht.allowed[last.slot].has(last.previous)))) g.last = null;
  game = g;
}

try {
  const raw = localStorage.getItem(key);
  if (raw) restore(raw);
} catch { storageIssue = '保存記録を読み込めませんでした。'; }

function persist() {
  try {
    localStorage.setItem(key, JSON.stringify(game));
    storageIssue = '';
  } catch { storageIssue = '保存できません。画面を閉じる前に得点を控えてください。'; }
}

// Another tab may have recorded a turn while a confirmation was open.
window.addEventListener('storage', e => {
  if (e.key !== key || !e.newValue) return;
  try { restore(e.newValue); } catch { return; }
  $('edit').close();
  storageIssue = '';
  render();
});

function el(tag, text, cls) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text !== undefined) node.textContent = text;
  return node;
}
function button(text, action) {
  const b = el('button', text);
  b.type = 'button';
  b.onclick = action;
  return b;
}

function setup() {
  $('board').hidden = true;
  $('setup').hidden = false;
  $('back').hidden = !game;
  const count = game?.players.length ?? 1;
  $('count').querySelectorAll('input')[count - 1].checked = true;
  $('names').replaceChildren();
  for (let i = 0; i < 4; i++) {
    const label = el('label', 'P' + (i + 1));
    const input = el('input');
    input.maxLength = 30;
    input.placeholder = 'プレイヤー' + (i + 1);
    input.value = game?.players[i]?.name ?? '';
    label.append(input);
    $('names').append(label);
  }
  showNames();
  window.scrollTo(0, 0);
}
function showNames() {
  const count = Number($('start').elements.count.value);
  [...$('names').children].forEach((label, i) => {
    label.hidden = label.firstElementChild.disabled = i >= count;
  });
}
$('count').onchange = showNames;
$('start').onsubmit = e => {
  e.preventDefault();
  if (game && !confirm('今の得点表を消して、新しいゲームを始めますか？')) return;
  const players = [...$('names').querySelectorAll('input:enabled')].map(n => ({
    name: n.value.trim() || n.placeholder, scores: blank()
  }));
  game = {version: 1, active: 0, last: null, players};
  saveAndShow();
};
$('new').onclick = setup;
$('back').onclick = () => render();
$('help').onclick = () => {
  $('reference').showModal();
  $('reference').scrollTop = 0;
};
$('close-help').onclick = () => $('reference').close();

function saveAndShow() {
  persist();
  render();
  window.scrollTo(0, 0);
}

// A face is always a one. Keep numeric labels available to screen readers.
function die(n) {
  const face = el('span', undefined, 'die');
  face.setAttribute('aria-hidden', 'true');
  if (n === 1) {
    const img = el('img');
    img.src = '../images/yukkuri-yacht/reimu-die-face.webp';
    img.alt = '';
    face.append(img);
  } else {
    const places = [[], [], [1,9], [1,5,9], [1,3,7,9], [1,3,5,7,9], [1,3,4,6,7,9]];
    for (const pos of places[n]) {
      const dot = el('i');
      dot.style.gridArea = Math.ceil(pos / 3) + ' / ' + ((pos - 1) % 3 + 1);
      face.append(dot);
    }
  }
  return face;
}

function categoryIcon(i) {
  if (i < 6) return die(i + 1);
  const paths = [
    'M12 2l3 6 7 1-5 5 1 7-6-3-6 3 1-7-5-5 7-1z',
    'M2 11l10-9 10 9M5 9v12h14V9m-9 12v-7h4v7',
    'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
    'M2 19h6v-5h6V9h7m-4-4 4 4-4 4',
    'M2 21h5v-5h5v-5h5V6h5m-4-4 4 4-4 4',
    'M2 16h20l-4 5H6zM12 16V2l8 11h-8m-3-7v7H4z'
  ];
  const svg = document.createElementNS('http://www.w3.org/2000/svg','svg');
  const path = document.createElementNS(svg.namespaceURI, 'path');
  svg.setAttribute('aria-hidden','true');
  svg.setAttribute('viewBox','0 0 24 24');
  path.setAttribute('d', paths[i - 6]);
  svg.append(path);
  return svg;
}

function render() {
  $('save').textContent = storageIssue || (game ? 'このブラウザーに自動保存済み' : '得点はこのブラウザーに自動保存されます');
  $('save').classList.toggle('warning', !!storageIssue);
  if (!game) return setup();
  $('setup').hidden = true;
  $('board').hidden = false;
  const {players, active, last} = game;
  const player = players[active];
  const done = players.every(complete);
  const filled = player.scores.filter(v => v !== null).length;
  $('who').textContent = tabLabel(player, active) + (filled === 12 ? ' ・ 記録完了' : ' の手番');
  $('progress').textContent = filled + ' / 12 記録';
  $('tabs').replaceChildren(...players.map((p, i) => {
    const b = button('', () => {
      if (game.active === i) return;
      const keepRoll = !$('calculator').hidden && !complete(p);
      const roll = dice;
      game.active = i;
      saveAndShow();
      if (keepRoll) setCalculator(true, roll);
    });
    b.append(el('span', tabLabel(p, i)), el('strong', total(p) + '点'));
    b.setAttribute('aria-label', playerLabel(p,i) + '、' + total(p) + '点' + (complete(p) ? '、記録完了' : ''));
    b.setAttribute('aria-pressed', String(i === active));
    return b;
  }));
  $('scores').replaceChildren(...player.scores.map((value, i) => {
    const b = button('', () => openEntry(i));
    const filled = value !== null;
    b.append(categoryIcon(i), el('span', Yacht.names[i]), el('strong', filled ? value + '点' : '＋'));
    b.classList.toggle('filled', filled);
    b.setAttribute('aria-label', Yacht.names[i] + (filled ? '、' + value + '点、記録済み、訂正' : '、未記入、入力'));
    return b;
  }));
  $('undo').hidden = !last;
  if (last) {
    const value = players[last.player].scores[last.slot];
    $('last').textContent = 'P' + (last.player + 1) + '「' + Yacht.names[last.slot] + '」' +
      (value === null ? 'を未記入に戻しました' : value + '点を記録');
  } else {
    $('last').textContent = done ? '各欄を押して訂正できます。' : '点数がわかるときは、欄を押して直接入力';
  }
  renderResult(done);
  $('helper').hidden = complete(player);
  setCalculator(false);
}

function renderResult(done) {
  const box = $('result');
  box.hidden = !done;
  box.replaceChildren();
  if (!done) return;
  const order = game.players.map((p, i) => ({label: playerLabel(p,i), points: total(p)}))
    .sort((a,b) => b.points - a.points);
  const winners = order.filter(p => p.points === order[0].points);
  box.append(el('p', 'ゲーム終了', 'kicker'));
  box.append(el('h2', order.length === 1 ? order[0].points + '点' :
    winners.map(p => p.label).join('・') + (winners.length > 1 ? ' 同時優勝！' : ' 優勝！')));
  if (order.length > 1) for (const p of order) {
    const row = el('div');
    const rank = 1 + order.findIndex(q => q.points === p.points);
    row.append(el('b', rank + '位'), el('span', p.label), el('strong', p.points + '点'));
    box.append(row);
  }
  box.append(button('もう一度遊ぶ', setup));
}

function openEntry(slot, calculated) {
  const player = game.players[game.active];
  const old = player.scores[slot];
  const fromDice = calculated !== undefined;
  if (fromDice && old !== null) return;
  target = {player: game.active, slot, fromDice};
  $('recipient').textContent = playerLabel(player, game.active) + (old !== null ? '　訂正' : '　記録');
  const numbered = slot >= 1 && slot <= 5;
  $('title').textContent = Yacht.names[slot] + (numbered ? 'の欄' : '');
  $('condition').textContent = Yacht.conditions[slot];
  if (numbered) {
    const n = slot + 1;
    const count = dice.filter(v => v === n).length;
    const doubled = dice.filter(v => v === 1).length === 1;
    $('condition').textContent = fromDice
      ? n + ' × ' + count + '個' + (doubled ? ' × ２（応援）' : '') + ' ＝ ' + calculated + '点'
      : Yacht.names[slot] + 'の目の合計。ゆっくりがちょうど１体なら２倍！ ２体以上はケンカで応援なし。';
  }
  $('points').value = calculated ?? old ?? '';
  $('points').readOnly = fromDice;
  $('hint').textContent = fromDice
    ? '出目　' + dice.map(faceLabel).join('・') + (calculated === 0 ? '（０点で使用済みになります）' : '')
    : (numbered ? '応援を含めた' : '') + '最終得点を選ぶか、入力してください。';
  $('error').textContent = '';
  $('erase').hidden = old === null;
  $('commit').textContent = old === null ? '記録する' : '訂正する';
  $('choices').replaceChildren();
  const values = [...Yacht.allowed[slot]].sort((a,b) => a - b);
  if (!fromDice) {
    const options = values.length <= 8 ? values : [0];
    if (options.length === 1) $('hint').textContent = '５個の合計を入力するか、０点を選んでください。';
    for (const v of options) {
      const b = button(v + '点', () => { $('points').value = v; selectScore(); });
      b.dataset.points = v;
      $('choices').append(b);
    }
    selectScore();
  }
  $('edit').showModal();
  $('edit').scrollTop = 0;
}
function selectScore() {
  $('error').textContent = '';
  for (const b of $('choices').children) {
    b.setAttribute('aria-pressed', String(Number(b.dataset.points) === $('points').valueAsNumber));
  }
}
$('points').oninput = selectScore;
function update(value) {
  const {player, slot, fromDice} = target;
  const {players} = game;
  const scores = players[player].scores;
  const previous = scores[slot];
  if (fromDice && previous !== null) return;
  $('edit').close();
  if (value === previous) return;
  game.last = {player, slot, previous};
  scores[slot] = value;
  // Only a newly filled slot ends a turn. A correction never advances play.
  if (previous === null && value !== null) {
    for (let offset = 1; offset < players.length; offset++) {
      const next = (player + offset) % players.length;
      if (!complete(players[next])) { game.active = next; break; }
    }
  }
  saveAndShow();
}
$('entry').onsubmit = e => {
  e.preventDefault();
  const n = $('points').valueAsNumber;
  if (!Yacht.allowed[target.slot].has(n)) {
    $('error').textContent = 'この欄に記録できる点数を入力してください。';
    return;
  }
  update(n);
};
$('erase').onclick = () => { if (confirm('この欄を未記入に戻しますか？')) update(null); };
$('cancel').onclick = () => $('edit').close();
$('undo').onclick = () => {
  const last = game.last;
  if (!last) return;
  const p = game.players[last.player];
  if (!confirm(playerLabel(p,last.player) + 'の「' + Yacht.names[last.slot] + '」を変更前に戻しますか？')) return;
  p.scores[last.slot] = last.previous;
  game.active = last.player;
  game.last = null;
  saveAndShow();
};

const faceLabel = n => n === 1 ? 'ゆ' : String(n);
function setCalculator(open, roll = []) {
  $('calculator').hidden = !open;
  $('manual').hidden = open;
  $('helper').setAttribute('aria-expanded', String(open));
  $('helper').querySelector('span').textContent = open ? '得点表に戻る' : '出目から得点を計算';
  dice = roll;
  if (open) renderDice();
}
$('helper').onclick = () => setCalculator($('calculator').hidden);
for (let n = 1; n <= 6; n++) {
  const b = button('', () => { if (dice.length < 5) { dice.push(n); renderDice(); } });
  b.append(die(n), el('span', n === 1 ? '顔' : String(n)));
  b.setAttribute('aria-label', n === 1 ? 'ゆっくり（１）' : String(n));
  $('keys').append(b);
}
$('clear').onclick = () => { dice = []; renderDice(); };
$('pop').onclick = () => { dice.pop(); renderDice(); };

function renderDice() {
  const ready = dice.length === 5;
  $('roll-count').textContent = '出目 ' + dice.length + ' / 5';
  $('rolled').replaceChildren();
  for (let i = 0; i < 5; i++) {
    if (!dice[i]) {
      $('rolled').append(el('span', '·'));
      continue;
    }
    const b = button('', () => { dice.splice(i,1); renderDice(); });
    b.setAttribute('aria-label', (i + 1) + '個目の' + faceLabel(dice[i]) + 'を取り除く');
    b.append(die(dice[i]));
    $('rolled').append(b);
  }
  for (const b of $('keys').children) b.disabled = ready;
  $('clear').disabled = $('pop').disabled = !dice.length;
  $('options').replaceChildren();
  const faces = dice.filter(n => n === 1).length;
  $('bonus').classList.toggle('cheering', ready && faces === 1);
  if (!ready) {
    $('bonus').textContent = dice.length ? 'あと' + (5 - dice.length) + '個。選んだ目をタップすると外せます。' :
      '最後の出目を５個選んでね。どのキャラも「顔」です。';
    return;
  }
  $('bonus').textContent = faces === 1 ? '１体の応援で２〜６は２倍！ 表示は計算済みです。' :
    faces > 1 ? faces + '体でケンカ！ 応援ボーナスなし。' : '顔は０体。応援ボーナスなし。';
  const scores = game.players[game.active].scores;
  const values = Yacht.score(dice);
  const available = i => scores[i] === null;
  const groups = [
    ['成立した欄から１つ選ぶ', i => available(i) && values[i] > 0],
    ['該当なし・０点で記録', i => available(i) && values[i] === 0],
    ['記録済み・選択不可', i => !available(i)]
  ];
  for (const [title, include] of groups) {
    const slots = values.map((v,i) => i).filter(include).sort((a,b) => values[b] - values[a]);
    if (!slots.length) continue;
    const group = el('div', undefined, 'options-group');
    $('options').append(el('h3', title), group);
    for (const i of slots) {
      const b = button('', () => openEntry(i, values[i]));
      b.dataset.slot = i;
      b.disabled = !available(i);
      b.append(el('span', Yacht.names[i]), el('strong', values[i] + '点'));
      group.append(b);
    }
  }
}

render();
$('offline').textContent = '読み込み後はこの画面を開いたまま圏外でも使えます。';
if ('serviceWorker' in navigator && ['https:', 'http:'].includes(location.protocol)) {
  navigator.serviceWorker.register('sw.js').then(() => navigator.serviceWorker.ready).then(() => {
    $('offline').textContent = 'オフライン準備完了。同じブラウザーでこの得点表を開き直せます。';
  }).catch(() => {});
}
