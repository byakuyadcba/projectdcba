const assert = require('node:assert/strict');
const {score} = require('../rules.js');

for (let roll = 0; roll < 6 ** 5; roll++) {
  const dice = Array.from({length:5}, (_,i) => Math.floor(roll / 6 ** i) % 6 + 1);
  const sorted = [...dice].sort();
  const faces = sorted.filter(n => n === 1).length;
  const total = dice.reduce((a,b) => a+b,0);
  const groups = [...new Set(sorted)].map(n => sorted.filter(v => v === n).length).sort().join('');
  const unique = [...new Set(sorted)];
  const run = len => unique.some(start => Array.from({length:len}, (_,i) => start+i).every(n => unique.includes(n)));
  assert.deepEqual(score(dice), [
    10 * faces, ...[2,3,4,5,6].map(n => dice.reduce((s,v) => s + (v === n ? v : 0),0) * (faces === 1 ? 2 : 1)),
    total, groups === '23' ? total : 0, ['14','5'].includes(groups) ? total : 0,
    run(4) ? 20 : 0, run(5) ? 40 : 0, groups === '5' ? (faces === 5 ? 100 : 50) : 0
  ]);
}
const examples = [
  [[6,6,6,6,1], {5:48,6:25,8:25}],
  [[6,6,6,1,1], {0:20,5:18,7:20}],
  [[1,2,3,4,5], {6:15,9:20,10:40}],
  [[1,1,1,1,1], {0:50,6:5,7:0,8:5,11:100}],
  [[1,1,2,3,4], {9:20}]
];
for (const [dice, expected] of examples) for (const [i,v] of Object.entries(expected)) assert.equal(score(dice)[i],v);
for (const bad of [[],[1,2,3,4],[1,2,3,4,5,6],[0,2,3,4,5],[1,2,3,4,7]]) assert.throws(() => score(bad));
console.log('Verified 7,776 rolls × 12 categories, all supplied examples, and invalid rolls.');
