// Shared fake game engine for the static visual mockups (no backend, hard-coded data).
(() => {
  const T = Object.assign({ winText: 'WINNER!', loseText: 'GAME OVER', emoji: null, lines: {} }, window.THEME || {});
  const LINES = Object.assign({
    idle: 'Welcome, contestant! Ask me anything.',
    thinking: 'Hmm… let me think…',
    yes: 'YES!', no: 'NO!', sometimes: 'SOMETIMES…', unsure: "I'm… not sure!",
    hint: "Hint: it can't fly, but it's a champion swimmer.",
    correct: "CORRECT! It's a Penguin!", wrong: 'Ooh, not quite!',
    lose: "That's 20! The answer was…",
  }, T.lines);

  const $ = (q) => document.querySelector(q);
  const $$ = (q) => [...document.querySelectorAll(q)];
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const MAX = 20, HINT_AFTER = 10, SECRET = 'Penguin';
  const SEED = [
    ['Is it alive?', 'yes'], ['Is it a mammal?', 'no'], ['Does it live in water?', 'sometimes'],
    ['Can it fly?', 'no'], ['Is it bigger than a cat?', 'yes'], ['Would I find it in Malaysia?', 'unsure'],
    ['Does it eat fish?', 'yes'],
  ];
  let s;

  const lights = $('#lights');
  for (let i = 0; i < MAX; i++) {
    const l = document.createElement('span');
    l.className = 'light';
    l.style.setProperty('--i', i);
    lights.appendChild(l);
  }

  const count = () => ($('#counter').textContent = `${$('#text').value.length}/200`);

  function msg(who, text, kind) {
    const li = document.createElement('li');
    li.className = `msg ${who} ${kind || ''}`;
    li.innerHTML = `<span class="who">${who === 'host' ? 'HOST' : 'YOU'}</span><span class="text"></span>`;
    li.querySelector('.text').textContent = text;
    const h = $('#history');
    h.appendChild(li);
    h.scrollTop = h.scrollHeight;
  }

  function mood(m) {
    $('#stage').dataset.mood = m;
    const b = $('#bubble');
    b.textContent = LINES[m];
    b.classList.remove('pop');
    void b.offsetWidth;
    b.classList.add('pop');
  }

  function render() {
    $$('#lights .light').forEach((l, i) => l.classList.toggle('on', i < s.used));
    $('#used').textContent = s.used;
    const ready = s.used >= HINT_AFTER && !s.hinted && s.status === 'playing';
    const h = $('#hint');
    h.disabled = !ready || s.busy;
    if (ready && !s.hintWasReady) { h.classList.add('unlock'); s.hintWasReady = true; }
    h.title = s.hinted ? 'Hint already used' : ready ? 'Hint ready!' : `Unlocks after ${HINT_AFTER} turns`;
    const lock = s.busy || s.status !== 'playing';
    $('#text').disabled = lock;
    $('#send').disabled = lock;
    $$('.toggle button').forEach((b) => (b.disabled = lock));
    document.body.classList.toggle('busy', s.busy);
  }

  function setMode(m) {
    s.mode = m;
    $$('.toggle button').forEach((b) => b.classList.toggle('on', b.dataset.mode === m));
    $('#text').placeholder = m === 'ask' ? 'Ask a yes/no question…' : 'Type your guess…';
    $('#send').textContent = m === 'ask' ? 'Ask' : 'Guess';
  }

  function toast(t) {
    const el = $('#toast');
    el.textContent = t;
    el.classList.add('show');
    clearTimeout(el._t);
    el._t = setTimeout(() => el.classList.remove('show'), 2600);
  }

  function reset() {
    s = { used: 0, hinted: false, mode: 'ask', busy: false, status: 'playing', hintWasReady: false };
    document.body.classList.remove('won', 'lost');
    $('#card').classList.remove('flipped');
    $('#hint').classList.remove('unlock');
    $('#secret').textContent = '';
    $('#score').textContent = '0';
    $('#banner').textContent = '';
    $('#history').innerHTML = '';
    SEED.forEach(([q, a]) => { msg('player', q, 'ask'); msg('host', LINES[a], a); s.used++; });
    mood('idle');
    setMode('ask');
    render();
  }

  function submit(e) {
    e.preventDefault();
    if (s.busy || s.status !== 'playing') return;
    const text = $('#text').value.trim();
    if (text.length < 2 || text.length > 200) return toast('Your message must be 2–200 characters.');
    msg('player', text, s.mode);
    $('#text').value = '';
    count();
    s.busy = true;
    mood('thinking');
    render();
    setTimeout(() => {
      s.busy = false;
      s.used++;
      if (s.mode === 'guess') {
        if (/penguin/i.test(text)) return win();
        mood('wrong');
        msg('host', LINES.wrong, 'wrong');
      } else {
        const a = ['yes', 'no', 'sometimes', 'unsure'][Math.floor(Math.random() * 4)];
        mood(a);
        msg('host', LINES[a], a);
      }
      if (s.used >= MAX) return lose();
      render();
    }, reduce ? 300 : 1100);
  }

  function hint() {
    if (s.used < HINT_AFTER) return toast('The hint unlocks after 10 turns.');
    if (s.hinted) return toast('You already used your hint.');
    s.hinted = true;
    s.used++;
    mood('hint');
    msg('host', LINES.hint, 'hint');
    if (s.used >= MAX) return lose();
    render();
  }

  function reveal() {
    $('#secret').textContent = SECRET; // real app: only set from view.answer once the game is finished
    $('#card').classList.add('flipped');
  }

  function win() {
    s.status = 'won';
    s.busy = false;
    mood('correct');
    msg('host', LINES.correct, 'correct');
    document.body.classList.add('won');
    $('#banner').textContent = T.winText;
    render();
    reveal();
    const score = 100 + (MAX - s.used) * 5 - (s.hinted ? 20 : 0);
    setTimeout(() => countUp(score), reduce ? 0 : 700);
    if (!reduce) confetti();
  }

  function lose() {
    s.status = 'lost';
    s.busy = false;
    mood('lose');
    msg('host', LINES.lose, 'lose');
    document.body.classList.add('lost');
    $('#banner').textContent = T.loseText;
    render();
    setTimeout(reveal, reduce ? 0 : 1000);
  }

  function countUp(target) {
    const el = $('#score');
    if (reduce) { el.textContent = target; return; }
    const t0 = performance.now(), d = 1400;
    (function f(t) {
      const p = Math.min(1, (t - t0) / d);
      el.textContent = Math.round(target * (1 - Math.pow(1 - p, 3)));
      if (p < 1) requestAnimationFrame(f);
    })(t0);
  }

  function confetti() {
    const c = document.createElement('canvas');
    c.className = 'confetti';
    document.body.appendChild(c);
    const x = c.getContext('2d');
    const W = (c.width = innerWidth), H = (c.height = innerHeight);
    const cols = getComputedStyle(document.body).getPropertyValue('--confetti').split(',').map((v) => v.trim()).filter(Boolean);
    const P = Array.from({ length: 180 }, (_, i) => ({
      x: W / 2 + (Math.random() - 0.5) * W * 0.3, y: H * 0.45,
      vx: (Math.random() - 0.5) * 16, vy: -Math.random() * 16 - 6,
      r: Math.random() * Math.PI, vr: (Math.random() - 0.5) * 0.3,
      w: 6 + Math.random() * 8, h: 4 + Math.random() * 6,
      c: cols[i % cols.length] || '#fc0',
      e: T.emoji && Math.random() < 0.25 ? T.emoji[i % T.emoji.length] : null,
    }));
    const t0 = performance.now();
    (function f(t) {
      x.clearRect(0, 0, W, H);
      P.forEach((p) => {
        p.vy += 0.35; p.vx *= 0.99; p.x += p.vx; p.y += p.vy; p.r += p.vr;
        x.save(); x.translate(p.x, p.y); x.rotate(p.r);
        if (p.e) { x.font = '24px serif'; x.fillText(p.e, 0, 0); }
        else { x.fillStyle = p.c; x.fillRect(-p.w / 2, -p.h / 2, p.w, p.h); }
        x.restore();
      });
      if (t - t0 < 4500) requestAnimationFrame(f); else c.remove();
    })(t0);
  }

  $('#form').addEventListener('submit', submit);
  $('#hint').addEventListener('click', hint);
  $('#text').addEventListener('input', count);
  $$('.toggle button').forEach((b) => b.addEventListener('click', () => setMode(b.dataset.mode)));
  document.addEventListener('click', (e) => {
    const b = e.target.closest('[data-act],[data-mood-btn]');
    if (!b) return;
    if (b.dataset.moodBtn) return mood(b.dataset.moodBtn);
    const acts = {
      reset,
      win: () => s.status === 'playing' && win(),
      lose: () => { if (s.status === 'playing') { s.used = MAX; lose(); } },
      ten: () => { if (s.status === 'playing') { s.used = Math.max(s.used, HINT_AFTER); render(); } },
    };
    acts[b.dataset.act]?.();
  });
  reset();
})();
