type FeaturePlaceholderProps = {
  badge: string
  title: string
  description: string
  bullets: string[]
}

export function FeaturePlaceholder({
  badge,
  title,
  description,
  bullets,
}: FeaturePlaceholderProps) {
  return (
    <section className="page-card">
      <span className="page-card__badge">{badge}</span>
      <h2>{title}</h2>
      <p className="page-card__description">{description}</p>
      <ul className="page-card__list">
        {bullets.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </section>
  )
}
