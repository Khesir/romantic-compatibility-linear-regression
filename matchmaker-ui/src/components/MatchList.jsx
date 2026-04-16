import MatchCard from './MatchCard'

export default function MatchList({ matches, loading, tau }) {
  if (loading) {
    return (
      <div className="match-spinner">
        <div className="spinner" />
      </div>
    )
  }

  if (matches === null) {
    return (
      <div className="match-empty">
        <span className="icon">💘</span>
        <p>Fill in your profile on the left and click <strong>Find Matches</strong> to see your top-5 compatible users.</p>
      </div>
    )
  }

  if (matches.length === 0) {
    return (
      <p className="match-no-results">
        No candidates scored above the {(tau * 100).toFixed(0)}% threshold.<br />
        Try lowering <strong>τ</strong> in your profile.
      </p>
    )
  }

  return (
    <div className="match-cards-grid">
      {matches.map((m, i) => (
        <MatchCard key={m.user_id} rank={i + 1} match={m} />
      ))}
    </div>
  )
}
