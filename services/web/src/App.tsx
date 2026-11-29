import Collaborators from './Collaborators'
import { LayoutDashboard, Bell, Monitor, Layers, Users, LogOut, RadioTower, Search } from 'lucide-react'
import { useEffect, useState, type FormEvent } from 'react'
import './App.css'
import './theme.css'

type Message = {
  id: string
  title: string
  body: string
  priority: 'info' | 'important' | 'urgent'
  status: 'draft' | 'published'
  created_at: string
  published_at: string | null
}

type MessageReceipt = {
  device_id: string
  hostname: string
  received_at: string | null
  displayed_at: string | null
}

type TargetType = 'all' | 'groups' | 'devices'

type Device = {
  id: string
  hostname: string
  created_at: string
  last_seen_at: string | null
}

type DeviceGroup = {
  id: string
  name: string
}

type User = {
  id: string
  organization_id: string
  email: string
  role: string
}

function App() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(false)
  const [checking, setChecking] = useState(true)
  const [error, setError] = useState('')
  const [page, setPage] = useState<'overview' | 'messages' | 'devices' | 'groups' | 'users'>('overview')
  const [messages, setMessages] = useState<Message[]>([])
  const [alertSearch, setAlertSearch] = useState('')
  const [alertStatus, setAlertStatus] = useState<'all' | Message['status']>('all')
  const [alertPriority, setAlertPriority] = useState<'all' | Message['priority']>('all')

  const filteredMessages = messages.filter((message) => {
    const search = alertSearch.trim().toLowerCase()
    return (
      (alertStatus === 'all' || message.status === alertStatus) &&
      (alertPriority === 'all' || message.priority === alertPriority) &&
      (message.title.toLowerCase().includes(search) ||
       message.body.toLowerCase().includes(search))
    )
  })
  const [messagesLoading, setMessagesLoading] = useState(false)
  const [messagesError, setMessagesError] = useState('')
  const [receiptMessageId, setReceiptMessageId] = useState<string | null>(null)
  const [receipts, setReceipts] = useState<MessageReceipt[]>([])
  const [receiptsLoading, setReceiptsLoading] = useState(false)
  const [receiptsError, setReceiptsError] = useState('')

  const [showCreate, setShowCreate] = useState(false)
  const [draftTitle, setDraftTitle] = useState('')
  const [draftBody, setDraftBody] = useState('')
  const [draftPriority, setDraftPriority] =
    useState<Message['priority']>('info')
  const [savingDraft, setSavingDraft] = useState(false)
  const [draftError, setDraftError] = useState('')
  const [draftSuccess, setDraftSuccess] = useState('')
  const [targetMessageId, setTargetMessageId] = useState<string | null>(null)
  const [targetType, setTargetType] = useState<TargetType | ''>('')
  const [targetIds, setTargetIds] = useState<string[]>([])
  const [devices, setDevices] = useState<Device[]>([])
  const [currentTime, setCurrentTime] = useState(() => Date.now())
  const [deviceSearch, setDeviceSearch] = useState('')
  const [deviceStatus, setDeviceStatus] = useState<'all' | 'online' | 'offline'>('all')

  const isDeviceOnline = (device: Device) => {
    if (!device.last_seen_at) return false
    const elapsed = currentTime - new Date(device.last_seen_at).getTime()
    return elapsed >= 0 && elapsed < 180000
  }

  const onlineDevices = devices.filter(isDeviceOnline).length
  const offlineDevices = devices.length - onlineDevices

  const filteredDevices = devices.filter((device) =>
    device.hostname.toLowerCase().includes(deviceSearch.trim().toLowerCase()) &&
    (deviceStatus === 'all' ||
      (deviceStatus === 'online' && isDeviceOnline(device)) ||
      (deviceStatus === 'offline' && !isDeviceOnline(device)))
  )
  const [devicesLoading, setDevicesLoading] = useState(false)
  const [devicesError, setDevicesError] = useState('')
  const [groups, setGroups] = useState<DeviceGroup[]>([])
  const [showCreateGroup, setShowCreateGroup] = useState(false)
  const [groupSearch, setGroupSearch] = useState('')

  const filteredGroups = groups.filter((group) =>
    group.name.toLowerCase().includes(groupSearch.trim().toLowerCase())
  )
  const [groupsLoading, setGroupsLoading] = useState(false)
  const [groupsError, setGroupsError] = useState('')
  const [groupName, setGroupName] = useState('')
  const [creatingGroup, setCreatingGroup] = useState(false)
  const [groupSuccess, setGroupSuccess] = useState('')
  const [openGroupId, setOpenGroupId] = useState<string | null>(null)
  const [groupMembers, setGroupMembers] = useState<Device[]>([])
  const [availableDevices, setAvailableDevices] = useState<Device[]>([])
  const [groupMembersLoading, setGroupMembersLoading] = useState(false)
  const [groupMembersSaving, setGroupMembersSaving] = useState(false)
  const [groupMembersError, setGroupMembersError] = useState('')
  const [groupMembersSuccess, setGroupMembersSuccess] = useState('')
  const [targetsLoading, setTargetsLoading] = useState(false)
  const [targetsSaving, setTargetsSaving] = useState(false)
  const [targetsError, setTargetsError] = useState('')
  const [targetsSuccess, setTargetsSuccess] = useState('')
  const [publishingId, setPublishingId] = useState<string | null>(null)
  const [publishError, setPublishError] = useState('')
  const [publishSuccess, setPublishSuccess] = useState('')
  const [savedTargetIds, setSavedTargetIds] = useState<string[]>([])


  useEffect(() => {
    const controller = new AbortController()

    fetch('/auth/me', {
      credentials: 'same-origin',
      signal: controller.signal,
    })
      .then(async (response) => {
        if (response.ok) {
          const data: User = await response.json()
          if (['owner', 'admin', 'viewer'].includes(data.role)) {
            setUser(data)
          }
        }
      })
      .catch(() => {})
      .finally(() => {
        if (!controller.signal.aborted) setChecking(false)
      })

    return () => controller.abort()
  }, [])

  useEffect(() => {
    if (!user || (page !== 'messages' && page !== 'overview')) return

    const controller = new AbortController()

    async function loadMessages() {
      setMessagesLoading(true)
      setMessagesError('')

      try {
        const response = await fetch('/api/messages', {
          credentials: 'same-origin',
          signal: controller.signal,
        })

        if (!response.ok) {
          throw new Error(
            response.status === 401
              ? 'Votre session a expiré. Reconnectez-vous.'
              : 'Impossible de récupérer les alertes.'
          )
        }

        const data: Message[] = await response.json()

        if (!controller.signal.aborted) setMessages(data)
      } catch (err) {
        if (!controller.signal.aborted) {
          setMessagesError(
            err instanceof Error ? err.message : 'Erreur de chargement.'
          )
        }
      } finally {
        if (!controller.signal.aborted) setMessagesLoading(false)
      }
    }

    void loadMessages()
    return () => controller.abort()
  }, [user, page])

  useEffect(() => {
    if (!user || (page !== 'devices' && page !== 'overview')) return

    const controller = new AbortController()

    let devicesRequestRunning = false

    async function loadDevices(silent = false) {
      if (devicesRequestRunning || controller.signal.aborted) return
      devicesRequestRunning = true
      if (!silent) setDevicesLoading(true)
      setDevicesError('')

      try {
        const response = await fetch('/api/devices', {
          credentials: 'same-origin',
          signal: controller.signal,
        })

        if (!response.ok) {
          throw new Error(
            response.status === 401
              ? 'Votre session a expiré. Reconnectez-vous.'
              : 'Impossible de récupérer les ordinateurs.'
          )
        }

        const data: Device[] = await response.json()

        if (!controller.signal.aborted) { setDevices(data); setCurrentTime(Date.now()) }
      } catch (err) {
        if (!controller.signal.aborted) {
          setDevicesError(
            err instanceof Error ? err.message : 'Erreur de chargement.'
          )
        }
      } finally {
        devicesRequestRunning = false
        if (!controller.signal.aborted) setDevicesLoading(false)
      }
    }

    void loadDevices()

    const interval = window.setInterval(() => {
      void loadDevices(true)
    }, 30000)

    return () => {
      window.clearInterval(interval)
      controller.abort()
    }
  }, [user, page])

  useEffect(() => {
    if (!user || (page !== 'groups' && page !== 'overview')) return

    const controller = new AbortController()

    async function loadGroups() {
      setGroupsLoading(true)
      setGroupsError('')

      try {
        const response = await fetch('/api/device-groups', {
          credentials: 'same-origin',
          signal: controller.signal,
        })

        if (!response.ok) {
          throw new Error(
            response.status === 401
              ? 'Session expirée. Reconnectez-vous.'
              : 'Impossible de récupérer les groupes.'
          )
        }

        const data: DeviceGroup[] = await response.json()

        if (!controller.signal.aborted) setGroups(data)
      } catch (err) {
        if (!controller.signal.aborted) {
          setGroupsError(
            err instanceof Error ? err.message : 'Erreur de chargement.'
          )
        }
      } finally {
        if (!controller.signal.aborted) setGroupsLoading(false)
      }
    }

    void loadGroups()
    return () => controller.abort()
  }, [user, page])

  async function handleCreateGroup(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    const name = groupName.trim()
    if (!name || name.length > 200 || creatingGroup) return

    setCreatingGroup(true)
    setGroupsError('')
    setGroupSuccess('')

    try {
      const response = await fetch('/api/device-groups', {
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name }),
      })

      if (!response.ok) {
        throw new Error(
          response.status === 409
            ? 'Un groupe portant ce nom existe déjà.'
            : response.status === 401
              ? 'Session expirée. Reconnectez-vous.'
              : 'Impossible de créer le groupe.'
        )
      }

      const created: DeviceGroup = await response.json()

      setGroups((current) =>
        [...current, created].sort((a, b) =>
          a.name.localeCompare(b.name, 'fr')
        )
      )
      setGroupName('')
      setShowCreateGroup(false)
      setGroupSuccess('Groupe créé avec succès.')
    } catch (err) {
      setGroupsError(
        err instanceof Error ? err.message : 'Erreur inconnue.'
      )
    } finally {
      setCreatingGroup(false)
    }
  }

  async function openGroupMembers(groupId: string) {
    if (openGroupId === groupId) {
      setOpenGroupId(null)
      return
    }

    setOpenGroupId(groupId)
    setGroupMembers([])
    setAvailableDevices([])
    setGroupMembersError('')
    setGroupMembersSuccess('')
    setGroupMembersLoading(true)

    try {
      const [membersResponse, devicesResponse] = await Promise.all([
        fetch(`/api/device-groups/${groupId}/devices`, {
          credentials: 'same-origin',
        }),
        fetch('/api/devices', {
          credentials: 'same-origin',
        }),
      ])

      if (!membersResponse.ok || !devicesResponse.ok) {
        throw new Error('Impossible de charger les ordinateurs du groupe.')
      }

      setGroupMembers(await membersResponse.json())
      setAvailableDevices(await devicesResponse.json())
    } catch (err) {
      setGroupMembersError(
        err instanceof Error ? err.message : 'Erreur de chargement.'
      )
    } finally {
      setGroupMembersLoading(false)
    }
  }

  async function changeGroupMember(
    groupId: string,
    deviceId: string,
    action: 'add' | 'remove'
  ) {
    if (groupMembersSaving || groupMembersLoading) return

    setGroupMembersSaving(true)
    setGroupMembersError('')
    setGroupMembersSuccess('')

    try {
      const url = action === 'add'
        ? `/api/device-groups/${groupId}/devices`
        : `/api/device-groups/${groupId}/devices/${deviceId}`

      const response = await fetch(url, {
        method: action === 'add' ? 'POST' : 'DELETE',
        credentials: 'same-origin',
        headers: action === 'add'
          ? { 'Content-Type': 'application/json' }
          : undefined,
        body: action === 'add'
          ? JSON.stringify({ device_id: deviceId })
          : undefined,
      })

      if (!response.ok) {
        throw new Error(
          response.status === 409
            ? 'Cet ordinateur appartient déjà au groupe.'
            : response.status === 401
              ? 'Session expirée. Reconnectez-vous.'
              : 'Impossible de modifier le groupe.'
        )
      }

      const membersResponse = await fetch(
        `/api/device-groups/${groupId}/devices`,
        { credentials: 'same-origin' }
      )

      if (!membersResponse.ok) {
        throw new Error('Modification effectuée, mais actualisation impossible.')
      }

      setGroupMembers(await membersResponse.json())
      setGroupMembersSuccess(
        action === 'add'
          ? 'Ordinateur ajouté au groupe.'
          : 'Ordinateur retiré du groupe.'
      )
    } catch (err) {
      setGroupMembersError(
        err instanceof Error ? err.message : 'Erreur inconnue.'
      )
    } finally {
      setGroupMembersSaving(false)
    }
  }

  async function handleCreateDraft(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (savingDraft) return

    setSavingDraft(true)
    setDraftError('')
    setDraftSuccess('')

    try {
      const response = await fetch('/api/messages', {
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          title: draftTitle.trim(),
          body: draftBody.trim(),
          priority: draftPriority,
        }),
      })

      if (!response.ok) {
        throw new Error(
          response.status === 401
            ? 'Session expirée. Reconnectez-vous.'
            : response.status === 400
              ? 'Vérifiez les informations saisies.'
              : 'Impossible de créer le brouillon.'
        )
      }

      const created: Message = await response.json()

      if (created.status !== 'draft') {
        throw new Error('Statut inattendu : vérifiez le message créé.')
      }

      setMessages((current) => [created, ...current])
      setDraftTitle('')
      setDraftBody('')
      setDraftPriority('info')
      setShowCreate(false)
      setDraftSuccess('Brouillon enregistré avec succès.')
    } catch (err) {
      setDraftError(
        err instanceof Error ? err.message : 'Erreur inconnue.'
      )
    } finally {
      setSavingDraft(false)
    }
  }

  async function openTargeting(messageId: string) {
    if (targetMessageId === messageId) {
      setTargetMessageId(null)
      return
    }

    setTargetMessageId(messageId)
    setTargetType('')
    setTargetIds([])
    setTargetsError('')
    setTargetsSuccess('')
    setTargetsLoading(true)
    setDevices([])
    setGroups([])

    try {
      const [devicesResponse, groupsResponse] = await Promise.all([
        fetch('/api/devices', { credentials: 'same-origin' }),
        fetch('/api/device-groups', { credentials: 'same-origin' }),
      ])

      if (!devicesResponse.ok || !groupsResponse.ok) {
        throw new Error('Impossible de charger les destinataires.')
      }

      setDevices(await devicesResponse.json())
      setGroups(await groupsResponse.json())
    } catch (err) {
      setTargetsError(
        err instanceof Error ? err.message : 'Erreur de chargement.'
      )
    } finally {
      setTargetsLoading(false)
    }
  }

  function toggleTarget(id: string) {
    setTargetIds((current) =>
      current.includes(id)
        ? current.filter((item) => item !== id)
        : [...current, id]
    )
    setTargetsSuccess('')
  }

  async function saveTargets(messageId: string) {
    if (!targetType || targetsSaving || targetsLoading) return

    if (targetType !== 'all' && targetIds.length === 0) {
      setTargetsError('Sélectionnez au moins un destinataire.')
      return
    }

    setTargetsSaving(true)
    setTargetsError('')
    setTargetsSuccess('')

    try {
      const response = await fetch(
        `/api/messages/${messageId}/targets`,
        {
          method: 'PUT',
          credentials: 'same-origin',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            target_type: targetType,
            target_ids: targetType === 'all' ? [] : targetIds,
          }),
        }
      )

      if (!response.ok) {
        throw new Error(
          response.status === 409
            ? 'Cette alerte est déjà publiée.'
            : response.status === 422
              ? 'Les destinataires sélectionnés sont invalides.'
              : 'Impossible d’enregistrer les destinataires.'
        )
      }

      setTargetsSuccess('Destinataires enregistrés avec succès.')
      setTargetMessageId(null)
      setSavedTargetIds((current) =>
        current.includes(messageId) ? current : [...current, messageId]
      )
    } catch (err) {
      setTargetsError(
        err instanceof Error ? err.message : 'Erreur inconnue.'
      )
    } finally {
      setTargetsSaving(false)
    }
  }


  async function openMessageReceipts(messageId: string) {
    if (receiptMessageId === messageId) {
      setReceiptMessageId(null)
      setReceipts([])
      setReceiptsError('')
      return
    }

    setReceiptMessageId(messageId)
    setReceipts([])
    setReceiptsError('')
    setReceiptsLoading(true)

    try {
      const response = await fetch(
        `/api/messages/${messageId}/receipts`,
        { credentials: 'same-origin' },
      )

      if (!response.ok) {
        throw new Error('Impossible de récupérer les accusés.')
      }

      const data: MessageReceipt[] = await response.json()
      setReceipts(data)
    } catch {
      setReceiptsError('Impossible de charger le suivi de cette alerte.')
    } finally {
      setReceiptsLoading(false)
    }
  }

  async function publishMessage(message: Message) {
    if (publishingId) return

    setPublishError('')
    setPublishSuccess('')

    if (!savedTargetIds.includes(message.id)) {
      setPublishError(
        'Aucun destinataire enregistré pour cette alerte. ' +
        'Configurez les destinataires, enregistrez, puis publiez.'
      )
      return
    }

    if (!window.confirm(
      `Publier définitivement l'alerte « ${message.title} » ?`
    )) return

    setPublishingId(message.id)
    setPublishError('')
    setPublishSuccess('')

    try {
      const response = await fetch(`/api/messages/${message.id}/publish`, {
        method: 'POST',
        credentials: 'same-origin',
      })

      if (!response.ok) {
        throw new Error(
          response.status === 401
            ? 'Session expirée. Reconnectez-vous.'
            : response.status === 422
              ? 'Configuration des destinataires invalide.'
              : response.status === 409
                ? 'Cette alerte est déjà publiée.'
                : 'Impossible de publier cette alerte.'
        )
      }

      const published: Message = await response.json()

      setMessages((current) =>
        current.map((item) =>
          item.id === published.id ? published : item
        )
      )

      setTargetMessageId(null)
      setPublishSuccess(`Alerte « ${published.title} » publiée avec succès.`)
    } catch (err) {
      setPublishError(
        err instanceof Error ? err.message : 'Erreur inconnue.'
      )
    } finally {
      setPublishingId(null)
    }
  }

  async function handleLogin(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setLoading(true)
    setError('')

    try {
      const response = await fetch('/auth/login', {
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password }),
      })

      if (!response.ok) {
        throw new Error(
          response.status === 401
            ? 'Adresse e-mail ou mot de passe incorrect.'
            : response.status === 403
              ? 'Accès réservé aux utilisateurs autorisés.'
              : 'Connexion indisponible. Veuillez réessayer.'
        )
      }

      const data: { user: User } = await response.json()
      setUser(data.user)
      setPassword('')
    } catch (err) {
      setError(
        err instanceof Error ? err.message : 'Une erreur est survenue.'
      )
    } finally {
      setLoading(false)
    }
  }

  async function handleLogout() {
    try {
      const response = await fetch('/auth/logout', {
        method: 'POST',
        credentials: 'same-origin',
      })

      if (!response.ok) throw new Error()
      setUser(null)
      setPassword('')
      setError('')
    } catch {
      setError('Déconnexion impossible. Veuillez réessayer.')
    }
  }

  if (checking) {
    return <main className="loading-screen">Chargement d’Alert Platform…</main>
  }

  if (user) {
    return (
      <div className="dashboard">
        <aside className="sidebar">
          <div className="brand brand-light">
            <span className="brand-mark"><RadioTower size={20} strokeWidth={2} /></span>
            <span>Alert<span className="brand-accent">Platform</span></span>
          </div>

          <div className="sidebar-section">ESPACE DE TRAVAIL</div>
          <button
            className={`nav-item nav-button ${page === 'overview' ? 'active' : ''}`}
            onClick={() => setPage('overview')}
          >
            <LayoutDashboard size={17} strokeWidth={1.7} /> Vue d’ensemble
          </button>
          <button
            className={`nav-item nav-button ${page === 'messages' ? 'active' : ''}`}
            onClick={() => setPage('messages')}
          >
            <Bell size={17} strokeWidth={1.7} /> Alertes
          </button>
          <button
              className={`nav-item nav-button ${page === 'devices' ? 'active' : ''}`}
              onClick={() => setPage('devices')}
            >
              <Monitor size={17} strokeWidth={1.7} /> Ordinateurs
            </button>
          <button
              className={`nav-item nav-button ${page === 'groups' ? 'active' : ''}`}
              onClick={() => setPage('groups')}
            >
              <Layers size={17} strokeWidth={1.7} /> Groupes
            </button>
          {['owner', 'admin'].includes(user.role) && (<><button
  className={`nav-item nav-button ${page === 'users' ? 'active' : ''}`}
  onClick={() => setPage('users')}
>
  <Users size={17} strokeWidth={1.7} /> Collaborateurs
</button></>)}

          <div className="sidebar-bottom">
            <div className="account-email">{user.email}</div>
            <button className="logout-button" onClick={handleLogout}><LogOut size={16} strokeWidth={1.7} />
              Se déconnecter
            </button>
          </div>
        </aside>

        <main className="dashboard-content">
          {page === 'overview' ? (
  <>
    <div className="workspace-header">
      <h1>Vue d&rsquo;ensemble</h1>
    </div>

    <div className="overview-grid">
      <button className="overview-stat" onClick={() => setPage('devices')}>
        <div className="overview-label">Ordinateurs <Monitor size={17} /></div>
        <strong>{devicesLoading || devicesError ? '\u2014' : devices.length}</strong>
        <small>{devicesError ? 'Chargement impossible' : devicesLoading ? 'Chargement...' : `${onlineDevices} en ligne / ${offlineDevices} hors ligne`}</small>
      </button>

      <button className="overview-stat" onClick={() => {
        setAlertStatus('published')
        setPage('messages')
      }}>
        <div className="overview-label">Alertes publi&eacute;es <Bell size={17} /></div>
        <strong>{messagesLoading || messagesError ? '\u2014' : messages.filter(m => m.status === 'published').length}</strong>
        <small>Alertes diffus&eacute;es</small>
      </button>

      <button className="overview-stat" onClick={() => {
        setAlertStatus('draft')
        setPage('messages')
      }}>
        <div className="overview-label">Brouillons <Bell size={17} /></div>
        <strong>{messagesLoading || messagesError ? '\u2014' : messages.filter(m => m.status === 'draft').length}</strong>
        <small>En attente de publication</small>
      </button>

      <button className="overview-stat" onClick={() => setPage('groups')}>
        <div className="overview-label">Groupes <Layers size={17} /></div>
        <strong>{groupsLoading || groupsError ? '\u2014' : groups.length}</strong>
        <small>Groupes d&rsquo;ordinateurs</small>
      </button>
    </div>

    <div className="messages-panel">
      <div className="messages-header">
        <h2>Derni&egrave;res alertes</h2>
        <button className="targeting-toggle" onClick={() => {
          setAlertStatus('published')
          setPage('messages')
        }}>Voir toutes les alertes</button>
      </div>

      {messagesLoading ? (
        <p className="messages-empty">Chargement...</p>
      ) : messagesError ? (
        <p className="error-message" role="alert">{messagesError}</p>
      ) : !messages.some(m => m.status === 'published') ? (
        <p className="messages-empty">Aucune alerte publi&eacute;e.</p>
      ) : (
        messages.filter(m => m.status === 'published')
          .sort((a, b) => Date.parse(b.published_at || b.created_at) - Date.parse(a.published_at || a.created_at))
          .slice(0, 5)
          .map(message => (
            <div className="overview-alert" key={message.id}>
              <span className="device-name"><Bell size={16} />{message.title}</span>
              <span>{new Date(message.published_at || message.created_at).toLocaleString('fr-FR')}</span>
            </div>
          ))
      )}
    </div>
  </>
) : page === 'users' ? (<Collaborators currentUser={user} />) : page === 'groups' ? (
            <>
              <div className="workspace-header">
  <h1>Groupes</h1>
  {['owner', 'admin'].includes(user.role) && (<><button className="create-message-button" onClick={() => {
    setGroupsError('')
    setShowCreateGroup(true)
  }}>+ Nouveau groupe</button></>)}
</div>

              {['owner', 'admin'].includes(user.role) && showCreateGroup && (
  <dialog
    className="draft-dialog"
    aria-labelledby="group-dialog-title"
    ref={node => {
      if (node && !node.open) node.showModal()
    }}
    onCancel={event => {
      event.preventDefault()
      if (!creatingGroup) setShowCreateGroup(false)
    }}
  >
    <form className="draft-form" onSubmit={handleCreateGroup}>
      <h2 id="group-dialog-title">Nouveau groupe</h2>

      <label htmlFor="group-name">Nom du groupe</label>
      <input
        id="group-name"
        value={groupName}
        onChange={event => setGroupName(event.target.value)}
        placeholder="Ex. Comptabilit&eacute;"
        maxLength={200}
        required
      />

      {groupsError && (
        <p className="error-message" role="alert">{groupsError}</p>
      )}

      <div className="draft-footer">
        <button type="button" className="draft-cancel"
          disabled={creatingGroup}
          onClick={() => setShowCreateGroup(false)}>
          Annuler
        </button>
        <button type="submit" className="save-draft-button"
          disabled={creatingGroup || !groupName.trim()}>
          {creatingGroup ? 'Enregistrement...' : 'Cr\u00e9er le groupe'}
        </button>
      </div>
    </form>
  </dialog>
)}

              {groupSuccess && (
                <p className="draft-success" role="status">
                  {groupSuccess}
                </p>
              )}

              {groupsError && !showCreateGroup && (
                <p className="error-message" role="alert">
                  {groupsError}
                </p>
              )}

              <div className="messages-panel">
                <div className="messages-header">
                  <h2>Groupes ({groups.length})</h2>
                  <input className="device-search" aria-label="Rechercher un groupe" placeholder="Rechercher..." value={groupSearch} onChange={event => setGroupSearch(event.target.value)} />
                </div>

                {groupsLoading ? (
                  <p className="messages-empty">Chargement des groupes…</p>
                ) : filteredGroups.length === 0 ? (
                  <p className="messages-empty">
                    Aucun groupe enregistré pour le moment.
                  </p>
                ) : (
                  <div className="messages-list">
                    {filteredGroups.map((group) => (
                      <article className="message-item" key={group.id}>
                        <div className="message-heading">
                          <h3 className="device-name"><Layers size={16} strokeWidth={1.7} />{group.name}</h3>
                          <button
                            type="button"
                            className="targeting-toggle"
                            onClick={() => void openGroupMembers(group.id)}
                          >
                            {openGroupId === group.id
                              ? 'Fermer'
                              : user.role === 'viewer' ? 'Voir les ordinateurs' : 'Gérer les ordinateurs'}
                          </button>
                        </div>

                        {openGroupId === group.id && (
                          <div className="group-members-panel">
                            {groupMembersLoading ? (
                              <p>Chargement des ordinateurs…</p>
                            ) : (
                              <>
                                {groupMembersError && (
                                  <p className="error-message" role="alert">
                                    {groupMembersError}
                                  </p>
                                )}

                                {groupMembersSuccess && (
                                  <p className="draft-success" role="status">
                                    {groupMembersSuccess}
                                  </p>
                                )}

                                <h4>
                                  Ordinateurs du groupe ({groupMembers.length})
                                </h4>

                                {groupMembers.length === 0 ? (
                                  <p>Aucun ordinateur dans ce groupe.</p>
                                ) : (
                                  <div className="group-device-list">
                                    {groupMembers.map((device) => (
                                      <div className="group-device-row" key={device.id}>
                                        <span className="device-name"><Monitor size={15} strokeWidth={1.7} />{device.hostname}</span>
                                        {['owner', 'admin'].includes(user.role) && (<><button
                                          type="button"
                                          disabled={groupMembersSaving}
                                          onClick={() => void changeGroupMember(
                                            group.id, device.id, 'remove'
                                          )}
                                        >
                                          Retirer
                                        </button></>)}
                                      </div>
                                    ))}
                                  </div>
                                )}

                                {['owner', 'admin'].includes(user.role) && (<><h4>Ajouter un ordinateur</h4>

                                {availableDevices.filter(
                                  (device) => !groupMembers.some(
                                    (member) => member.id === device.id
                                  )
                                ).length === 0 ? (
                                  <p>Aucun autre ordinateur disponible.</p>
                                ) : (
                                  <div className="group-device-list">
                                    {availableDevices
                                      .filter((device) => !groupMembers.some(
                                        (member) => member.id === device.id
                                      ))
                                      .map((device) => (
                                        <div className="group-device-row" key={device.id}>
                                          <span className="device-name"><Monitor size={15} strokeWidth={1.7} />{device.hostname}</span>
                                          <button
                                            type="button"
                                            disabled={groupMembersSaving}
                                            onClick={() => void changeGroupMember(
                                              group.id, device.id, 'add'
                                            )}
                                          >
                                            Ajouter
                                          </button>
                                        </div>
                                      ))}
                                  </div>
                                )}</>)}
                              </>
                            )}
                          </div>
                        )}
                      </article>
                    ))}
                  </div>
                )}
              </div>
            </>
          ) : page === 'devices' ? (
            <>
              <div className="workspace-header"><h1>Ordinateurs</h1></div>

              <div className="messages-panel">
                <div className="messages-header device-toolbar">
  <div className="device-tabs">
    <button className={deviceStatus === 'all' ? 'active' : ''} onClick={() => setDeviceStatus('all')}>Tous ({devices.length})</button>
    <button className={deviceStatus === 'online' ? 'active' : ''} onClick={() => setDeviceStatus('online')}>En ligne ({onlineDevices})</button>
    <button className={deviceStatus === 'offline' ? 'active' : ''} onClick={() => setDeviceStatus('offline')}>Hors ligne ({offlineDevices})</button>
  </div>
  <input className="device-search" aria-label="Rechercher un ordinateur" placeholder="Rechercher..." value={deviceSearch} onChange={(event) => setDeviceSearch(event.target.value)} />
</div>

                {devicesLoading ? (
                  <p className="messages-empty">
                    Chargement des ordinateurs…
                  </p>
                ) : devicesError ? (
                  <p className="messages-empty error-message" role="alert">
                    {devicesError}
                  </p>
                ) : devices.length === 0 ? (
                  <p className="messages-empty">
                    Aucun ordinateur enregistré pour le moment.
                    Les postes apparaîtront ici après leur enregistrement.
                  </p>
                ) : (
                  <div className="devices-table-wrapper">
                    <table className="devices-table">
                      <thead>
                        <tr>
                          <th>Ordinateur</th><th>Statut</th>
                          <th>Enregistré le</th>
                          <th>Dernière connexion</th>
                        </tr>
                      </thead>
                      <tbody>
                        {filteredDevices.map((device) => (
                          <tr key={device.id}>
                            <td className="device-hostname">
                              <span className="device-name"><Monitor size={15} strokeWidth={1.7} />{device.hostname}</span>
                            </td>
                            <td><span className={`device-status ${isDeviceOnline(device) ? 'online' : 'offline'}`}><i />{isDeviceOnline(device) ? 'En ligne' : 'Hors ligne'}</span></td>
<td>
                              {new Date(device.created_at).toLocaleString('fr-FR')}
                            </td>
                            <td>
                              {device.last_seen_at
                                ? new Date(device.last_seen_at).toLocaleString('fr-FR')
                                : 'Jamais connecté'}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            </>
          ) : (
            <>
              <div className="workspace-header"><h1>Alertes</h1><div className="messages-actions">
                {['owner', 'admin'].includes(user.role) && (<><button
                  type="button"
                  className="create-message-button"
                  onClick={() => {
                    setShowCreate((current) => !current)
                    setDraftError('')
                    setDraftSuccess('')
                  }}
                >
                  {showCreate ? 'Annuler' : '+ Nouvelle alerte'}
                </button></>)}
              </div></div>

              {draftSuccess && (
                <p className="draft-success" role="status">
                  {draftSuccess}
                </p>
              )}

              {['owner', 'admin'].includes(user.role) && showCreate && (
                <dialog
  className="draft-dialog"
  aria-labelledby="draft-dialog-title"
  ref={node => {
    if (node && !node.open) node.showModal()
  }}
  onCancel={event => {
    event.preventDefault()
    if (!savingDraft) setShowCreate(false)
  }}
>
<form className="draft-form" onSubmit={handleCreateDraft}>
                  <h2 id="draft-dialog-title">Nouvelle alerte</h2>
                  <p>Le message sera enregistré comme brouillon.</p>

                  <label htmlFor="draft-title">Titre</label>
                  <input
                    id="draft-title"
                    value={draftTitle}
                    onChange={(event) => setDraftTitle(event.target.value)}
                    maxLength={200}
                    required
                    placeholder="Ex. Maintenance informatique"
                  />

                  <label htmlFor="draft-body">Message</label>
                  <textarea
                    id="draft-body"
                    value={draftBody}
                    onChange={(event) => setDraftBody(event.target.value)}
                    maxLength={10000}
                    rows={6}
                    required
                    placeholder="Rédigez votre message..."
                  />

                  <label htmlFor="draft-priority">Priorité</label>
                  <select
                    id="draft-priority"
                    value={draftPriority}
                    onChange={(event) =>
                      setDraftPriority(
                        event.target.value as Message['priority']
                      )
                    }
                  >
                    <option value="info">Information</option>
                    <option value="important">Important</option>
                    <option value="urgent">Urgent</option>
                  </select>

                  {draftError && (
                    <p className="error-message" role="alert">
                      {draftError}
                    </p>
                  )}

                  <div className="draft-footer"><button type="button" className="draft-cancel" disabled={savingDraft} onClick={() => setShowCreate(false)}>Annuler</button><button
                    className="save-draft-button"
                    type="submit"
                    disabled={
                      savingDraft ||
                      !draftTitle.trim() ||
                      !draftBody.trim()
                    }
                  >
                    {savingDraft
                      ? 'Enregistrement…'
                      : 'Enregistrer le brouillon'}
                  </button></div>
                </form></dialog>
              )}

              {messagesLoading && <p>Chargement des alertes…</p>}

              {messagesError && (
                <p className="error-message" role="alert">
                  {messagesError}
                </p>
              )}

              {!messagesLoading && !messagesError && (
                <div className="messages-panel">
                  {publishError && (
                    <div className="publish-error-toast" role="alert">
                        <span className="publish-error-icon" aria-hidden="true">!</span>
                        <div>
                          <strong>Publication impossible</strong>
                          <p>{publishError}</p>
                        </div>
                        <button
                          type="button"
                          className="publish-toast-close"
                          aria-label="Fermer la notification"
                          onClick={() => setPublishError('')}
                        >
                          ×
                        </button>
                      </div>
                  )}
                  {publishSuccess && (
                    <p className="draft-success" role="status">{publishSuccess}</p>
                  )}
                  <div className="messages-header">
                    <div className="alert-tabs">
  <button className={alertStatus === 'all' ? 'selected' : ''} onClick={() => setAlertStatus('all')}>
    Toutes ({messages.length})
  </button>
  <button className={alertStatus === 'published' ? 'selected' : ''} onClick={() => setAlertStatus('published')}>
    Publi&eacute;es ({messages.filter(m => m.status === 'published').length})
  </button>
  <button className={alertStatus === 'draft' ? 'selected' : ''} onClick={() => setAlertStatus('draft')}>
    Brouillons ({messages.filter(m => m.status === 'draft').length})
  </button>
</div>
<div className="alert-filters">
  <div className="alert-search">
    <Search size={15} strokeWidth={1.7} />
    <input
      aria-label="Rechercher une alerte"
      placeholder="Rechercher..."
      value={alertSearch}
      onChange={e => setAlertSearch(e.target.value)}
    />
  </div>
  <select
    aria-label="Filtrer par priorite"
    value={alertPriority}
    onChange={e => setAlertPriority(e.target.value as typeof alertPriority)}
  >
    <option value="all">Toutes les priorit&eacute;s</option>
    <option value="info">Information</option>
    <option value="important">Important</option>
    <option value="urgent">Urgent</option>
  </select>
</div>

                  </div>

                  {filteredMessages.length === 0 ? (
                    <p className="messages-empty">
                      Aucune alerte correspondante.
                    </p>
                  ) : (
                    <div className="messages-list">
                      <div className="alert-columns"><span>Titre</span><span>Priorit&eacute;</span><span>Statut</span><span>Date</span><span /></div>
{filteredMessages.map((message) => (
                        <details className="alert-row" key={message.id}>
  <summary className="alert-summary">
    <span className="alert-title">
      <Bell size={15} strokeWidth={1.7} />
      {message.title}
    </span>
    <span className={`alert-priority ${message.priority}`}>
      {{ info: 'Information', important: 'Important', urgent: 'Urgent' }[message.priority]}
    </span>
    <span className={`message-status ${message.status}`}>
      {message.status === 'draft' ? 'Brouillon' : 'Publiée'}
    </span>
    <span className="alert-date">
      {new Date(message.created_at).toLocaleDateString('fr-FR')}
    </span>
  </summary>
  <div className="alert-details">
    <p>{message.body}</p>
{message.status === 'published' && (
                          <div className="receipt-section">
                            <button
                              type="button"
                              className="targeting-toggle"
                              aria-expanded={receiptMessageId === message.id}
                              onClick={() => void openMessageReceipts(message.id)}
                            >
                              {receiptMessageId === message.id
                                ? 'Fermer le suivi'
                                : 'Voir le suivi'}
                            </button>

                            {receiptMessageId === message.id && (
                              <div className="receipt-panel">
                                <h4>Suivi des destinataires</h4>

                                {receiptsLoading ? (
                                  <p>Chargement du suivi…</p>
                                ) : receiptsError ? (
                                  <p role="alert">{receiptsError}</p>
                                ) : receipts.length === 0 ? (
                                  <p>Aucun ordinateur destinataire enregistré.</p>
                                ) : (
                                  <div className="receipt-table-scroll">
                                    <table className="receipt-table">
                                      <thead>
                                        <tr>
                                          <th>Ordinateur</th>
                                          <th>Statut</th>
                                          <th>Reçue le</th>
                                          <th>Affichée le</th>
                                        </tr>
                                      </thead>
                                      <tbody>
                                        {receipts.map((receipt) => (
                                          <tr key={receipt.device_id}>
                                            <td>{receipt.hostname}</td>
                                            <td>
                                              <span className={
                                                'receipt-status ' +
                                                (receipt.displayed_at
                                                  ? 'displayed'
                                                  : receipt.received_at
                                                    ? 'received'
                                                    : 'pending')
                                              }>
                                                {receipt.displayed_at
                                                  ? 'Affichée'
                                                  : receipt.received_at
                                                    ? 'Reçue'
                                                    : 'En attente'}
                                              </span>
                                            </td>
                                            <td>
                                              {receipt.received_at
                                                ? new Date(receipt.received_at).toLocaleString('fr-FR')
                                                : '—'}
                                            </td>
                                            <td>
                                              {receipt.displayed_at
                                                ? new Date(receipt.displayed_at).toLocaleString('fr-FR')
                                                : '—'}
                                            </td>
                                          </tr>
                                        ))}
                                      </tbody>
                                    </table>
                                  </div>
                                )}
                              </div>
                            )}
                          </div>
                        )}

                        {['owner', 'admin'].includes(user.role) && message.status === 'draft' && (
                            <div className="targeting-section">
                              <button
                                type="button"
                                className="targeting-toggle"
                                onClick={() => void openTargeting(message.id)}
                              >

{targetMessageId === message.id
                                  ? 'Fermer les destinataires'
                                  : 'Configurer les destinataires'}
                              </button>
                              <button
                                type="button"
                                className="save-draft-button"
                                disabled={publishingId !== null}
                                onClick={() => void publishMessage(message)}
                              >
                                {publishingId === message.id
                                  ? 'Publication…'
                                  : 'Publier'}
                              </button>


                              {targetMessageId === message.id && (
                                <div className="targeting-panel">
                                  <h4>Destinataires de l’alerte</h4>
                                  <p>
                                    Choisissez les postes concernés.
                                    Cette action ne publie pas l’alerte.
                                  </p>

                                  {targetsLoading ? (
                                    <p>Chargement des destinataires…</p>
                                  ) : (
                                    <>
                                      <label>
                                        <input
                                          type="radio"
                                          name={`target-${message.id}`}
                                          checked={targetType === 'all'}
                                          onChange={() => {
                                            setTargetType('all')
                                            setTargetIds([])
                                            setTargetsSuccess('')
                                          }}
                                        />
                                        Tous les ordinateurs
                                      </label>

                                      <label>
                                        <input
                                          type="radio"
                                          name={`target-${message.id}`}
                                          checked={targetType === 'groups'}
                                          onChange={() => {
                                            setTargetType('groups')
                                            setTargetIds([])
                                            setTargetsSuccess('')
                                          }}
                                        />
                                        Groupes spécifiques
                                      </label>

                                      {targetType === 'groups' && (
                                        <div className="targeting-options">
                                          {groups.length === 0 ? (
                                            <p>Aucun groupe créé.</p>
                                          ) : (
                                            groups.map((group) => (
                                              <label key={group.id}>
                                                <input
                                                  type="checkbox"
                                                  checked={targetIds.includes(group.id)}
                                                  onChange={() => toggleTarget(group.id)}
                                                />
                                                {group.name}
                                              </label>
                                            ))
                                          )}
                                        </div>
                                      )}

                                      <label>
                                        <input
                                          type="radio"
                                          name={`target-${message.id}`}
                                          checked={targetType === 'devices'}
                                          onChange={() => {
                                            setTargetType('devices')
                                            setTargetIds([])
                                            setTargetsSuccess('')
                                          }}
                                        />
                                        Ordinateurs spécifiques
                                      </label>

                                      {targetType === 'devices' && (
                                        <div className="targeting-options">
                                          {devices.length === 0 ? (
                                            <p>Aucun ordinateur enregistré.</p>
                                          ) : (
                                            devices.map((device) => (
                                              <label key={device.id}>
                                                <input
                                                  type="checkbox"
                                                  checked={targetIds.includes(device.id)}
                                                  onChange={() => toggleTarget(device.id)}
                                                />
                                                {device.hostname}
                                              </label>
                                            ))
                                          )}
                                        </div>
                                      )}

                                      {targetsError && (
                                        <p className="error-message" role="alert">
                                          {targetsError}
                                        </p>
                                      )}

                                      {targetsSuccess && (
                                        <p className="draft-success" role="status">
                                          {targetsSuccess}
                                        </p>
                                      )}

                                      <button
                                        type="button"
                                        className="save-draft-button"
                                        disabled={
                                          !targetType ||
                                          targetsSaving ||
                                          (targetType !== 'all' && targetIds.length === 0)
                                        }
                                        onClick={() => void saveTargets(message.id)}
                                      >
                                        {targetsSaving
                                          ? 'Enregistrement…'
                                          : 'Enregistrer les destinataires'}
                                      </button>
                                    </>
                                  )}
                                </div>
                              )}
                            </div>
                          )}
                          </div></details>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </>
          )}
          {error && <p className="error-message" role="alert">{error}</p>}
        </main>
      </div>
    )
  }

  return (
    <main className="login-layout">


      <section className="login-main">
        <div className="login-form-container">
          <div className="login-brand">
  <span className="brand-mark"><RadioTower size={22} strokeWidth={2} /></span>
  <span>AlertPlatform</span>
</div>
          <p className="login-description">
            Connectez-vous pour accéder à votre espace de travail.
          </p>

          <form onSubmit={handleLogin}>
            <label htmlFor="email">Adresse e-mail professionnelle</label>
            <input
              id="email"
              type="email"
              autoComplete="username"
              placeholder="nom@entreprise.fr"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              required
              maxLength={254}
            />

            <div className="password-label">
              <label htmlFor="password">Mot de passe</label>
            </div>
            <input
              id="password"
              type="password"
              autoComplete="current-password"
              placeholder="Votre mot de passe"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              required
              maxLength={1024}
            />

            {error && (
              <p className="error-message" role="alert">{error}</p>
            )}

            <button className="submit-button" type="submit" disabled={loading}>
              {loading ? 'Connexion en cours…' : 'Se connecter'}

            </button>
          </form>

          <p className="login-help">
            Accès réservé aux utilisateurs autorisés de votre organisation.
          </p>
        </div>

        <div className="login-bottom">
          © {new Date(currentTime).getFullYear()} Alert Platform

        </div>
      </section>
    </main>
  )
}

export default App
