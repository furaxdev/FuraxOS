/* FuraxOS — auth côté navigateur (démo statique, GitHub Pages)
   - comptes dans localStorage, mot de passe = PBKDF2-SHA256 (150k itérations) + sel
   - session dans localStorage (furaxos.session)
   - clés Pro validées hors ligne (sha256, même règle que osctl pro attach)
*/
(function () {
  'use strict';
  const K_USERS = 'furaxos.users.v1';
  const K_SESSION = 'furaxos.session.v1';

  const b64 = (buf) => btoa(String.fromCharCode(...new Uint8Array(buf)));
  const unb64 = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
  const hex = (buf) => [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, '0')).join('');
  const rand = (n) => crypto.getRandomValues(new Uint8Array(n));

  async function pbkdf2(password, salt, iterations) {
    const key = await crypto.subtle.importKey('raw', new TextEncoder().encode(password), 'PBKDF2', false, ['deriveBits']);
    return crypto.subtle.deriveBits({ name: 'PBKDF2', salt, iterations: iterations || 150000, hash: 'SHA-256' }, key, 256);
  }

  function users() {
    try { return JSON.parse(localStorage.getItem(K_USERS) || '{}'); } catch (e) { return {}; }
  }
  function saveUsers(u) { localStorage.setItem(K_USERS, JSON.stringify(u)); }

  async function signup({ name, email, password }) {
    const mail = (email || '').trim().toLowerCase();
    if (!name || name.trim().length < 2) throw new Error('Nom trop court (2 caractères minimum).');
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(mail)) throw new Error('Adresse e-mail invalide.');
    if (!password || password.length < 8) throw new Error('Mot de passe : 8 caractères minimum.');
    const u = users();
    if (u[mail]) throw new Error('Un compte existe déjà avec cet e-mail.');
    const salt = rand(16);
    const hash = await pbkdf2(password, salt);
    u[mail] = {
      name: name.trim(), email: mail, salt: b64(salt), hash: b64(hash),
      createdAt: new Date().toISOString(), plan: 'free', proKey: null,
      machines: [{ id: 'vps-1', name: 'vps-1', os: 'FuraxOS 0.7', slot: 'A', last: new Date().toISOString() }],
    };
    saveUsers(u);
    localStorage.setItem(K_SESSION, mail);
    return u[mail];
  }

  async function login({ email, password }) {
    const mail = (email || '').trim().toLowerCase();
    const u = users()[mail];
    if (!u) throw new Error('E-mail ou mot de passe incorrect.');
    const hash = await pbkdf2(password, unb64(u.salt));
    if (b64(hash) !== u.hash) throw new Error('E-mail ou mot de passe incorrect.');
    localStorage.setItem(K_SESSION, mail);
    return u;
  }

  function logout() { localStorage.removeItem(K_SESSION); }

  function current() {
    const mail = localStorage.getItem(K_SESSION);
    if (!mail) return null;
    const u = users()[mail];
    return u ? { ...u, email: mail } : null;
  }

  async function update(mutator) {
    const cur = current();
    if (!cur) throw new Error('Non connecté.');
    const u = users();
    mutator(u[cur.email]);
    saveUsers(u);
    return u[cur.email];
  }

  /* clé Pro : FX1-XXXX-XXXX-CCCC, CCCC = 4 premiers hex majuscules du sha256("FX1-XXXX-XXXX") */
  async function checkProKey(key) {
    const k = (key || '').trim().toUpperCase();
    if (!/^FX1-[A-Z0-9]{4}-[A-Z0-9]{4}-[A-Z0-9]{4}$/.test(k)) return { ok: false, reason: 'format attendu : FX1-XXXX-XXXX-XXXX' };
    const body = k.split('-').slice(0, 3).join('-');
    const chk = k.split('-')[3];
    const digest = hex(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(body)));
    const want = digest.slice(0, 4).toUpperCase();
    return chk === want ? { ok: true, key: k } : { ok: false, reason: 'checksum invalide' };
  }

  window.FuraxAuth = { signup, login, logout, current, update, checkProKey };
})();
