import express from 'express';
import cookieParser from 'cookie-parser';
import helmet from 'helmet';
import crypto from 'node:crypto';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const app = express();

const PORT = Number(process.env.PORT || 3000);
const API_URL = process.env.API_URL || 'http://api:8000';
const COOKIE_NAME = 'alert_platform_session';
const SESSION_MAX_AGE = 12 * 60 * 60 * 1000;

if (process.env.NODE_ENV === 'production' &&
    !process.env.PUBLIC_ORIGIN?.startsWith('https://')) {
  throw new Error('PUBLIC_ORIGIN HTTPS obligatoire en production');
}

const sessions = new Map();

app.disable('x-powered-by');
app.use(helmet());
app.use(express.json({ limit: '16kb' }));
app.use(cookieParser());

function sameOrigin(req, res, next) {
  if (['GET', 'HEAD', 'OPTIONS'].includes(req.method)) {
    return next();
  }

  const origin = req.get('origin');
  const expected = process.env.PUBLIC_ORIGIN;

  if (!expected || origin !== expected) {
    return res.status(403).json({ detail: 'Origin refused' });
  }

  next();
}

app.use('/auth', sameOrigin);

function cookieOptions() {
  return {
    httpOnly: true,
    secure: process.env.NODE_ENV === 'production',
    sameSite: 'strict',
    path: '/',
    maxAge: SESSION_MAX_AGE,
  };
}

async function apiRequest(path, options = {}) {
  return fetch(`${API_URL}${path}`, {
    ...options,
    signal: AbortSignal.timeout(10000),
  });
}

app.post('/auth/login', async (req, res) => {
  const { email, password } = req.body || {};

  if (typeof email !== 'string' ||
      typeof password !== 'string') {
    return res.status(400).json({ detail: 'Invalid request' });
  }

  try {
    const response = await apiRequest('/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password }),
    });

    if (!response.ok) {
      return res.status(response.status === 401 ? 401 : 502)
        .json({ detail: 'Authentication failed' });
    }

    const data = await response.json();

    const meResponse = await apiRequest('/auth/me', {
      headers: {
        Authorization: `Bearer ${data.access_token}`,
      },
    });

    if (!meResponse.ok) {
      return res.status(502).json({ detail: 'Session verification failed' });
    }

    const user = await meResponse.json();

    if (!['owner', 'admin', 'viewer'].includes(user.role)) {
      await apiRequest('/auth/logout', {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${data.access_token}`,
        },
      }).catch(() => {});

      return res.status(403).json({ detail: 'Administrator access required' });
    }

    const sessionId = crypto.randomBytes(32).toString('hex');
    const expiry = Math.min(
      Date.parse(data.expires_at),
      Date.now() + SESSION_MAX_AGE,
    );

    if (!Number.isFinite(expiry) || expiry <= Date.now()) {
      return res.status(502).json({ detail: 'Invalid session expiry' });
    }

    sessions.set(
      crypto.createHash('sha256').update(sessionId).digest('hex'),
      { token: data.access_token, expiresAt: expiry },
    );

    res.cookie(COOKIE_NAME, sessionId, {
      ...cookieOptions(),
      maxAge: expiry - Date.now(),
    });

    return res.json({ user });
  } catch {
    return res.status(502).json({ detail: 'Authentication service unavailable' });
  }
});

function getSession(req) {
  const id = req.cookies?.[COOKIE_NAME];

  if (typeof id !== 'string') return null;

  const key = crypto.createHash('sha256').update(id).digest('hex');
  const session = sessions.get(key);

  if (!session) return null;

  if (session.expiresAt <= Date.now()) {
    sessions.delete(key);
    return null;
  }

  return session;
}

app.get('/auth/me', async (req, res) => {
  const session = getSession(req);

  if (!session) {
    return res.status(401).json({ detail: 'Authentication required' });
  }

  try {
    const response = await apiRequest('/auth/me', {
      headers: {
        Authorization: `Bearer ${session.token}`,
      },
    });

    if (!response.ok) {
      return res.status(401).json({ detail: 'Session expired' });
    }

    return res.json(await response.json());
  } catch {
    return res.status(502).json({ detail: 'API unavailable' });
  }
});

app.post('/auth/logout', async (req, res) => {
  const id = req.cookies?.[COOKIE_NAME];
  const session = getSession(req);

  if (typeof id === 'string') {
    sessions.delete(
      crypto.createHash('sha256').update(id).digest('hex'),
    );
  }

  res.clearCookie(COOKIE_NAME, {
    path: '/',
    httpOnly: true,
    secure: process.env.NODE_ENV === 'production',
    sameSite: 'strict',
  });

  if (session) {
    try {
      await apiRequest('/auth/logout', {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${session.token}`,
        },
      });
    } catch {
      // La session locale est déjà invalidée.
    }
  }

  return res.status(204).end();
});

