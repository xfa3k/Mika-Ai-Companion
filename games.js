// Games you can play with Mika. All of it runs on this laptop.
const post = (url, body) => fetch(url, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)});

// ---------- chess rules (white = capital letters) ----------
const side = p => p === '.' ? '' : p === p.toUpperCase() ? 'w' : 'b';
const other = c => c === 'w' ? 'b' : 'w';
const newChess = () => ({b: [...('rnbqkbnr' + 'pppppppp' + '.'.repeat(32) + 'PPPPPPPP' + 'RNBQKBNR')],
  turn: 'w', castle: 'KQkq', ep: -1});
const KNIGHT = [[1,2],[2,1],[2,-1],[1,-2],[-1,-2],[-2,-1],[-2,1],[-1,2]];
const STRAIGHT = [[1,0],[-1,0],[0,1],[0,-1]], DIAGONAL = [[1,1],[1,-1],[-1,1],[-1,-1]];
const at = (r, c) => r >= 0 && r < 8 && c >= 0 && c < 8 ? r * 8 + c : -1;

function attacked(b, sq, by) {
  const r = sq >> 3, c = sq % 8, is = (i, kinds) => i >= 0 && side(b[i]) === by && kinds.includes(b[i].toLowerCase());
  const back = by === 'w' ? 1 : -1;
  if (is(at(r + back, c - 1), 'p') || is(at(r + back, c + 1), 'p')) return true;
  if (KNIGHT.some(([y, x]) => is(at(r + y, c + x), 'n'))) return true;
  if ([...STRAIGHT, ...DIAGONAL].some(([y, x]) => is(at(r + y, c + x), 'k'))) return true;
  for (const [dirs, kinds] of [[STRAIGHT, 'rq'], [DIAGONAL, 'bq']])
    for (const [y, x] of dirs)
      for (let n = 1; ; n++) {
        const i = at(r + y * n, c + x * n);
        if (i < 0) break;
        if (b[i] !== '.') { if (is(i, kinds)) return true; break; }
      }
  return false;
}
const inCheck = (s, col) => attacked(s.b, s.b.indexOf(col === 'w' ? 'K' : 'k'), other(col));

function pseudo(s) {
  const list = [], b = s.b, me = s.turn;
  b.forEach((p, from) => {
    if (side(p) !== me) return;
    const r = from >> 3, c = from % 8, k = p.toLowerCase();
    const add = (to, extra) => list.push({from, to, ...extra});
    if (k === 'p') {
      const d = me === 'w' ? -1 : 1, one = at(r + d, c);
      if (one >= 0 && b[one] === '.') {
        add(one);
        const two = at(r + 2 * d, c);
        if (r === (me === 'w' ? 6 : 1) && b[two] === '.') add(two, {double: one});
      }
      for (const x of [-1, 1]) {
        const i = at(r + d, c + x);
        if (i >= 0 && side(b[i]) === other(me)) add(i);
        else if (i >= 0 && i === s.ep) add(i, {passant: at(r, c + x)});
      }
    } else if (k === 'n' || k === 'k') {
      for (const [y, x] of k === 'n' ? KNIGHT : [...STRAIGHT, ...DIAGONAL]) {
        const i = at(r + y, c + x);
        if (i >= 0 && side(b[i]) !== me) add(i);
      }
    } else {
      const dirs = k === 'r' ? STRAIGHT : k === 'b' ? DIAGONAL : [...STRAIGHT, ...DIAGONAL];
      for (const [y, x] of dirs)
        for (let n = 1; ; n++) {
          const i = at(r + y * n, c + x * n);
          if (i < 0 || side(b[i]) === me) break;
          add(i);
          if (b[i] !== '.') break;
        }
    }
  });
  const home = me === 'w' ? 60 : 4, enemy = other(me);
  const [short, long, rook] = me === 'w' ? ['K', 'Q', 'R'] : ['k', 'q', 'r'];
  const safe = (...sq) => sq.every(i => !attacked(b, i, enemy));
  if (s.castle.includes(short) && b[home + 3] === rook && b[home + 1] === '.' && b[home + 2] === '.' && safe(home, home + 1, home + 2))
    list.push({from: home, to: home + 2, rook: [home + 3, home + 1]});
  if (s.castle.includes(long) && b[home - 4] === rook && b[home - 1] === '.' && b[home - 2] === '.' && b[home - 3] === '.' && safe(home, home - 1, home - 2))
    list.push({from: home, to: home - 2, rook: [home - 4, home - 1]});
  return list;
}

