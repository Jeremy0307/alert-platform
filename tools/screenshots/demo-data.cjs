const { randomUUID } = require('node:crypto');

const now = Date.now();
const ago = minutes => new Date(now - minutes * 60000).toISOString();

const departments = [
    ['Direction', 'DIR', 4],
    ['Informatique', 'IT', 6],
    ['Comptabilité & Finance', 'FIN', 8],
    ['Ressources humaines', 'RH', 5],
    ['Logistique', 'LOG', 15],
    ['Commercial', 'COM', 10]
];

const groups = departments.map(([name]) => ({
    id: randomUUID(),
    name
}));

const devices = departments.flatMap(([name, prefix, count], g) =>
    Array.from({ length: count }, (_, i) => ({
        id: randomUUID(),
        hostname: `${prefix}-WS-${String(i + 1).padStart(3, '0')}`,
        created_at: ago(43200 + i * 1440),
        last_seen_at: ago(i === count - 1 ? 120 + g : 0.5 + i * 0.05),
        group_id: groups[g].id
    }))
);

const organizationId = randomUUID();

const users = [
    ['thomas.laurent', 'owner', true],
    ['sophie.martin', 'admin', true],
    ['nicolas.bernard', 'admin', true],
    ['camille.petit', 'admin', true],
    ['julie.robert', 'viewer', true],
    ['antoine.richard', 'viewer', true],
    ['lea.dubois', 'viewer', true],
    ['maxime.moreau', 'viewer', false]
].map(([name, role, active], i) => ({
    id: randomUUID(),
    organization_id: organizationId,
    email: i === 0 ? "jeremy.derive@alert-platform.fr" : `${name}@entreprise.example`,
    role,
    is_active: active,
    created_at: ago(43200 - i * 1440)
}));

const alerts = [
    ['Incident réseau en cours', 'urgent', 'published'],
    ['Maintenance programmée du serveur ERP', 'important', 'published'],
    ['Rétablissement des services Microsoft 365', 'info', 'published'],
    ['Tentative de phishing détectée', 'urgent', 'published'],
    ['Mise à jour des postes Windows', 'important', 'published'],
    ['Nouvelle procédure de sécurité informatique', 'info', 'published'],
    ['Interruption temporaire du VPN', 'important', 'published'],
    ['Maintenance des équipements réseau', 'important', 'published'],
    ['Fermeture exceptionnelle des bureaux', 'info', 'published'],
    ['Campagne de sensibilisation cybersécurité', 'info', 'published'],
    ['Indisponibilité du serveur de fichiers', 'urgent', 'published'],
    ['Fin de maintenance informatique', 'info', 'published'],
    ['Migration de la messagerie interne', 'important', 'draft'],
    ['Mise à jour du portail collaborateurs', 'info', 'draft'],
    ['Exercice de continuité informatique', 'important', 'draft']
];

const messages = alerts.map(([title, priority, status], i) => ({
    id: randomUUID(),
    title,
    body: i === 0
        ? "Un incident affecte actuellement l'accès aux applications internes.\n\nNotre équipe informatique intervient pour rétablir les services.\n\nMerci de conserver vos documents ouverts et de ne pas redémarrer votre ordinateur."
        : `${title}.\n\nMerci de prendre connaissance de cette communication interne.`,
    priority,
    status,
    created_at: ago(60 + i * 720),
    published_at: status === 'published' ? ago(30 + i * 720) : null
}));

const receipts = devices.map((device, i) => ({
    device_id: device.id,
    hostname: device.hostname,
    received_at: i < 42 ? ago(25) : null,
    displayed_at: i < 38 ? ago(24) : null
}));

module.exports = {
    user: users[0],
    users,
    groups,
    devices,
    messages,
    receipts
};