app.get('/web-health', (_req, res) => {
  res.json({ status: 'ok', service: 'alert-platform-web' });
});


// Passerelle authentifiée : lecture des alertes.
app.get('/api/messages', async (req, res) => {
  const session = getSession(req);

  if (!session) {
    return res.status(401).json({
      detail: 'Authentication required',
    });
  }

  try {
    // Vérifier que le compte est toujours actif et administrateur.
    const authResponse = await apiRequest('/auth/me', {
      headers: {
        Authorization: `Bearer ${session.token}`,
      },
    });

    if (!authResponse.ok) {
      return res.status(
        authResponse.status === 401 ? 401 : 502
      ).json({ detail: 'Session verification failed' });
    }

    const user = await authResponse.json();

    if (!['owner', 'admin', 'viewer'].includes(user.role)) {
      return res.status(403).json({
        detail: 'Administrator access required',
      });
    }

    const response = await apiRequest('/messages', {
      headers: {
        Authorization: `Bearer ${session.token}`,
      },
    });

    if (!response.ok) {
      return res.status(
        response.status === 401 ? 401 : 502
      ).json({ detail: 'Unable to retrieve messages' });
    }

    res.set('Cache-Control', 'no-store');
    return res.json(await response.json());

  } catch {
    return res.status(502).json({
      detail: 'API unavailable',
    });
  }
});


// Suivi des réceptions et affichages par ordinateur.
app.get('/api/messages/:id/receipts', async (req, res) => {
  res.set('Cache-Control', 'no-store');

  const session = getSession(req);
  if (!session) {
    return res.status(401).json({ detail: 'Authentication required' });
  }

  const messageId = String(req.params.id);
  if (!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(messageId)) {
    return res.status(400).json({ detail: 'Invalid message ID' });
  }

  try {
    const authResponse = await apiRequest('/auth/me', {
      headers: { Authorization: `Bearer ${session.token}` },
    });

    if (!authResponse.ok) {
      return res.status(authResponse.status === 401 ? 401 : 502)
        .json({ detail: 'Session verification failed' });
    }

    const user = await authResponse.json();
    if (!['owner', 'admin', 'viewer'].includes(user.role)) {
      return res.status(403).json({ detail: 'Administrator access required' });
    }

    const response = await apiRequest(
      `/messages/${messageId}/receipts`,
      { headers: { Authorization: `Bearer ${session.token}` } },
    );

    if (!response.ok) {
      return res.status([401, 403, 404].includes(response.status) ? response.status : 502)
        .json({ detail: 'Unable to retrieve message receipts' });
    }

    return res.json(await response.json());
  } catch {
    return res.status(502).json({ detail: 'API unavailable' });
  }
});


