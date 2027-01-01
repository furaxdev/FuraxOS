/* FuraxOS — client API (backend Render : https://furaxos-api-d5jh.onrender.com)
   Le token de session est stocké dans localStorage (furaxos.token).
   Mots de passe : PBKDF2 côté serveur, jamais envoyés ailleurs qu'en HTTPS.
*/
(function () {
  'use strict';
  const API = 'https://furaxos-api-d5jh.onrender.com';
  const K_TOKEN = 'furaxos.token';

  const token = () => localStorage.getItem(K_TOKEN);
  const setToken = (t) => t ? localStorage.setItem(K_TOKEN, t) : localStorage.removeItem(K_TOKEN);

  async function req(path, { method = 'GET', body } = {}) {
    const headers = { 'Accept': 'application/json' };
    if (body) headers['Content-Type'] = 'application/json';
    const t = token();
    if (t) headers['Authorization'] = 'Bearer ' + t;
    let res;
    try {
      res = await fetch(API + path, { method, headers, body: body ? JSON.stringify(body) : undefined });
    } catch (e) {
      throw new Error('Serveur injoignable (Render se réveille, réessaie dans quelques secondes).');
    }
    let data = {};
    try { data = await res.json(); } catch (e) {}
    if (!res.ok) throw new Error(data.error || ('Erreur ' + res.status));
    return data;
  }

  async function signup({ name, email, password }) {
    const d = await req('/api/signup', { method: 'POST', body: { name, email, password } });
    setToken(d.token);
    return d.user;
  }

  async function login({ email, password }) {
    const d = await req('/api/login', { method: 'POST', body: { email, password } });
    setToken(d.token);
    return d.user;
  }

  async function logout() {
    try { await req('/api/logout', { method: 'POST' }); } catch (e) {}
    setToken(null);
  }

  async function me() {
    if (!token()) return null;
    try {
      const d = await req('/api/me');
      return d.user;
    } catch (e) {
      if (/non authentifi|401/.test(e.message)) { setToken(null); return null; }
      throw e;
    }
  }

  async function attachPro(key) {
    const d = await req('/api/pro', { method: 'POST', body: { key } });
    return d.user;
  }

  window.FuraxAuth = { signup, login, logout, me, attachPro };
})();
