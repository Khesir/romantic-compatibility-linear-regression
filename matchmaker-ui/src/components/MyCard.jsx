import { ACTIVITY_LABEL, COMM_LABEL, GOAL_LABEL, EDU_LABEL, closest } from '../constants'

export default function MyCard({ name, avatar, charName, values, interests, onFindMatches, loading }) {
  const displayName = name.trim() || charName || 'Anonymous'
  const genderLabel = values.gender === 'M' ? 'Male' : 'Female'
  const genderIcon  = values.gender === 'M' ? '♂' : '♀'

  const stats = [
    { label: 'Activity',    value: closest(ACTIVITY_LABEL, values.activity_level)    },
    { label: 'Style',       value: closest(COMM_LABEL,     values.communication_style) },
    { label: 'Looking for', value: closest(GOAL_LABEL,     values.relationship_goal)  },
    { label: 'Education',   value: closest(EDU_LABEL,      values.education_level)    },
    { label: 'Location',    value: `${(values.location_proximity * 100).toFixed(0)}% proximity` },
  ]

  return (
    <div className="my-card">

      {/* ── Hero ── */}
      <div className="my-card-hero">
        {avatar && avatar !== 'loading' ? (
          <img src={avatar} alt={displayName} className="my-card-avatar" />
        ) : (
          <div className="my-card-avatar-fallback">
            {displayName.charAt(0).toUpperCase() || '?'}
          </div>
        )}
        <div className="my-card-hero-overlay">
          <h2 className="my-card-name">{displayName}</h2>
          <div className="my-card-meta">
            <span className="my-card-age">{Math.round(values.age)} yrs</span>
            <span className={`my-card-gender-badge gender-${values.gender.toLowerCase()}`}>
              {genderIcon} {genderLabel}
            </span>
          </div>
          {charName && <p className="my-card-char">as {charName}</p>}
        </div>
      </div>

      {/* ── Stats grid ── */}
      <div className="my-card-body">
        <div className="my-card-stats">
          {stats.map(s => (
            <div className="my-card-stat" key={s.label}>
              <span className="my-card-stat-label">{s.label}</span>
              <span className="my-card-stat-value">{s.value}</span>
            </div>
          ))}
        </div>

        {/* ── Interests ── */}
        {interests.length > 0 && (
          <div className="my-card-interests">
            <p className="my-card-section-label">Interests</p>
            <div className="tag-row">
              {interests.map(tag => (
                <span key={tag} className="tag-pill tag-pill--shared">{tag}</span>
              ))}
            </div>
          </div>
        )}

        {interests.length === 0 && (
          <p className="my-card-no-interests">No interests selected yet — go to Edit Profile to add some.</p>
        )}

        {/* ── CTA ── */}
        <button className="btn-find" onClick={onFindMatches} disabled={loading}>
          {loading ? 'Searching…' : 'Find My Matches'}
        </button>
      </div>
    </div>
  )
}