// Création d'une alerte en brouillon uniquement.
app.post('/api/messages', sameOrigin, async (req, res) => {
  res.set('Cache-Control', 'no-store');

  const session = getSession(req);

  if (!session) {
    return res.status(401).json({
      detail: 'Authentication required',
    });
  }

  const { title, body, priority = 'info' } = req.body || {};

  if (
    typeof title !== 'string' ||
    title.trim().length < 1 ||
    title.length > 200 ||
    typeof body !== 'string' ||
    body.trim().length < 1 ||
    body.length > 10000 ||
    !['info', 'important', 'urgent'].includes(priority)
  ) {
    return res.status(400).json({
      detail: 'Invalid message fields',
    });
  }

  try {
    const authResponse = await apiRequest('/auth/me', {
      headers: {
        Authorization: `Bearer ${session.token}`,
      },
    });

    if (!authResponse.ok) {
      return res.status(
        authResponse.status === 401 ? 401 : 502
      ).json({ detail: 'Session verification failed' });
    }

    const user = await authResponse.json();

    if (!['owner', 'admin'].includes(user.role)) {
      return res.status(403).json({
        detail: 'Administrator access required',
      });
    }

    const response = await apiRequest('/messages', {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${session.token}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        title: title.trim(),
        body: body.trim(),
        priority,
      }),
    });

    if (!response.ok) {
      return res.status(
        response.status === 401 ? 401 :
        response.status === 403 ? 403 :
        response.status === 422 ? 400 : 502
      ).json({ detail: 'Unable to create draft' });
    }

    const message = await response.json();

    // Contrôle défensif : aucune publication implicite.
    if (message.status !== 'draft') {
      console.error('Unexpected message status after creation');
      return res.status(502).json({
        detail: 'Unexpected message status',
      });
    }

    return res.status(201).json(message);
  } catch {
    return res.status(502).json({
      detail: 'API unavailable',
    });
  }
});


// Listes de destinataires accessibles aux administrateurs.
async function listRecipients(req, res, endpoint) {
  res.set('Cache-Control', 'no-store');

  const session = getSession(req);

  if (!session) {
    return res.status(401).json({
      detail: 'Authentication required',
    });
  }

  try {
    const authResponse = await apiRequest('/auth/me', {
      headers: {
        Authorization: `Bearer ${session.token}`,
      },
    });

    if (!authResponse.ok) {
      return res.status(
        authResponse.status === 401 ? 401 : 502
      ).json({ detail: 'Session verification failed' });
    }

    const user = await authResponse.json();

    if (!['owner', 'admin', 'viewer'].includes(user.role)) {
      return res.status(403).json({
        detail: 'Administrator access required',
      });
    }

    const response = await apiRequest(endpoint, {
      headers: {
        Authorization: `Bearer ${session.token}`,
      },
    });

    if (!response.ok) {
      return res.status(
        response.status === 401 ? 401 :
        response.status === 403 ? 403 : 502
      ).json({ detail: 'Unable to retrieve recipients' });
    }

    return res.json(await response.json());
  } catch {
    return res.status(502).json({ detail: 'API unavailable' });
  }
}

app.get('/api/devices', (req, res) => {
  return listRecipients(req, res, '/devices');
});

app.get('/api/device-groups', (req, res) => {
  return listRecipients(req, res, '/device-groups');
});



// ALERT PLATFORM - CREATE DEVICE GROUP
app.post('/api/device-groups', sameOrigin, async (req, res) => {
  res.set('Cache-Control', 'no-store');

  const session = getSession(req);

  if (!session) {
    return res.status(401).json({
      detail: 'Authentication required',
    });
  }

  const name = req.body?.name;

  if (typeof name !== 'string' ||
      !name.trim() ||
      name.trim().length > 200) {
    return res.status(400).json({
      detail: 'Invalid group name',
    });
  }

  try {
    const authResponse = await apiRequest('/auth/me', {
      headers: {
        Authorization: `Bearer ${session.token}`,
      },
    });

    if (!authResponse.ok) {
      return res.status(
        authResponse.status === 401 ? 401 : 502
      ).json({ detail: 'Authentication verification failed' });
    }

    const user = await authResponse.json();

    if (!['owner', 'admin'].includes(user.role)) {
      return res.status(403).json({
        detail: 'Administrator access required',
      });
    }

    const response = await apiRequest('/device-groups', {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${session.token}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ name: name.trim() }),
    });

    if (!response.ok) {
      return res.status(
        response.status === 400 || response.status === 422 ? 400 :
        response.status === 409 ? 409 :
        response.status === 401 ? 401 :
        response.status === 403 ? 403 : 502
      ).json({
        detail: response.status === 409
          ? 'Group already exists'
          : 'Unable to create group',
      });
    }

    return res.status(201).json(await response.json());
  } catch {
    return res.status(502).json({
      detail: 'API unavailable',
    });
  }
});

// ALERT PLATFORM - GROUP MEMBERS ROUTES
const groupUuidPattern =
  /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

