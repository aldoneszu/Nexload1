// ============================================
// PYTHON LEARNING PLATFORM — CORE APP LOGIC
// ============================================

import {
  auth, db,
  ref, set, get, update, onValue, serverTimestamp,
  createUserWithEmailAndPassword,
  signInWithEmailAndPassword,
  signOut,
  onAuthStateChanged
} from './firebase.js';

import { LESSONS, TRACKS, TOTAL_LESSONS } from './lessons.js';

// ── Current State ──
export let currentUser = null;
export let currentUserData = null;

// ── Auth State Listener ──
export function initAuth(onLogin, onLogout) {
  onAuthStateChanged(auth, async (user) => {
    if (user) {
      currentUser = user;
      const snap = await get(ref(db, `users/${user.uid}`));
      currentUserData = snap.val();
      if (onLogin) onLogin(user, currentUserData);
    } else {
      currentUser = null;
      currentUserData = null;
      if (onLogout) onLogout();
    }
  });
}

// ── Registration ──
export async function registerUser(username, password) {
  const email = `${username.toLowerCase().replace(/\s+/g, '_')}@app.local`;

  // Check username taken
  const snap = await get(ref(db, 'usernames'));
  const usernames = snap.val() || {};
  if (Object.values(usernames).includes(username.toLowerCase())) {
    throw new Error('Username already taken');
  }

  const cred = await createUserWithEmailAndPassword(auth, email, password);
  const uid = cred.user.uid;

  await set(ref(db, `users/${uid}`), {
    username,
    role: 'user',
    device: null,
    progress: { completed: [], current_lesson: 1 },
    last_activity: Date.now(),
    joined: Date.now()
  });

  await set(ref(db, `usernames/${uid}`), username.toLowerCase());
  return cred.user;
}

// ── Login ──
export async function loginUser(username, password) {
  const email = `${username.toLowerCase().replace(/\s+/g, '_')}@app.local`;
  const cred = await signInWithEmailAndPassword(auth, email, password);
  return cred.user;
}

// ── Logout ──
export async function logoutUser() {
  await signOut(auth);
  window.location.href = 'login.html';
}

// ── Get User Data ──
export async function getUserData(uid) {
  const snap = await get(ref(db, `users/${uid}`));
  return snap.val();
}

// ── Update Device ──
export async function saveDevice(uid, device) {
  await update(ref(db, `users/${uid}`), { device });
}

// ── Get Lesson Result ──
export async function getLessonResult(uid, lessonId) {
  const snap = await get(ref(db, `results/${uid}/${lessonId}`));
  return snap.val();
}

// ── Save Lesson Result ──
export async function saveLessonResult(uid, lessonId, score, passed, total) {
  const existing = await getLessonResult(uid, lessonId);
  const attempts = existing ? (existing.attempts || 0) + 1 : 1;

  await set(ref(db, `results/${uid}/${lessonId}`), {
    score,
    total,
    passed,
    attempts,
    last_attempt: Date.now()
  });

  if (passed) {
    const userData = await getUserData(uid);
    const completed = userData?.progress?.completed || [];
    if (!completed.includes(lessonId)) {
      completed.push(lessonId);
      const nextLesson = Math.max(...completed) + 1;
      await update(ref(db, `users/${uid}/progress`), {
        completed,
        current_lesson: nextLesson
      });
    }
    await update(ref(db, `users/${uid}`), { last_activity: Date.now() });
  }

  return attempts;
}

// ── Is Lesson Unlocked ──
export async function isLessonUnlocked(uid, lessonId) {
  if (lessonId === 1) return true;
  const userData = await getUserData(uid);
  const completed = userData?.progress?.completed || [];
  return completed.includes(lessonId - 1);
}

// ── Get All Users (Admin) ──
export async function getAllUsers() {
  const snap = await get(ref(db, 'users'));
  return snap.val() || {};
}

// ── Get All Results for User (Admin) ──
export async function getUserResults(uid) {
  const snap = await get(ref(db, `results/${uid}`));
  return snap.val() || {};
}

