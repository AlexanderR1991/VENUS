'use strict';

const $ = id => document.getElementById(id);
const de = document.documentElement.lang === 'de';
const syncLanguage = () => { document.querySelector('.lang').hash = location.hash; };
syncLanguage();
window.addEventListener('hashchange', syncLanguage);

function normalise(text) {
  return text.toLowerCase().normalize('NFD').replace(/\p{M}/gu,'').replaceAll('ß', 'ss');
}

function node(tag, label, style) {
  const element = document.createElement(tag);
  if (label) element.textContent = label;
  if (style) element.className = style;
  return element;
}

function entry(row) {
  const item = node('article');
  const body = node('div');
  body.append(node('small', row.date), node('p', row.description));
  for (const [label, url] of row.links) {
    const link = node('a', label + ' ↗︎');
    link.href = url;
    body.append(link);
  }
  item.append(node('span', '#' + row.id, 'number'), body);
  return item;
}

function catalogue(rows) {
  const query = $('query'), field = $('field'), list = $('entries');
  const records = rows.reverse().map(row => ({
    row,
    text: normalise([row.chapter, row.date, row.description, ...row.links.flat()].join(' '))
  }));
  let matches, shown;
  function showNext() {
    const end = Math.min(shown + 8, matches.length);
    for (; shown < end; shown++) list.append(entry(matches[shown].row));
    $('next').hidden = end === matches.length;
    $('hits').textContent = de ? 'Angezeigt · ' + shown + ' von ' + matches.length : 'Showing ' + shown + ' of ' + matches.length;
    if (!matches.length) {
      const empty = node('p', de ? 'Keine Treffer. Versuche ein anderes Stichwort.' : 'No results. Try a German keyword or a year.');
      empty.lang = document.documentElement.lang;
      list.append(empty);
    }
  }
  function search() {
    const term = normalise(query.value.trim());
    const words = term.split(/\s+/);
    const number = /^#?([0-9]{1,3})$/.exec(term);
    matches = records.filter(({row,text}) =>
      (!field.value || field.value === row.field) &&
      (number ? row.id === Number(number[1]) : words.every(word => text.includes(word)))
    );
    list.replaceChildren();
    shown = 0;
    showNext();
  }
  $('next').addEventListener('click', () => {
    const start = shown;
    showNext();
    list.children[start].querySelector('a').focus();
  });
  $('reset').addEventListener('click', () => {
    query.value = field.value = '';
    search();
    query.focus();
  });
  query.addEventListener('input', search);
  field.addEventListener('change', search);
  search();
  $('finder').hidden = false;
  $('fallback').hidden = true;
}

fetch('media/jelitto.json')
  .then(response => {
    if (!response.ok) throw new Error('Catalogue ' + response.status);
    return response.json();
  })
  .then(catalogue)
  .catch(() => {
    $('fallback').textContent = de ? 'Die Suche ist gerade nicht verfügbar. Oben findest du beide Verzeichnisse.' : 'Search is unavailable. Both guides are linked above.';
  });
