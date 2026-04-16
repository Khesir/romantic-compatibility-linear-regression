import { useState, useEffect } from 'react'
import ProfileForm from './components/ProfileForm'
import MatchList   from './components/MatchList'
import MyCard      from './components/MyCard'
import './App.css'

const FORM_DEFAULTS = {
  age: 25, activity_level: 5, location_proximity: 0.5,
  communication_style: 5, relationship_goal: 3,
  education_level: 3, gender: 'M', gender_preference: 'both',
}

export default function App() {
  // ── shared profile state (used by both form + MyCard) ──────────
  const [name,      setName]      = useState('')
  const [avatar,    setAvatar]    = useState(null)
  const [charName,  setCharName]  = useState('')
  const [values,    setValues]    = useState(FORM_DEFAULTS)
  const [interests, setInterests] = useState([])
  const [tau,       setTau]       = useState(0.60)
  const [allTags,   setAllTags]   = useState([])

  // ── match results ───────────────────────────────────────────────
  const [matches,  setMatches]  = useState(null)
  const [loading,  setLoading]  = useState(false)
  const [error,    setError]    = useState(null)
  const [lastTau,  setLastTau]  = useState(0.60)

  // ── left-panel tab ──────────────────────────────────────────────
  const [activeTab, setActiveTab] = useState('form')   // 'form' | 'card'

  async function handleSubmit() {
    setLoading(true)
    setError(null)
    setLastTau(tau)
    try {
      const res = await fetch('/api/match', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ...values, interests, tau }),
      })
      if (!res.ok) {
        const data = await res.json()
        throw new Error(data.detail ?? `Server error ${res.status}`)
      }
      const data = await res.json()
      setMatches(data.matches)
    } catch (err) {
      setError(err.message)
      setMatches([])
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="app">
      <header className="app-header">
        <h1>Compatibility Matchmaker</h1>
        <p className="app-subtitle">Linear Regression Scoring Engine</p>
      </header>

      <main className="app-body">
        {/* ── Left panel ── */}
        <section className="panel panel-left">
          <div className="tab-bar">
            <button
              className={`tab-btn ${activeTab === 'form' ? 'tab-btn--active' : ''}`}
              onClick={() => setActiveTab('form')}
            >
              Edit Profile
            </button>
            <button
              className={`tab-btn ${activeTab === 'card' ? 'tab-btn--active' : ''}`}
              onClick={() => setActiveTab('card')}
            >
              My Card
            </button>
          </div>

          {activeTab === 'form' ? (
            <ProfileForm
              name={name}           onNameChange={setName}
              avatar={avatar}       onAvatarChange={setAvatar}
              charName={charName}   onCharNameChange={setCharName}
              values={values}       onValuesChange={setValues}
              interests={interests} onInterestsChange={setInterests}
              tau={tau}             onTauChange={setTau}
              allTags={allTags}     onAllTagsLoad={setAllTags}
              onSubmit={handleSubmit}
              loading={loading}
            />
          ) : (
            <MyCard
              name={name}
              avatar={avatar}
              charName={charName}
              values={values}
              interests={interests}
              onFindMatches={handleSubmit}
              loading={loading}
            />
          )}
        </section>

        {/* ── Right panel ── */}
        <section className="panel panel-right">
          <h2>Top Matches</h2>
          {error && <div className="error-banner">{error}</div>}
          <MatchList matches={matches} loading={loading} tau={lastTau} />
        </section>
      </main>
    </div>
  )
}
