import { useEffect, useState, type FormEvent } from 'react'
import { Users, Search } from 'lucide-react'

type Collaborator = {
  id: string
  email: string
  role: string
  is_active: boolean
  created_at: string
}

const roleLabels: Record<string, string> = {
  owner: 'Propri\u00e9taire',
  admin: 'Administrateur',
  viewer: 'Lecteur',
}

export default function Collaborators({ currentUser }: { currentUser: { id: string; role: string } }) {
  const [users, setUsers] = useState<Collaborator[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [search, setSearch] = useState('')

  useEffect(() => {
    const controller = new AbortController()

    async function loadUsers() {
      try {
        const response = await fetch('/api/users', {
          credentials: 'same-origin',
          signal: controller.signal,
        })

        if (!response.ok) throw new Error()

        const data: Collaborator[] = await response.json()
        if (!controller.signal.aborted) setUsers(data)
      } catch {
        if (!controller.signal.aborted) {
          setError('Impossible de charger les collaborateurs.')
        }
      } finally {
        if (!controller.signal.aborted) setLoading(false)
      }
    }

    void loadUsers()
    return () => controller.abort()
  }, [])

  const [showCreate, setShowCreate] = useState(false)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [role, setRole] = useState<'admin' | 'viewer'>('admin')
  const [saving, setSaving] = useState(false)
  const [createError, setCreateError] = useState('')

  function closeCreate() {
    setShowCreate(false)
    setEmail('')
    setPassword('')
    setRole('admin')
    setCreateError('')
  }

  async function handleCreate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (saving) return

    setSaving(true)
    setCreateError('')

    try {
      const response = await fetch('/api/users', {
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          email: email.trim(),
          password,
          role,
        }),
      })

      if (!response.ok) {
        setCreateError(
          response.status === 409
            ? 'Cette adresse e-mail est d\u00e9j\u00e0 utilis\u00e9e.'
            : response.status === 403
              ? 'Permissions insuffisantes.'
              : 'Impossible de cr\u00e9er le collaborateur.'
        )
        return
      }

      const created: Collaborator = await response.json()
      setUsers(previous => [...previous, created])
      closeCreate()
    } catch {
      setCreateError('Erreur de connexion au serveur.')
    } finally {
      setSaving(false)
    }
  }

  const [editing, setEditing] = useState<Collaborator | null>(null)
  const [editRole, setEditRole] = useState('')
  const [editActive, setEditActive] = useState(true)
  const [updating, setUpdating] = useState(false)
  const [editError, setEditError] = useState('')

  function openEdit(user: Collaborator) {
    setEditing(user)
    setEditRole(user.role)
    setEditActive(user.is_active)
    setEditError('')
  }

  async function handleUpdate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!editing || updating) return

    setUpdating(true)
    setEditError('')

    try {
      const response = await fetch(`/api/users/${editing.id}`, {
        method: 'PATCH',
        credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          role: editRole,
          is_active: editActive,
        }),
      })

      if (!response.ok) {
        setEditError('Impossible de modifier ce compte.')
        return
      }

      const updated: Collaborator = await response.json()
      setUsers(previous => previous.map(user =>
        user.id === updated.id ? updated : user
      ))
      setEditing(null)
    } catch {
      setEditError('Erreur de connexion au serveur.')
    } finally {
      setUpdating(false)
    }
  }

  const filteredUsers = users.filter(user =>
    user.email.toLowerCase().includes(search.trim().toLowerCase())
  )

  return (
    <>
      <div className="workspace-header">
                <h1>Collaborateurs</h1>
        <button className="create-message-button" onClick={() => setShowCreate(true)}>
          + Ajouter un collaborateur
        </button>
      </div>

      {showCreate && (
        <dialog
          className="draft-dialog"
          aria-labelledby="collaborator-dialog-title"
          ref={node => {
            if (node && !node.open) node.showModal()
          }}
          onCancel={event => {
            event.preventDefault()
            if (!saving) closeCreate()
          }}
        >
          <form className="draft-form" onSubmit={handleCreate}>
            <h2 id="collaborator-dialog-title">Nouveau collaborateur</h2>
            <p>Ajoutez un compte &agrave; votre espace de travail.</p>

            <label htmlFor="collaborator-email">Adresse e-mail</label>
            <input
              id="collaborator-email"
              type="email"
              value={email}
              onChange={event => setEmail(event.target.value)}
              placeholder="prenom@entreprise.fr"
              autoComplete="off"
              disabled={saving}
              required
            />

            <label htmlFor="collaborator-password">Mot de passe initial</label>
            <input
              id="collaborator-password"
              type="password"
              value={password}
              onChange={event => setPassword(event.target.value)}
              autoComplete="new-password"
              placeholder="12 caract&egrave;res minimum"
              minLength={12}
              maxLength={1024}
              disabled={saving}
              required
            />

            <label htmlFor="collaborator-role">R&ocirc;le</label>
            <select
              id="collaborator-role"
              value={role}
              disabled={saving}
              onChange={event => setRole(event.target.value as 'admin' | 'viewer')}
            >
              <option value="admin">Administrateur</option>
              <option value="viewer" disabled>Lecteur (bient&ocirc;t disponible)</option>
            </select>

            {createError && (
              <p className="error-message" role="alert">{createError}</p>
            )}

            <div className="draft-footer">
              <button type="button" className="draft-cancel"
                disabled={saving} onClick={closeCreate}>
                Annuler
              </button>
              <button type="submit" className="save-draft-button"
                disabled={saving || !email.trim() || password.length < 12}>
                {saving ? 'Enregistrement...' : 'Cr\u00e9er le compte'}
              </button>
            </div>
          </form>
        </dialog>
      )}

      {editing && (
        <dialog
          className="draft-dialog"
          aria-labelledby="edit-user-title"
          ref={node => {
            if (node && !node.open) node.showModal()
          }}
          onCancel={event => {
            event.preventDefault()
            if (!updating) setEditing(null)
          }}
        >
          <form className="draft-form" onSubmit={handleUpdate}>
            <h2 id="edit-user-title">Modifier le collaborateur</h2>
            <p>{editing.email}</p>

            <label htmlFor="edit-role">R&ocirc;le</label>
            <select
              id="edit-role"
              value={editRole}
              disabled={updating}
              onChange={event => setEditRole(event.target.value)}
            >
              <option value="owner">Propri&eacute;taire</option>
              <option value="admin">Administrateur</option>
              <option value="viewer" disabled>Lecteur (bient&ocirc;t disponible)</option>
            </select>

            <label htmlFor="edit-status">Statut du compte</label>
            <select
              id="edit-status"
              value={editActive ? 'active' : 'inactive'}
              disabled={updating}
              onChange={event => setEditActive(event.target.value === 'active')}
            >
              <option value="active">Actif</option>
              <option value="inactive">Inactif</option>
            </select>

            {editError && (
              <p className="error-message" role="alert">{editError}</p>
            )}

            <div className="draft-footer">
              <button type="button" className="draft-cancel"
                disabled={updating} onClick={() => setEditing(null)}>
                Annuler
              </button>
              <button type="submit" className="save-draft-button"
                disabled={updating}>
                {updating ? 'Enregistrement...' : 'Enregistrer'}
              </button>
            </div>
          </form>
        </dialog>
      )}

      <div className="messages-panel">
        <div className="device-toolbar">
          <span>{users.length} collaborateur(s)</span>
          <div className="collaborator-search">
            <Search size={15} />
            <input
              className="device-search"
              aria-label="Rechercher un collaborateur"
              placeholder="Rechercher..."
              value={search}
              onChange={event => setSearch(event.target.value)}
            />
          </div>
        </div>

        {loading ? (
          <p>Chargement...</p>
        ) : error ? (
          <p role="alert">{error}</p>
        ) : (
          <table className="collaborators-table">
            <thead>
              <tr>
                <th>Collaborateur</th>
                <th>R&ocirc;le</th>
                <th>Statut</th>
                <th>Ajout&eacute; le</th><th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {filteredUsers.map(user => (
                <tr key={user.id}>
                  <td>
                    <span className="device-name">
                      <Users size={16} />
                      {user.email}
                    </span>
                  </td>
                  <td>{roleLabels[user.role] ?? user.role}</td>
                  <td>
                    <span className={`device-status ${user.is_active ? 'online' : 'offline'}`}>
                      <i />
                      {user.is_active ? 'Actif' : 'Inactif'}
                    </span>
                  </td>
                  <td>{new Date(user.created_at).toLocaleDateString('fr-FR')}</td><td>{currentUser.role === 'owner' && currentUser.id !== user.id ? <button className="targeting-toggle" onClick={() => openEdit(user)}>Modifier</button> : '—'}</td>
                </tr>
              ))}
              {filteredUsers.length === 0 && (
                <tr>
                  <td colSpan={5}>Aucun collaborateur trouv&eacute;.</td>
                </tr>
              )}
            </tbody>
          </table>
        )}
      </div>
    </>
  )
}
