import { useEffect } from 'react'
import ProfileCard from './ProfileCard'

const ACTIVITY_OPTIONS = [
  { label: 'Sedentary',         value: 1  },
  { label: 'Lightly Active',    value: 3  },
  { label: 'Moderately Active', value: 5  },
  { label: 'Active',            value: 7  },
  { label: 'Very Athletic',     value: 10 },
]

const COMM_OPTIONS = [
  { label: 'Very Introverted', value: 1  },
  { label: 'Introverted',      value: 3  },
  { label: 'Ambivert',         value: 5  },
  { label: 'Extroverted',      value: 7  },
  { label: 'Very Extroverted', value: 10 },
]

const GOAL_OPTIONS = [
  { label: 'Casual Dating',     value: 1 },
  { label: 'Friendship',        value: 2 },
  { label: 'Open Relationship', value: 3 },
  { label: 'Long-term',         value: 4 },
  { label: 'Marriage',          value: 5 },
]

const EDU_OPTIONS = [
  { label: 'High School',  value: 1 },
  { label: 'Some College', value: 2 },
  { label: "Bachelor's",   value: 3 },
  { label: "Master's",     value: 4 },
  { label: 'Doctorate',    value: 5 },
]

const GENDER_OPTIONS      = [{ label: 'Male', value: 'M' }, { label: 'Female', value: 'F' }]
const GENDER_PREF_OPTIONS = [{ label: 'Men', value: 'M' }, { label: 'Women', value: 'F' }, { label: 'Everyone', value: 'both' }]

export default function ProfileForm({
  name, onNameChange,
  avatar, onAvatarChange,
  charName, onCharNameChange,
  values, onValuesChange,
  interests, onInterestsChange,
  tau, onTauChange,
  onSubmit, loading,
  allTags, onAllTagsLoad,
}) {
  // Fetch tag vocabulary once; bubble up so MyCard can display them too
  useEffect(() => {
    if (allTags && allTags.length > 0) return
    fetch('/api/tags')
      .then(r => r.json())
      .then(d => onAllTagsLoad?.(d.tags))
      .catch(() => {})
  }, [])

  function set(key, raw) {
    onValuesChange(v => ({ ...v, [key]: typeof raw === 'string' ? parseFloat(raw) : raw }))
  }

  function setStr(key, val) {
    onValuesChange(v => ({ ...v, [key]: val }))
  }

  function toggleTag(tag) {
    onInterestsChange(prev =>
      prev.includes(tag) ? prev.filter(t => t !== tag) : [...prev, tag]
    )
  }

  function handleSubmit(e) {
    e.preventDefault()
    onSubmit()
  }

  return (
    <form className="profile-form" onSubmit={handleSubmit}>

      {/* ── Anime profile card ── */}
      <ProfileCard
        name={name}       onNameChange={onNameChange}
        avatar={avatar}   onAvatarChange={onAvatarChange}
        charName={charName} onCharNameChange={onCharNameChange}
      />

      <div className="form-divider" />

      {/* ── Gender ── */}
      <div className="field">
        <label className="field-label">I am</label>
        <div className="option-group">
          {GENDER_OPTIONS.map(o => (
            <button key={o.value} type="button"
              className={`option-btn ${values.gender === o.value ? 'option-btn--on' : ''}`}
              onClick={() => setStr('gender', o.value)}
            >{o.label}</button>
          ))}
        </div>
      </div>

      {/* ── Gender Preference ── */}
      <div className="field">
        <label className="field-label">Interested in</label>
        <div className="option-group">
          {GENDER_PREF_OPTIONS.map(o => (
            <button key={o.value} type="button"
              className={`option-btn ${values.gender_preference === o.value ? 'option-btn--on' : ''}`}
              onClick={() => setStr('gender_preference', o.value)}
            >{o.label}</button>
          ))}
        </div>
      </div>

      {/* ── Age ── */}
      <div className="field">
        <label className="field-label">Age</label>
        <input className="text-input" type="number" min={18} max={60}
          value={values.age} onChange={e => set('age', e.target.value)} />
      </div>

      {/* ── Activity Level ── */}
      <div className="field">
        <label className="field-label">Activity Level</label>
        <div className="option-group">
          {ACTIVITY_OPTIONS.map(o => (
            <button key={o.value} type="button"
              className={`option-btn ${values.activity_level === o.value ? 'option-btn--on' : ''}`}
              onClick={() => set('activity_level', o.value)}
            >{o.label}</button>
          ))}
        </div>
      </div>

      {/* ── Location Proximity ── */}
      <div className="field">
        <div className="field-header">
          <span className="field-label">Location Preference</span>
          <span className="field-value">{(values.location_proximity * 100).toFixed(0)}%</span>
        </div>
        <input type="range" min={0} max={1} step={0.01}
          value={values.location_proximity}
          onChange={e => set('location_proximity', e.target.value)} />
        <div className="slider-labels">
          <span>Long distance OK</span>
          <span>Same city only</span>
        </div>
      </div>

      {/* ── Communication Style ── */}
      <div className="field">
        <label className="field-label">Communication Style</label>
        <div className="option-group">
          {COMM_OPTIONS.map(o => (
            <button key={o.value} type="button"
              className={`option-btn ${values.communication_style === o.value ? 'option-btn--on' : ''}`}
              onClick={() => set('communication_style', o.value)}
            >{o.label}</button>
          ))}
        </div>
      </div>

      {/* ── Relationship Goal ── */}
      <div className="field">
        <label className="field-label">Looking For</label>
        <select className="select-input" value={values.relationship_goal}
          onChange={e => set('relationship_goal', e.target.value)}>
          {GOAL_OPTIONS.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
        </select>
      </div>

      {/* ── Education ── */}
      <div className="field">
        <label className="field-label">Education</label>
        <select className="select-input" value={values.education_level}
          onChange={e => set('education_level', e.target.value)}>
          {EDU_OPTIONS.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
        </select>
      </div>

      {/* ── Interests ── */}
      <div className="field">
        <div className="field-header">
          <span className="field-label">Interests</span>
          <span className="field-value tag-count">{interests.length} / {(allTags ?? []).length}</span>
        </div>
        <p className="field-hint">Tap to select — shared tags boost your score.</p>
        <div className="tag-grid">
          {(allTags ?? []).map(tag => (
            <button key={tag} type="button"
              className={`tag-chip ${interests.includes(tag) ? 'tag-chip--on' : ''}`}
              onClick={() => toggleTag(tag)}
            >{tag}</button>
          ))}
        </div>
      </div>

      {/* ── Threshold ── */}
      <hr className="tau-divider" />
      <div className="field">
        <div className="field-header">
          <span className="field-label tau-label">
            Compatibility Threshold
            <span className="tau-tooltip"
              title="Only users who score at or above this percentage are shown. Lower it if you get no results."> ?</span>
          </span>
          <span className="field-value tau-value">{(tau * 100).toFixed(0)}%</span>
        </div>
        <input type="range" min={0} max={1} step={0.05}
          value={tau} onChange={e => onTauChange(parseFloat(e.target.value))} />
        <div className="slider-labels"><span>Show everyone</span><span>Perfect only</span></div>
        <p className="tau-hint">Showing candidates &ge; {(tau * 100).toFixed(0)}% compatible</p>
      </div>

      <button className="btn-find" type="submit" disabled={loading}>
        {loading ? 'Searching…' : 'Find Matches'}
      </button>
    </form>
  )
}