function play(s, m) {
  const b = [...s.b];
  let p = b[m.from];
  if (p.toLowerCase() === 'p' && (m.to < 8 || m.to > 55)) p = s.turn === 'w' ? 'Q' : 'q';
  b[m.to] = p; b[m.from] = '.';
  if (m.passant !== undefined) b[m.passant] = '.';
  if (m.rook) { b[m.rook[1]] = b[m.rook[0]]; b[m.rook[0]] = '.'; }
  let castle = s.castle;
  for (const [sq, lost] of [[60, 'KQ'], [4, 'kq'], [63, 'K'], [56, 'Q'], [7, 'k'], [0, 'q']])
    if (m.from === sq || m.to === sq) for (const x of lost) castle = castle.replace(x, '');
  return {b, turn: other(s.turn), castle, ep: m.double ?? -1};
}
const legal = s => pseudo(s).filter(m => !inCheck(play(s, m), s.turn));

const WORTH = {p: 100, n: 320, b: 330, r: 500, q: 900, k: 0};
function score(s) {
  let v = 0;
  s.b.forEach((p, i) => {
    if (p === '.') return;
    const centre = 6 - Math.abs(3.5 - (i >> 3)) - Math.abs(3.5 - i % 8);
    v += (side(p) === s.turn ? 1 : -1) * (WORTH[p.toLowerCase()] + (p.toLowerCase() === 'k' ? 0 : centre * 4));
  });
  return v;
}
const OUT_OF_TIME = {};
let deadline = 0;
const taken = (s, m) => m.passant !== undefined ? 100 : s.b[m.to] === '.' ? 0 : WORTH[s.b[m.to].toLowerCase()] || 1;
const order = (s, moves, first) => moves.sort((a, b) => (same(b, first) - same(a, first))
  || (taken(s, b) * 10 - WORTH[s.b[b.from].toLowerCase()] * (taken(s, b) > 0))
  - (taken(s, a) * 10 - WORTH[s.b[a.from].toLowerCase()] * (taken(s, a) > 0)));
const same = (a, b) => !!b && a.from === b.from && a.to === b.to;

function quiet(s, low, high) {             // finish all captures before judging
  if (Date.now() > deadline) throw OUT_OF_TIME;
  const still = score(s);
  if (still >= high) return still;
  low = Math.max(low, still);
  for (const m of order(s, pseudo(s).filter(m => taken(s, m)))) {
    const next = play(s, m);
    if (inCheck(next, s.turn)) continue;
    low = Math.max(low, -quiet(next, -high, -low));
    if (low >= high) break;
  }
  return low;
}
function search(s, depth, low, high) {
  if (Date.now() > deadline) throw OUT_OF_TIME;
  const check = inCheck(s, s.turn);
  if (depth <= 0 && !check) return quiet(s, low, high);
  const moves = legal(s);
  if (!moves.length) return check ? -99999 - depth : 0;
  for (const m of order(s, moves)) {
    low = Math.max(low, -search(play(s, m), depth - 1, -high, -low));
    if (low >= high) break;
  }
  return low;
}
// looks one move deeper each round until the thinking time is over
function bestMove(s, ms = 3000) {
  const moves = legal(s);
  let best = moves[0];
  deadline = Date.now() + ms;
  try {
    for (let depth = 1; depth <= 20; depth++) {
      let found = best, top = -Infinity;
      for (const m of order(s, moves, best)) {
        const v = -search(play(s, m), depth - 1, -Infinity, -top);
        if (v > top) { top = v; found = m; best = depth > 1 ? found : best; }
      }
      best = found;
      if (top > 90000) break;              // checkmate found
    }
  } catch (e) { if (e !== OUT_OF_TIME) throw e; }
  return best;
}

