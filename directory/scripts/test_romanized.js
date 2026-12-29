// Run with node directory/scripts/test_romanized.js. Only the test needs Node.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');

// Exercise the directory's actual input handler with a card and a phone row.
const field = { value: '', addEventListener(event, fn) { this[event] = fn; } };
const elements = { q: field, live: { ...field }, prov: { ...field }, count: {}, empty: {} };
function office(name) {
  return {
    textContent: name,
    getAttribute() { return ''; },
    querySelector(selector) { return selector === 'h4, th a' ? this : null; },
    querySelectorAll() { return []; }
  };
}
const names = ['गृह मन्त्रालय', 'यातायात व्यवस्था विभाग', 'राष्‍ट्रिय परिचयपत्र',
  'गाेकर्णेश्वर नगरपालिका', 'दोर्दी गाउँपालिका', 'जिल्ला प्रशासन कार्यालय, लमजुङ', 'नेपाल विद्युत प्राधिकरण'];
const cards = names.map(office), rows = names.map(office);
const document = {
  documentElement: { classList: { add() {} } },
  getElementById(id) { return elements[id]; },
  querySelectorAll(s) { return ({ '#cards .card': cards, '#phones tbody tr': rows })[s] || []; },
  querySelector() { return null; },
  addEventListener() {}
};
vm.runInNewContext(fs.readFileSync(path.join(__dirname, '../directory.js'), 'utf8'), {
  document, clearTimeout() {}, setTimeout(fn) { fn(); }
});

function check(query, expected) {
  field.value = query;
  field.input();
  for (const view of [cards, rows]) {
    const hits = view.filter(el => !el.hidden).map(el => el.textContent);
    assert.deepEqual(hits, expected, query);
  }
}
check('Griha mantralay', [names[0]]);
check('गृह mantralaya', [names[0]]);
check('yatayat byabastha bibhag', [names[1]]);
check('rashtriya parichaya patra', [names[2]]);
check('gokarneshwor nagar palika', [names[3]]);
check('dordi gaunpalika', [names[4]]);
check('jilla prashasan karyalaya lamjung', [names[5]]);
check('nepal bidhyut pradhikaran', [names[6]]);
check('dordi nagarpalika', []);
check('griha unknown', []);
check('गृह', [names[0]]);
check('', names);
