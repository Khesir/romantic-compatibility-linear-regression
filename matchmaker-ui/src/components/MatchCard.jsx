import { useEffect, useState } from 'react'
import { ACTIVITY_LABEL, COMM_LABEL, GOAL_LABEL, EDU_LABEL, closest, fetchAvatar, generateName } from '../constants'

export default function MatchCard({ rank, match }) {
  const { user_id, score, features, interests = [], shared_interests = [], gender = 'M' } = match

  const [imgUrl,     setImgUrl]     = useState(null)
  const [imgLabel,   setImgLabel]   = useState('')
  const [imgLoading, setImgLoading] = useState(true)

  useEffect(() => {
    let cancelled = false
    setImgLoading(true)
    fetchAvatar(gender).then(char => {
      if (!cancelled) { setImgUrl(char.url); setImgLabel(char.label ?? ''); setImgLoading(false) }
    }).catch(() => {
      if (!cancelled) { setImgUrl(null); setImgLabel(''); setImgLoading(false) }
    })
    return () => { cancelled = true }
  }, [gender])

  const pct         = (score * 100).toFixed(1)
  const sharedSet   = new Set(shared_interests)
  const genderLabel = gender === 'M' ? 'Male'   : 'Female'
  const genderIcon  = gender === 'M' ? '♂'      : '♀'

  const f = features   // shorthand

  const stats = [
    { label: 'Activity',    value: closest(ACTIVITY_LABEL, f['Activity Level'])    },
    { label: 'Style',       value: closest(COMM_LABEL,     f['Communication Style']) },
    { label: 'Looking for', value: closest(GOAL_LABEL,     f['Relationship Goal'])  },
    { label: 'Education',   value: closest(EDU_LABEL,      f['Education Level'])    },
    { label: 'Location',    value: `${(f['Location Proximity'] * 100).toFixed(0)}% proximity` },
  ]

  return (
    <div className="match-card-v2">

      {/* ── Hero (avatar + overlay) ── */}
      <div className="my-card-hero">
        {imgLoading ? (
          <div className="avatar-spinner my-card-avatar" />
        ) : imgUrl ? (
          <img src={imgUrl} alt={`User ${user_id}`} className="my-card-avatar" />
        ) : (
          <div className="avatar-fallback my-card-avatar">?</div>
        )}

        {/* Rank badge top-left */}
        <div className="mc-rank-badge">#{rank}</div>

        {/* Score badge top-right */}
        <div className="mc-score-badge">{pct}%</div>

        <div className="my-card-hero-overlay">
          <h3 className="my-card-name">{generateName(user_id)}</h3>
          <p className="my-card-userid">User #{user_id}{imgLabel ? ` · ${imgLabel}` : ''}</p>
          <div className="my-card-meta">
            <span className="my-card-age">{Math.round(f['Age'])} yrs</span>
            <span className={`my-card-gender-badge gender-${gender.toLowerCase()}`}>
              {genderIcon} {genderLabel}
            </span>
          </div>
        </div>
      </div>

      {/* ── Score bar ── */}
      <div className="mc-score-bar">
        <div className="mc-score-fill" style={{ width: `${pct}%` }} />
      </div>

      {/* ── Body ── */}
      <div className="my-card-body">
        <div className="my-card-stats">
          {stats.map(s => (
            <div className="my-card-stat" key={s.label}>
              <span className="my-card-stat-label">{s.label}</span>
              <span className="my-card-stat-value">{s.value}</span>
            </div>
          ))}
        </div>

        {/* Interest tags */}
        {interests.length > 0 && (
          <div className="my-card-interests">
            <p className="my-card-section-label">
              Interests
              {shared_interests.length > 0 && (
                <span style={{ color: '#e879f9', marginLeft: '0.4rem' }}>
                  · {shared_interests.length} shared
                </span>
              )}
            </p>
            <div className="tag-row">
              {interests.map(tag => (
                <span
                  key={tag}
                  className={`tag-pill ${sharedSet.has(tag) ? 'tag-pill--shared' : ''}`}
                >
                  {tag}
                </span>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
