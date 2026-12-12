// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Davmunrey and the Anti-Slop Index contributors
// Mirrors scorer/slop_score.py. Run scripts/check_web_rules.py after changes.

function score(text, domain, bundle) {
  // Offsets are UTF-16 indices in the normalized draft for setSelectionRange.
  text = text.normalize('NFC');
  const {unit, rules} = bundle[domain];
  const blank = match => match.replace(/[^\n]/gu, ' ');
  const raw = text.replace(/slop-ignore-start.*?slop-ignore-end/gs, blank);
  const prose = raw
    .replace(/^---\n.*?\n---\n/s, blank)
    .replace(/^(\x60{3}|~~~).*?^\1[^\n]*$/gms, blank)
    .replace(/<!--.*?-->/gs, blank)
    .replace(/\x60[^\x60\n]+\x60/g, blank)
    .replace(/https?:\/\/[^\p{White_Space}\x1c-\x1f]+/gu, blank)
    .replace(/[’‘]/g, "'").replace(/[“”]/g, '"');

  function countWords() {
    // The CLI counts each CJK or Thai character separately.
    const chars = /[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\u0e01-\u0e30\u0e32\u0e33\u0e3f-\u0e46\u0e4f-\u0e5b]/g;
    const words = /[\p{L}\p{N}]+(?:['’-][\p{L}\p{N}]+)*/gu;
    const clean = prose.replace(/(?=[\u0300-\uffff])\p{M}/gu, '');
    return (clean.match(chars) || []).length + (clean.replace(chars, ' ').match(words) || []).length;
  }

  function countLines() {
    return raw.split(/[\n\r\v\f\x1c-\x1e\x85\u2028\u2029]/)
      .filter(line => /[^\p{White_Space}\x1c-\x1f]/u.test(line)).length;
  }

  // Like Python's round, round exact halfway values to the nearest even digit.
  function round(value, digits) {
    const up = Number(value.toFixed(digits));
    if ((value * 2 ** (digits + 1)) % 2 === 1 && Math.round(up * 10 ** digits) % 2 === 1) {
      return (Math.round(up * 10 ** digits) - 1) / 10 ** digits;
    }
    return up;
  }

  function viewInfo(value) {
    // Python treats dotted and dotless I alike under IGNORECASE. Keep the
    // original text for excerpts and rules that distinguish case.
    const folded = value.replace(/[İı]/g, 'i');
    if (value.length === text.length) return {value, folded, offset: i => i};
    // Blanking a supplementary character (e.g. emoji in a Markdown comment)
    // replaces two UTF-16 code units with one space. Recover original offsets.
    const offsets = [0];
    let original = 0, index = 0;
    for (const char of value) {
      original += text.codePointAt(original) > 0xffff ? 2 : 1;
      index += char.length;
      offsets[index] = original;
    }
    return {value, folded, offset: i => offsets[i]};
  }
  const views = {raw: viewInfo(raw), prose: viewInfo(prose)};

  function matches(rule) {
    const scope = rule.scope || (unit === 'words' ? 'prose' : 'raw');
    const {value, folded, offset} = views[scope];
    const view = rule.flags.includes('i') ? folded : value;
    const excluded = rule.ignore ? view.matchAll(new RegExp(rule.ignore, rule.flags)) : null;
    let skip = excluded?.next().value;
    let hits = 0;
    const examples = [];
    for (const match of view.matchAll(new RegExp(rule.regex, rule.flags))) {
      const start = match.index;
      while (skip && start >= skip.index + skip[0].length) skip = excluded.next().value;
      if (skip && start >= skip.index) continue;
      hits++;
      if (hits <= 20) {
        const end = start + match[0].length;
        // The shipping rule can match a live credential. Keep only the offsets.
        const sample = rule.id === 'P003' ? '[redacted]' : value.slice(start, end)
          .split(/[\p{White_Space}\x1c-\x1f]+/u).filter(Boolean).join(' ');
        examples.push({
          line: value.slice(0, start).split('\n').length,
          text: Array.from(sample).slice(0, 70).join(''),
          start: offset(start), end: offset(end),
        });
      }
    }
    return {id: rule.id, title: rule.title, hits, examples};
  }

  const size = unit === 'words' ? countWords() : countLines();
  const units = Math.max(0.2, size / (unit === 'words' ? 1000 : 100));
  let total = 0;
  const findings = [], notices = [];
  for (const rule of rules) {
    const result = matches(rule);
    if (!result.hits) continue;
    if (rule.scored === false) {
      notices.push(result);
      continue;
    }
    const counted = Math.max(0, result.hits - (rule.allowance || 0) * units);
    const weighted = counted * (rule.weight ?? 1);
    total += weighted;
    findings.push({...result, weighted: round(weighted, 2)});
  }
  findings.sort((a, b) => b.weighted - a.weighted || a.id.localeCompare(b.id, 'en'));
  return {domain, unit, size, changed_only: false, score: round(total / units, 1),
          weighted_hits: round(total, 2), findings, notices};
}
