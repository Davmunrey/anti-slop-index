// SPDX-License-Identifier: Apache-2.0
(() => {
  const get = id => document.getElementById(id);
  const {variants} = JSON.parse(get('booking-data').textContent);
  const original = variants[0], base = variants[3];
  const condition = get('condition'), seats = new Map();
  const names = ['Free', 'Held', 'Sold', 'Sold + held'];
  const status = code => code === 409 ? '409 Conflict' : '201 Created';
  let selected = 'C4', compareBase = false;
  const proposal = () => variants[condition.selectedIndex];
  const review = () => proposal().cases.filter(row => row.rule);
  function showTests(enabled) {
    get('lab-terminal').hidden = enabled;
    get('lab-tests').hidden = !enabled;
    get('show-terminal').setAttribute('aria-pressed',String(!enabled));
    get('show-cases').setAttribute('aria-pressed',String(enabled));
  }
  function drawTests() {
    const body = get('lab-tests').tBodies[0];
    body.replaceChildren();
    for (const [index, result] of proposal().cases.entries()) {
      const row = body.insertRow();
      const label = document.createElement('th');
      label.scope = 'row';
      label.textContent = names[index];
      row.append(label);
      for (const value of [result.expected,result.actual,result.rule ? 'Fail' : 'Pass']) {
        row.insertCell().textContent = value;
      }
      row.className = result.rule ? 'fail' : 'pass';
    }
    get('case-count').textContent = (4-review().length)+'/4';
  }
  function render() {
    const active = compareBase ? base : proposal();
    const fixed = proposal() === base;
    get('base-view').setAttribute('aria-pressed',String(compareBase));
    get('change-view').setAttribute('aria-pressed',String(!compareBase));
    get('apply-rule').textContent = fixed ? 'Undo fix' : 'Apply fix';
    get('playground').classList.toggle('is-fixed',fixed);
    get('playground').querySelector('.added i').textContent = fixed ? '2' : '+';
    const chosen = seats.get(selected).kind;
    const result = active.cases[chosen];
    let open = 0, risks = 0, proposedRisks = 0;
    for (const [id, {button,kind}] of seats) {
      const row = active.cases[kind];
      button.tabIndex = id === selected ? 0 : -1;
      button.className = row.rule ? 'conflict' : row.actual === 409 ? 'blocked' : '';
      button.setAttribute('aria-pressed',String(id === selected));
      button.setAttribute('aria-label',id+' · '+names[kind]+' · '+status(row.actual));
      if (row.actual === 201) open++;
      if (row.rule) risks++;
      if (proposal().cases[kind].rule) proposedRisks++;
    }
    // Keep the summary about the proposal even when previewing the base.
    const risk = get('proposal-risk');
    const summary = fixed ? '' : 'The change puts '+proposedRisks+' seats at risk.';
    if (risk.textContent !== summary) risk.textContent = summary;
    get('open-count').textContent = open+' available';
    const note = get('seat-result');
    note.parentElement.classList.toggle('at-risk',Boolean(result.rule));
    note.textContent = selected+' · '+(result.rule ? 'Double booking risk' :
      result.actual === 409 ? 'Booking blocked' : 'Available to book');
    const why = ['The seat is free.', 'Another customer is holding it.', 'Someone already bought it.'][chosen];
    get('seat-info').textContent = why+' '+(risks ? risks+' seats incorrectly available.' : 'No conflicting seats.');
    get('request').textContent = 'POST /reservations/'+selected+'  ·  '+(compareBase ? 'base' : 'change');
    const response = get('response');
    response.textContent = status(result.actual)+'  ·  expected '+result.expected;
    response.className = result.rule ? 'fail' : 'pass';
    const issue = review()[0];
    get('diagnostic').textContent = !compareBase && issue ? 'Checks · '+issue.rule+' · booking.py:'+issue.line :
      'All four checks passed';
    drawTests();
  }
  function change(index) {
    condition.selectedIndex = index;
    compareBase = false;
    render();
  }
  for (const variant of variants) condition.add(new Option(variant.condition));
  // 0 = free, 1 = held for checkout, 2 = sold. No seat has two owners.
  const layout = ['00220020','20100102','02011000','20000220'];
  const moves = new Map([['ArrowLeft',[0,-1]], ['ArrowRight',[0,1]], ['ArrowUp',[-1,0]], ['ArrowDown',[1,0]]]);
  for (const [r, row] of layout.entries()) {
    for (const [c, kind] of [...row].entries()) {
      const id = 'ABCD'[r]+(c+1);
      const button = document.createElement('button');
      button.type = 'button';
      button.textContent = id;
      button.onclick = () => {
        selected = id;
        showTests(false);
        render();
      };
      button.onkeydown = event => {
        if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey || !moves.has(event.key)) return;
        event.preventDefault();
        const [dy,dx] = moves.get(event.key);
        const next = seats.get('ABCD'[r+dy]+(c+dx+1));
        if (next) {
          next.button.click();
          next.button.focus();
        }
      };
      seats.set(id,{button,kind:Number(kind)});
      get('seats').append(button);
    }
  }
  get('apply-rule').onclick = () => change(proposal() === base ? 0 : 3);
  condition.onchange = () => change(condition.selectedIndex);
  get('base-view').onclick = () => { compareBase = true; showTests(false); render(); };
  get('change-view').onclick = () => { compareBase = false; render(); };
  get('show-terminal').onclick = () => showTests(false);
  get('show-cases').onclick = check;
  function check() { compareBase = false; render(); showTests(true); }
  get('run-check').onclick = check;
  get('lab-form').onsubmit = event => {
    event.preventDefault();
    const input = get('lab-input');
    const command = input.value.toLowerCase().trim();
    input.value = '';
    if (command === 'check') {
      check();
      get('show-cases').focus();
    } else if (command === 'fix') change(3);
    else if (command === 'reset') { selected = 'C4'; change(0); }
    else if (/^seat [a-d][1-8]$/.test(command)) {
      selected = command.slice(-2).toUpperCase();
      render();
    } else {
      get('diagnostic').textContent = 'Try seat A1, check, fix or reset.';
    }
  };
  const pair = {version:1,example:{file:'booking.py',function:'reserve',args:[false,true],expected:409},
    original:original.source, corrected:base.source};
  get('download-booking').href = URL.createObjectURL(new Blob([JSON.stringify(pair,null,2)+'\n'],{type:'application/json'}));
  render();
  showTests(false);
  get('playground').hidden = false;
})();