async function groupMemberRequest(req, res, method) {
  res.set('Cache-Control', 'no-store');

  const session = getSession(req);

  if (!session) {
    return res.status(401).json({ detail: 'Authentication required' });
  }

  const { groupId, deviceId } = req.params;

  if (!groupUuidPattern.test(groupId) ||
      (deviceId && !groupUuidPattern.test(deviceId))) {
    return res.status(400).json({ detail: 'Invalid identifier' });
  }

  if (method === 'POST' &&
      (typeof req.body?.device_id !== 'string' ||
       !groupUuidPattern.test(req.body.device_id))) {
    return res.status(400).json({ detail: 'Invalid device ID' });
  }

  try {
    const authResponse = await apiRequest('/auth/me', {
      headers: { Authorization: `Bearer ${session.token}` },
    });

    if (!authResponse.ok) {
      return res.status(
        authResponse.status === 401 ? 401 : 502
      ).json({ detail: 'Authentication verification failed' });
    }

    const user = await authResponse.json();

    if (!['owner', 'admin'].includes(user.role) && !(method === 'GET' && user.role === 'viewer')) {
      return res.status(403).json({
        detail: 'Administrator access required',
      });
    }

    const endpoint = `/device-groups/${groupId}/devices` +
      (deviceId ? `/${deviceId}` : '');

    const options = {
      method,
      headers: {
        Authorization: `Bearer ${session.token}`,
        ...(method === 'POST'
          ? { 'Content-Type': 'application/json' }
          : {}),
      },
      ...(method === 'POST'
        ? { body: JSON.stringify({ device_id: req.body.device_id }) }
        : {}),
    };

    const response = await apiRequest(endpoint, options);

    if (!response.ok) {
      return res.status(
        [400, 401, 403, 404, 409, 422].includes(response.status)
          ? response.status
          : 502
      ).json({ detail: 'Group membership operation failed' });
    }

    if (response.status === 204) return res.status(204).end();

    return res.status(response.status).json(await response.json());
  } catch {
    return res.status(502).json({ detail: 'API unavailable' });
  }
}

app.get('/api/device-groups/:groupId/devices', (req, res) => {
  return groupMemberRequest(req, res, 'GET');
});

app.post('/api/device-groups/:groupId/devices', sameOrigin, (req, res) => {
  return groupMemberRequest(req, res, 'POST');
});

app.delete(
  '/api/device-groups/:groupId/devices/:deviceId',
  sameOrigin,
  (req, res) => {
    return groupMemberRequest(req, res, 'DELETE');
  }
);

