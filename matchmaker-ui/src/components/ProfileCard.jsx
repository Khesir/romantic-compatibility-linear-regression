import { useEffect, useState } from 'react'
import { fetchAvatar } from '../constants'

export default function ProfileCard({
  name, onNameChange,
  avatar, onAvatarChange,
  charName, onCharNameChange,
  gender,
}) {
  const [loading, setLoading] = useState(false)

  async function refresh() {
    setLoading(true)
    try {
      const char = await fetchAvatar(gender)
      onAvatarChange(char.url)
      onCharNameChange(char.name + (char.label ? ` · ${char.label}` : ''))
    } catch {
      onAvatarChange(null)
      onCharNameChange('Unknown')
    } finally {
      setLoading(false)
    }
  }

  // Fetch on first mount, and re-fetch whenever gender changes
  useEffect(() => { refresh() }, [gender])

  return (
    <div className="profile-card">
      <div className="avatar-wrap">
        {loading ? (
          <div className="avatar-spinner" />
        ) : avatar ? (
          <img src={avatar} alt={charName} className="avatar-img" />
        ) : (
          <div className="avatar-fallback">?</div>
        )}
        <button type="button" className="avatar-refresh"
          onClick={refresh} disabled={loading} title="New character">
          ↻
        </button>
      </div>

      <div className="profile-card-info">
        <p className="profile-char-name">{charName || '—'}</p>
        <input
          className="profile-name-input"
          type="text" placeholder="Your display name…"
          value={name} onChange={e => onNameChange(e.target.value)}
          maxLength={32}
        />
        <p className="profile-card-hint">Click ↻ for a new character</p>
      </div>
    </div>
  )
}