// ── Calculate Progress ──
export function calcProgress(completedArr) {
  return Math.round((completedArr.length / TOTAL_LESSONS) * 100);
}

// ── Format Date ──
export function formatDate(ts) {
  if (!ts) return 'Never';
  return new Date(ts).toLocaleDateString('en-GB', {
    day: '2-digit', month: 'short', year: 'numeric',
    hour: '2-digit', minute: '2-digit'
  });
}

// ── Toast Notification ──
export function showToast(message, type = 'success') {
  const existing = document.querySelector('.toast');
  if (existing) existing.remove();

  const toast = document.createElement('div');
  toast.className = 'toast';
  toast.style.borderColor = type === 'error' ? '#ff4444' : type === 'info' ? '#00d4ff' : 'var(--accent-green)';
  toast.style.color = type === 'error' ? '#ff6666' : type === 'info' ? '#00d4ff' : 'var(--accent-green)';
  toast.textContent = message;
  document.body.appendChild(toast);

  requestAnimationFrame(() => toast.classList.add('show'));
  setTimeout(() => {
    toast.classList.remove('show');
    setTimeout(() => toast.remove(), 400);
  }, 3000);
}

// ── Syntax Highlight ──
export function highlightCode(code) {
  const keywords = ['def', 'class', 'if', 'elif', 'else', 'for', 'while',
    'return', 'import', 'from', 'as', 'in', 'not', 'and', 'or',
    'True', 'False', 'None', 'try', 'except', 'finally', 'raise',
    'with', 'pass', 'break', 'continue', 'lambda', 'yield', 'global',
    'nonlocal', 'del', 'assert', 'is', 'print', 'len', 'range',
    'input', 'int', 'float', 'str', 'list', 'dict', 'set', 'tuple',
    'type', 'isinstance', 'super', 'self', 'open', 'enumerate', 'zip'];

  let escaped = code
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');

  // Comments
  escaped = escaped.replace(/(#[^\n]*)/g, '<span class="cm">$1</span>');
  // Strings
  escaped = escaped.replace(/("""[\s\S]*?"""|'''[\s\S]*?'''|"[^"]*"|'[^']*')/g, '<span class="str">$1</span>');
  // Numbers
  escaped = escaped.replace(/\b(\d+\.?\d*)\b/g, '<span class="num">$1</span>');
  // Keywords
  keywords.forEach(kw => {
    const re = new RegExp(`\\b(${kw})\\b`, 'g');
    escaped = escaped.replace(re, '<span class="kw">$1</span>');
  });

  return escaped;
}

// ── Copy to Clipboard ──
export function copyCode(btn, code) {
  navigator.clipboard.writeText(code).then(() => {
    btn.textContent = '✓ Copied!';
    btn.classList.add('copied');
    setTimeout(() => {
      btn.textContent = '⎘ Copy';
      btn.classList.remove('copied');
    }, 2000);
  });
}

// ── Render Footer ──
export function renderFooter() {
  const existing = document.querySelector('footer');
  if (existing) return;
  const footer = document.createElement('footer');
  footer.innerHTML = `Developed by <span>Mahmoud Gamal</span> — 01013091169`;
  document.body.appendChild(footer);
}

// ── Redirect if not logged in ──
export function requireAuth(callback) {
  onAuthStateChanged(auth, async (user) => {
    if (!user) {
      window.location.href = 'login.html';
      return;
    }
    const snap = await get(ref(db, `users/${user.uid}`));
    const data = snap.val();
    callback(user, data);
  });
}

// ── Redirect if not admin ──
export function requireAdmin(callback) {
  onAuthStateChanged(auth, async (user) => {
    if (!user) { window.location.href = 'login.html'; return; }
    const snap = await get(ref(db, `users/${user.uid}`));
    const data = snap.val();
    if (!data || data.role !== 'admin') {
      window.location.href = 'dashboard.html';
      return;
    }
    callback(user, data);
  });
}

export { LESSONS, TRACKS, TOTAL_LESSONS };