// Configuration des destinataires d'un brouillon.
// Cette route ne publie jamais l'alerte.
app.put('/api/messages/:id/targets', sameOrigin, async (req, res) => {
  res.set('Cache-Control', 'no-store');

  const session = getSession(req);

  if (!session) {
    return res.status(401).json({
      detail: 'Authentication required',
    });
  }

  const messageId = req.params.id;

  const uuidPattern =
    /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

  if (typeof messageId !== 'string' ||
      !uuidPattern.test(messageId)) {
    return res.status(400).json({
      detail: 'Invalid message ID',
    });
  }

  const { target_type, target_ids } = req.body || {};

  if (
    !['all', 'groups', 'devices'].includes(target_type) ||
    !Array.isArray(target_ids) ||
    target_ids.length > 1000 ||
    !target_ids.every(
      (id) => typeof id === 'string' && uuidPattern.test(id)
    ) ||
    new Set(target_ids.map((id) => id.toLowerCase())).size !==
      target_ids.length ||
    (target_type === 'all' && target_ids.length !== 0) ||
    (target_type !== 'all' && target_ids.length === 0)
  ) {
    return res.status(400).json({
      detail: 'Invalid target configuration',
    });
  }

  try {
    const authResponse = await apiRequest('/auth/me', {
      headers: {
        Authorization: `Bearer ${session.token}`,
      },
    });

    if (!authResponse.ok) {
      return res.status(
        authResponse.status === 401 ? 401 : 502
      ).json({ detail: 'Session verification failed' });
    }

    const user = await authResponse.json();

    if (!['owner', 'admin'].includes(user.role)) {
      return res.status(403).json({
        detail: 'Administrator access required',
      });
    }

    const response = await apiRequest(
      `/messages/${messageId}/targets`,
      {
        method: 'PUT',
        headers: {
          Authorization: `Bearer ${session.token}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ target_type, target_ids }),
      }
    );

    if (!response.ok) {
      const status = [400, 401, 403, 404, 409, 422]
        .includes(response.status)
        ? response.status
        : 502;

      return res.status(status).json({
        detail: 'Unable to configure message targets',
      });
    }

    return res.json(await response.json());
  } catch {
    return res.status(502).json({
      detail: 'API unavailable',
    });
  }
});



// Publication d'une alerte par un administrateur authentifié.
app.post('/api/messages/:id/publish', sameOrigin, async (req, res) => {
  res.set('Cache-Control', 'no-store');

  const session = getSession(req);

  if (!session) {
    return res.status(401).json({ detail: 'Authentication required' });
  }

  const messageId = req.params.id;
  const uuidPattern =
    /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

  if (typeof messageId !== 'string' || !uuidPattern.test(messageId)) {
    return res.status(400).json({ detail: 'Invalid message ID' });
  }

  try {
    const authResponse = await apiRequest('/auth/me', {
      headers: { Authorization: `Bearer ${session.token}` },
    });

    if (!authResponse.ok) {
      return res.status(authResponse.status === 401 ? 401 : 502)
        .json({ detail: 'Session verification failed' });
    }

    const user = await authResponse.json();

    if (!['owner', 'admin'].includes(user.role)) {
      return res.status(403).json({
        detail: 'Administrator access required',
      });
    }

    const response = await apiRequest(
      `/messages/${messageId}/publish`,
      {
        method: 'POST',
        headers: { Authorization: `Bearer ${session.token}` },
      }
    );

    if (!response.ok) {
      const status = [400, 401, 403, 404, 409, 422]
        .includes(response.status) ? response.status : 502;

      return res.status(status).json({
        detail: 'Unable to publish message',
      });
    }

    return res.json(await response.json());
  } catch {
    return res.status(502).json({ detail: 'API unavailable' });
  }
});

// Servir l'application React compilée.
const __dirname = path.dirname(fileURLToPath(import.meta.url));
const distPath = path.resolve(__dirname, '../dist');

// ALERT PLATFORM - USER MANAGEMENT
async function userManagementRequest(req, res, method) {
  res.set('Cache-Control', 'no-store');

  const session = getSession(req);

  if (!session) {
    return res.status(401).json({
      detail: 'Authentication required',
    });
  }

  const id = req.params.id;

  if (method === 'PATCH' &&
      !/^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/i.test(id || '')) {
    return res.status(400).json({ detail: 'Invalid user ID' });
  }

  try {
    const response = await apiRequest(
      method === 'PATCH' ? `/users/${id}` : '/users',
      {
        method,
        headers: {
          Authorization: `Bearer ${session.token}`,
          'Content-Type': 'application/json',
        },
        ...(method !== 'GET'
          ? { body: JSON.stringify(req.body) }
          : {}),
      }
    );

    if (!response.ok) {
      const status = [400, 401, 403, 404, 409, 422].includes(response.status)
        ? response.status
        : 502;

      return res.status(status).json({
        detail: {
          400: 'Invalid request',
          401: 'Authentication required',
          403: 'Insufficient permissions',
          404: 'User not found',
          409: 'User conflict',
          422: 'Invalid user data',
          502: 'API unavailable',
        }[status],
      });
    }

    return res.status(response.status).json(await response.json());
  } catch {
    return res.status(502).json({ detail: 'API unavailable' });
  }
}

app.get('/api/users', (req, res) => {
  return userManagementRequest(req, res, 'GET');
});

app.post('/api/users', sameOrigin, (req, res) => {
  return userManagementRequest(req, res, 'POST');
});

app.patch('/api/users/:id', sameOrigin, (req, res) => {
  return userManagementRequest(req, res, 'PATCH');
});

app.use(express.static(distPath, { index: false }));

// Les routes inconnues de l'API ne doivent pas retourner du HTML.
app.use(['/auth/*path', '/api/*path'], (_req, res) => {
  res.status(404).json({ detail: 'Not found' });
});

// React gère la navigation côté navigateur.
app.get('/{*path}', (_req, res) => {
  res.sendFile(path.join(distPath, 'index.html'));
});

app.listen(PORT, '127.0.0.1', () => {
  console.log(`Alert Platform web listening on port ${PORT}`);
});