// the thinking runs on the side, so Mika keeps moving
const inWorker = typeof document === 'undefined' && typeof self !== 'undefined';
if (inWorker) self.onmessage = e => self.postMessage(bestMove(e.data.s, e.data.ms));
function think(s, ms = 3000) {
  if (typeof Worker === 'undefined') return Promise.resolve(bestMove(s, ms));
  return new Promise(done => {
    const worker = new Worker('/games.js', {type: 'module'});
    worker.onmessage = e => { worker.terminate(); done(e.data); };
    worker.postMessage({s, ms});
  });
}

// ---------- the games window ----------
export function setupGames(say) {
  const panel = document.getElementById('games'), area = document.getElementById('board');
  const info = document.getElementById('info');
  let round = 0;                                       // stops an old game's late move
  const button = (text, press, style) => {
    const b = document.createElement('button');
    b.textContent = text; b.onclick = press; b.style.cssText = style || '';
    return b;
  };
  const grid = (cols, cells) => {
    const g = document.createElement('div');
    g.style.cssText = `display:grid;grid-template-columns:repeat(${cols},1fr)`;
    g.append(...cells); area.replaceChildren(g);
  };
  const finish = (words, line) => { info.textContent = words; say(line); };
  let hint = () => say('Start a new game first.');
  let timer = 0;
  const pick = list => list[Math.random() * list.length | 0];
  const load = () => { try { return JSON.parse(localStorage.getItem('chessRecord')) || []; } catch (e) { return []; } };
  const save = result => { try { localStorage.setItem('chessRecord', JSON.stringify([...load(), {result, day: new Date().toLocaleDateString()}])); } catch (e) {} };
  const record = () => {
    const all = load(), count = r => all.filter(g => g.result === r).length;
    const words = `You won ${count('win')}, lost ${count('loss')}, drew ${count('draw')}.`;
    info.textContent = words + all.slice(-5).map(g => ` | ${g.day}: ${g.result}`).join('');
    say(words);
  };
  function menu() {                                    // choose the clock first
    ++round; clearInterval(timer);
    info.textContent = 'How quick a match?';
    grid(3, [10, 5, 1].map(n => button(n + ' min', () => chess(n), 'padding:12px')));
  }

  function chess(minutes) {
    let s = newChess(), chosen = -1, busy = false, tip = null, ended = false, last = Date.now(), note = 'You are white.';
    const mine = ++round, left = {w: minutes * 60000, b: minutes * 60000};
    const clock = ms => `${Math.floor(Math.ceil(ms / 1000) / 60)}:${String(Math.ceil(ms / 1000) % 60).padStart(2, '0')}`;
    const show = words => { if (words) note = words; info.textContent = `Mika ${clock(left.b)}  |  You ${clock(left.w)}  |  ${note}`; };
    const end = (result, words, line) => { ended = busy = true; clearInterval(timer); save(result); show(words); say(line); };
    const tick = () => {
      if (ended || mine !== round) return;
      const now = Date.now();
      left[s.turn] = Math.max(0, left[s.turn] - (now - last)); last = now; show();
      if (left[s.turn]) return;
      if (s.turn === 'w') end('loss', 'Your time is up.', "Time's up! I win this one.");
      else end('win', 'My time is up. You win!', 'My clock ran out. You win!');
    };
    const SHAPE = {k: '♚', q: '♛', r: '♜', b: '♝', n: '♞', p: '♟'};
    const NAME = {k: 'king', q: 'queen', r: 'rook', b: 'bishop', n: 'knight', p: 'pawn'};
    const square = i => 'abcdefgh'[i % 8] + (8 - (i >> 3));
    const over = () => {
      if (legal(s).length) { if (inCheck(s, s.turn)) show('Check!'); return false; }
      if (!inCheck(s, s.turn)) end('draw', 'Draw.', 'Stalemate. Good fight, nobody wins.');
      else if (s.turn === 'b') end('win', 'Checkmate. You win!', 'Checkmate? You got me. Well played!');
      else end('loss', 'Checkmate. Mika wins!', 'Checkmate! I win. Rematch?');
      return true;
    };
    const draw = () => {
      const targets = chosen < 0 ? [] : legal(s).filter(m => m.from === chosen).map(m => m.to);
      grid(8, s.b.map((p, i) => {
        const dark = ((i >> 3) + i % 8) % 2, white = side(p) === 'w';
        let back = dark ? '#769656' : '#eeeed2';
        if (i === chosen) back = '#f6f669';
        if (targets.includes(i)) back = `radial-gradient(circle, rgba(0,0,0,.3) 22%, transparent 24%), ${back}`;
        return button(p === '.' ? '' : SHAPE[p.toLowerCase()], () => click(i),
          `aspect-ratio:1;border:0;padding:0;font-size:36px;line-height:1;background:${back};color:${white ? '#fff' : '#222'};`
          + `text-shadow:${white ? '0 0 2px #000, 0 0 2px #000' : 'none'}`);
      }));
      area.firstChild.style.width = 'min(400px, 80vw)';
    };
    const click = async i => {
      if (busy) return;
      const move = legal(s).find(m => m.from === chosen && m.to === i);
      if (!move) { chosen = side(s.b[i]) === 'w' ? i : -1; return draw(); }
      tick(); if (ended) return;
      const won = taken(s, move);
      s = play(s, move); chosen = -1; tip = null; draw();
      busy = true; show('Mika is thinking...');
      if (over()) return;
      const reply = await think(s, Math.max(200, Math.min(4000, left.b / 30)));
      if (mine !== round || ended) return;
      tick(); if (ended) return;
      const lost = taken(s, reply);
      s = play(s, reply); draw(); show('Your move.');
      if (over()) return;
      busy = false;
      if (inCheck(s, 'w')) say(pick(['Check! Watch your king.', 'Check. Your king looks nervous.']));
      else if (lost > won) say(pick(['Thank you for that piece!', 'Oh, you left that open. Mine now.', 'Careful! That one cost you.']));
      else if (won > lost) say(pick(['Nice capture. I felt that.', 'Good move, you are sharp today.', 'Hey, I needed that piece!']));
      else if (Math.random() < 0.35) say(pick(['Solid. Keep your pieces protected.', 'Hmm, interesting plan.', 'Take your time, but not too much.', 'Control the centre if you can.']));
    };
    hint = async () => {
      if (busy) return;
      busy = true; info.textContent = 'Let me look...';
      const m = await think(s);
      if (ended) return;
      if (mine !== round) return;
      busy = false; tip = m; draw();
      const words = `Try your ${NAME[s.b[m.from].toLowerCase()]} from ${square(m.from)} to ${square(m.to)}.`;
      info.textContent = words; say(words);
    };
    clearInterval(timer); timer = setInterval(tick, 200); show(); draw();
    say(`A ${minutes} minute game. You go first.`);
  }

  document.getElementById('play').onclick = () => panel.hidden = !panel.hidden;
  document.getElementById('gameClose').onclick = () => { panel.hidden = true; ++round; clearInterval(timer); };
  document.getElementById('gChess').onclick = menu;
  document.getElementById('gameClose').before(button('New game', menu), button('Record', record));
  document.getElementById('gHint').onclick = () => hint();
}
export {newChess, legal, play, bestMove};
