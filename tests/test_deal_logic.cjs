const assert = require('node:assert/strict');
const utils = require('../gameguide/deal-utils.js');

const deals = [
  { id: 'spire-1', name: 'Slay the Spire', releaseDate: '2019 年 1 月 23 日', reviewCount: 500000, reviewPercent: 98, discount: 75 },
  { id: 'spire-2', name: 'Slay the Spire 2', releaseDate: '2025 年 3 月 1 日', reviewCount: 1000, reviewPercent: 80, discount: 20 },
  { id: 'bf-1', name: 'Battlefield 1', releaseDate: '2016 年 10 月 21 日' },
  { id: 'bf-2042', name: 'Battlefield 2042', releaseDate: '2021 年 11 月 19 日' },
];

const recommended = utils.sortDeals(deals, 'recommend').map(deal => deal.id);
assert.ok(recommended.indexOf('spire-2') < recommended.indexOf('spire-1'), '续作应在同系列旧作前展示');
assert.notEqual(utils.getDealSeriesKey('Battlefield 1'), utils.getDealSeriesKey('Battlefield 2042'), '四位年份不应被误判为续作编号');

const categorized = utils.getDealCategories({ tags: ['动作角色扮演', '合作', 'Roguelite'] });
for (const category of ['多人', '动作', '角色扮演', '肉鸽']) assert.ok(categorized.includes(category), `应识别分类: ${category}`);
assert.ok(utils.filterDeals([
  { id: 'a', discount: 80, tags: ['动作', '单人'] },
  { id: 'b', discount: 40, tags: ['多人'] },
], { historyLowOnly: true, category: '动作' }).every(deal => deal.id === 'a'), '分类和史低筛选应同时生效');

assert.deepEqual(
  utils.getDealImages({ img: 'cover', fallbackImg: 'cover', screenshots: ['cover', 'shot-1', 'shot-2'] }),
  ['cover', 'shot-1', 'shot-2'],
  '图片候选应去重并保持稳定顺序'
);

console.log('deal logic tests passed');
