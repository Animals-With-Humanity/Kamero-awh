/* Kamero API client — v2 (cloud + Qdrant + S3)
   Images are served directly from S3/R2 — no proxy through the server.
   thumbUrl / fullUrl now return the S3 public URLs stored in match results.
*/
const Kamero = (() => {
  const API_BASE = '';  // same-origin

  function getAdminPassword() {
    return sessionStorage.getItem('kamero_admin_pw');
  }
  function setAdminPassword(pw) {
    if (pw === null) sessionStorage.removeItem('kamero_admin_pw');
    else sessionStorage.setItem('kamero_admin_pw', pw);
  }

  async function adminFetch(path, options = {}) {
    const headers = options.headers || {};
    headers['X-Admin-Password'] = getAdminPassword() || '';
    const res = await fetch(API_BASE + path, { ...options, headers });
    if (!res.ok) {
      const body = await res.json().catch(() => ({}));
      throw new Error(body.detail || `Request failed (${res.status})`);
    }
    return res.json();
  }

  // --- Admin: events ---
  async function adminListEvents() {
    return adminFetch('/api/admin/events');
  }
  async function adminCreateEvent(name, description = '') {
    return adminFetch('/api/admin/events', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name, description }),
    });
  }
  async function adminGetEvent(slug) {
    return adminFetch(`/api/admin/events/${slug}`);
  }
  async function adminDeleteEvent(slug) {
    return adminFetch(`/api/admin/events/${slug}`, { method: 'DELETE' });
  }
  async function adminListPhotos(slug) {
    return adminFetch(`/api/admin/events/${slug}/photos`);
  }
  async function adminGuestLink(slug) {
    return adminFetch(`/api/admin/events/${slug}/guest-link`);
  }

  // --- Guest ---
  async function guestGetEvent(slug) {
    const res = await fetch(`${API_BASE}/api/guest/events/${slug}`);
    if (!res.ok) throw new Error('Event not found');
    return res.json();
  }

  async function guestFindMe(slug, selfieBlob) {
    const formData = new FormData();
    formData.append('selfie', selfieBlob, 'selfie.jpg');
    const res = await fetch(`${API_BASE}/api/guest/events/${slug}/find-me`, {
      method: 'POST',
      body: formData,
    });
    if (!res.ok) throw new Error('Could not search for matches');
    return res.json();
  }

  // In v2, images are served directly from S3/R2.
  // Match results already contain thumb_url and full_url.
  // These helpers are kept for backwards compatibility.
  function thumbUrl(match) {
    // match is the MatchResult object from /find-me
    return match.thumb_url;
  }
  function fullUrl(match) {
    return match.full_url;
  }

  function escapeHtml(str) {
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
  }

  return {
    getAdminPassword, setAdminPassword,
    adminListEvents, adminCreateEvent, adminGetEvent, adminDeleteEvent,
    adminListPhotos, adminGuestLink,
    guestGetEvent, guestFindMe,
    thumbUrl, fullUrl,
    escapeHtml,
  };
})();
