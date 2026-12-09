// Shared by the scorekeeper, guide, and printed sheets.
const Yacht = (() => {
  const names = ['ゆっくり集合', '２', '３', '４', '５', '６', 'チョイス', 'フルハウス', 'フォーダイス', '小ストレート', '大ストレート', 'ヨット'];
  const bonus = '２〜６の欄：ゆっくりがちょうど１体なら、その数字の合計が２倍！ ２体以上はケンカで応援なし。';
  const cheer = '２〜６の欄に得点をつけるときは、ゆっくり（１の目）に注目。ちょうど１体残せたら、ゆっくりの応援パワーで、その欄の数字の合計が２倍！';
  const conditions = [
    'ゆっくり１体につき10点。最大50点。',
    ...names.slice(1, 6).map(n => n + 'の目の合計。応援の対象。'),
    '条件なし。５個の合計。',
    '同じ目３個＋別の目２個で、５個の合計。同じ目５個は不成立。',
    '同じ目４個以上で、５個の合計。',
    '４個以上の連番で20点。ほかの目が重なってもよい。',
    '５個の連番で40点。',
    '同じ目５個で50点。ゆっくりが５体そろえば100点。'
  ];
  const steps = [
    'サイコロ５個を全員で共用します。自分の手番の初めに、５個すべてを振ります。',
    '好きな目を残し、残りを最大２回振り直せます。途中でやめても、一度残した目を次の振り直しで振ってもかまいません。',
    '最後の出目で、自分の空いている１欄だけに記録します。条件を満たさない欄も０点で使えます。記録したら次の人の手番です。',
    '全員が12欄を使ったら終了。合計点が最も高い人が優勝、同点は同順位・同時優勝です。１人なら合計点に挑戦しましょう。'
  ];
  const face = 'どのキャラの顔も「１」。好きな数字には変えられません。５個の合計でも顔は１点です。';
  const fight = 'でも、２体以上残してしまうと、ゆっくり同士でケンカが始まり、応援ボーナスはなくなります。０体のときも応援はお休み。どちらも、その欄の数字の合計をそのまま記録します。';
  const timing = '応援もケンカも、得点を記録するときの出目だけで決まります。次の手番には持ち越しません。';
  const examples = [
    ['６・６・６・６・ゆ', '「６」は48点。チョイスとフォーダイスは各25点。'],
    ['６・６・６・ゆ・ゆ', '「６」は18点。フルハウスとゆっくり集合は各20点。'],
    ['ゆ・２・３・４・５', '小ストレート20点、大ストレート40点、チョイス15点。選べるのは１欄だけ。'],
    ['ゆ・ゆ・ゆ・ゆ・ゆ', '集合50点、ヨット100点。チョイスとフォーダイスは各５点。フルハウスは不成立。'],
    ['ゆ・ゆ・２・３・４', '１〜４の連番があるので、小ストレート20点。']
  ];
  function score(dice) {
    if (dice.length !== 5 || !dice.every(n => Number.isInteger(n) && n >= 1 && n <= 6)) throw Error('出目は１〜６を５個指定してください');
    const count = Array(7).fill(0);
    for (const die of dice) count[die]++;
    const total = dice.reduce((a, b) => a + b);
    const groups = Math.max(...count);
    const unique = [1,2,3,4,5,6].filter(n => count[n]).join('');
    const straight4 = ['1234','2345','3456'].some(s => unique.includes(s));
    const straight5 = ['12345','23456'].includes(unique);
    return [count[1] * 10, ...[2,3,4,5,6].map(n => count[n] * n * (count[1] === 1 ? 2 : 1)),
      total, count.includes(3) && count.includes(2) ? total : 0, groups >= 4 ? total : 0,
      straight4 ? 20 : 0, straight5 ? 40 : 0, groups === 5 ? (count[1] === 5 ? 100 : 50) : 0];
  }
  // Enumerate the 252 unordered rolls once to validate manual entries.
  const allowed = names.map(() => new Set([0]));
  function collect(dice, start) {
    if (dice.length === 5) {
      score(dice).forEach((v, i) => allowed[i].add(v));
      return;
    }
    for (let n = start; n <= 6; n++) collect([...dice, n], n);
  }
  collect([], 1);
  return {names, conditions, bonus, cheer, fight, timing, face, steps, examples, score, allowed};
})();
if (typeof module === 'object') module.exports = Yacht;
