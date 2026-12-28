(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.DealUtils = factory();
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  var CATEGORY_DEFINITIONS = [
    { id: '多人', label: '多人', matches: ['多人', 'multi-player', 'multiplayer', 'co-op', 'coop', '合作', 'online co-op', 'local co-op', 'pvp', '玩家对战', 'mmo', '大型多人'] },
    { id: '单人', label: '单人', matches: ['单人', 'single-player', 'single player'] },
    { id: '动作', label: '动作', matches: ['动作', 'action'] },
    { id: '角色扮演', label: '角色扮演', matches: ['角色扮演', 'rpg', 'role-playing', 'role playing'] },
    { id: '肉鸽', label: '肉鸽', matches: ['肉鸽', 'roguelike', 'rogue-like', 'roguelite', 'rogue-lite'] },
    { id: '冒险', label: '冒险', matches: ['冒险', 'adventure'] },
    { id: '策略', label: '策略', matches: ['策略', 'strategy'] },
    { id: '模拟', label: '模拟', matches: ['模拟', 'simulation', 'simulator'] },
    { id: '射击', label: '射击', matches: ['射击', 'shooter', 'first-person shooter', 'third-person shooter'] },
    { id: '恐怖', label: '恐怖', matches: ['恐怖', 'horror'] },
    { id: '生存', label: '生存', matches: ['生存', 'survival'] },
    { id: '独立', label: '独立', matches: ['独立', 'indie'] }
  ];

  var EDITION_WORDS = /(?:complete|definitive|deluxe|goty|game of the year|remastered|remake|director'?s cut|final cut|ultimate|anniversary|edition|版本|重制版|终极版|年度版|豪华版|完全版|合集|bundle|soundtrack|dlc)/gi;
  var TRAILING_NUMBER = /(?:^|[\s:：()\[\]{}\-–—])([1-9]|[ivx]{1,5})(?:[\s:：()\[\]{}\-–—]|$)/i;

  function text(value) {
    return String(value == null ? '' : value)
      .normalize ? String(value == null ? '' : value).normalize('NFKC').toLowerCase().trim() : String(value == null ? '' : value).toLowerCase().trim();
  }

  function number(value, fallback) {
    var parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : (fallback == null ? 0 : fallback);
  }

  function romanToNumber(value) {
    var input = String(value || '').toUpperCase();
    if (!/^[IVX]+$/.test(input)) return 0;
    var values = { I: 1, V: 5, X: 10 };
    var result = 0;
    for (var i = 0; i < input.length; i += 1) {
      var current = values[input[i]] || 0;
      var next = values[input[i + 1]] || 0;
      result += current < next ? -current : current;
    }
    return result;
  }

  function getSequelNumber(name) {
    var normalized = text(name).replace(EDITION_WORDS, ' ').replace(/\s+/g, ' ').trim();
    var matches = normalized.match(/(?:^|[\s:：()\[\]{}\-–—])([1-9]|[ivx]{1,5})(?:\s*)$/i);
    if (!matches) return 0;
    var token = matches[1];
    if (/^\d$/.test(token)) return Number(token);
    return romanToNumber(token);
  }

  function getDealSeriesKey(dealOrName) {
    var name = typeof dealOrName === 'string' ? dealOrName : (dealOrName && dealOrName.name);
    var normalized = text(name)
      .replace(/[™®©]/g, '')
      .replace(EDITION_WORDS, ' ')
      .replace(/\s+/g, ' ')
      .trim();
    // Four-digit values are usually years or product numbers, not sequel numbers.
    normalized = normalized.replace(/(?:^|[\s:：()\[\]{}\-–—])(?:[1-9]|[ivx]{1,5})(?:\s*)$/i, '').trim();
    return normalized.replace(/[\s:：\-–—]+$/g, '').trim();
  }

  function parseReleaseDate(value) {
    if (!value) return 0;
    var raw = String(value).trim();
    var cn = raw.match(/(\d{4})\s*年(?:\s*(\d{1,2})\s*月)?(?:\s*(\d{1,2})\s*日)?/);
    if (cn) {
      return Date.UTC(Number(cn[1]), Number(cn[2] || 1) - 1, Number(cn[3] || 1));
    }
    var parsed = Date.parse(raw);
    return Number.isFinite(parsed) ? parsed : 0;
  }

  function getDealCategories(deal) {
    var source = [];
    ['deal_categories', 'categories', 'genres', 'tags'].forEach(function (key) {
      var value = deal && deal[key];
      if (Array.isArray(value)) source = source.concat(value);
      else if (value) source.push(value);
    });
    var joined = source.map(text).filter(Boolean).join(' | ');
    return CATEGORY_DEFINITIONS.filter(function (definition) {
      return definition.matches.some(function (match) {
        return joined.indexOf(text(match)) >= 0;
      });
    }).map(function (definition) { return definition.id; });
  }

  function getDealImages(deal, max) {
    var list = [];
    var candidates = [deal && deal.img, deal && deal.fallbackImg]
      .concat(deal && Array.isArray(deal.screenshots) ? deal.screenshots : []);
    candidates.forEach(function (url) {
      var value = String(url || '').trim();
      if (value && list.indexOf(value) < 0) list.push(value);
    });
    return list.slice(0, max || 5);
  }

  function getPrice(deal) {
    return number(deal && (deal.finalPrice != null ? deal.finalPrice : deal.final_price), 999999);
  }

  function recommendationScore(deal) {
    var reviews = Math.max(0, number(deal && deal.reviewCount));
    var rating = Math.max(0, Math.min(100, number(deal && deal.reviewPercent, 80)));
    var discount = Math.max(0, Math.min(100, number(deal && deal.discount)));
    var release = parseReleaseDate(deal && deal.releaseDate);
    var currentYear = new Date().getUTCFullYear();
    var releaseYear = release ? new Date(release).getUTCFullYear() : 0;
    var recency = releaseYear ? Math.max(0, Math.min(1, (releaseYear - (currentYear - 12)) / 12)) : 0.35;
    return Math.log10(reviews + 1) * 24 + rating * 0.22 + discount * 0.16 + recency * 8;
  }

  function compareRecommendedDeals(a, b) {
    var seriesA = getDealSeriesKey(a);
    var seriesB = getDealSeriesKey(b);
    if (seriesA && seriesA === seriesB) {
      var releaseA = parseReleaseDate(a && a.releaseDate);
      var releaseB = parseReleaseDate(b && b.releaseDate);
      if (releaseA !== releaseB) return releaseB - releaseA;
      var sequelA = getSequelNumber(a && a.name);
      var sequelB = getSequelNumber(b && b.name);
      if (sequelA !== sequelB) return sequelB - sequelA;
    }
    var scoreDiff = recommendationScore(b) - recommendationScore(a);
    if (Math.abs(scoreDiff) > 0.0001) return scoreDiff;
    var releaseDiff = parseReleaseDate(b && b.releaseDate) - parseReleaseDate(a && a.releaseDate);
    if (releaseDiff) return releaseDiff;
    var rankA = number(a && a.globalRank, 999999);
    var rankB = number(b && b.globalRank, 999999);
    if (rankA !== rankB) return rankA - rankB;
    return String(a && a.name || '').localeCompare(String(b && b.name || ''), 'zh-CN');
  }

  function sortDeals(list, sortType) {
    var result = Array.isArray(list) ? list.slice() : [];
    if (sortType === 'discount-desc') return result.sort(function (a, b) { return number(b.discount) - number(a.discount) || compareRecommendedDeals(a, b); });
    if (sortType === 'discount-asc') return result.sort(function (a, b) { return number(a.discount) - number(b.discount) || compareRecommendedDeals(a, b); });
    if (sortType === 'price-asc') return result.sort(function (a, b) { return getPrice(a) - getPrice(b) || compareRecommendedDeals(a, b); });
    if (sortType === 'price-desc') return result.sort(function (a, b) { return getPrice(b) - getPrice(a) || compareRecommendedDeals(a, b); });
    return result.sort(compareRecommendedDeals);
  }

  function filterDeals(list, options) {
    var opts = options || {};
    return (Array.isArray(list) ? list : []).filter(function (deal) {
      if (opts.historyLowOnly && number(deal.discount) < 75) return false;
      if (opts.category && opts.category !== 'all' && getDealCategories(deal).indexOf(opts.category) < 0) return false;
      return true;
    });
  }

  return {
    CATEGORY_DEFINITIONS: CATEGORY_DEFINITIONS,
    getSequelNumber: getSequelNumber,
    getDealSeriesKey: getDealSeriesKey,
    parseReleaseDate: parseReleaseDate,
    getDealCategories: getDealCategories,
    getDealImages: getDealImages,
    recommendationScore: recommendationScore,
    compareRecommendedDeals: compareRecommendedDeals,
    sortDeals: sortDeals,
    filterDeals: filterDeals
  };
});
