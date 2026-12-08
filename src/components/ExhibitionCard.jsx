function ExhibitionCard({ exhibition, onClick }) {
  const isDraft = exhibition.status === '임시저장'

  return (
    <div className="ex-card" onClick={onClick}>
      <div className="ex-thumb" style={{ background: exhibition.cover }} />
      <div className="ex-info">
        <span className={isDraft ? 'badge draft' : 'badge'}>
          {exhibition.status}
        </span>
        <div className="ex-title">{exhibition.title}</div>
        <div className="ex-meta">
          {exhibition.startDate
            ? `${exhibition.startDate} ~ ${exhibition.endDate}`
            : '기간 미정'}
        </div>
        <div className="ex-meta">
          {exhibition.artworkCount != null ? `작품 ${exhibition.artworkCount}점 · ` : ''}♡ {exhibition.likeCount}
        </div>
      </div>
    </div>
  )
}

export default ExhibitionCard
