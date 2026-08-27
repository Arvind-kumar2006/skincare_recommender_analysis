import React from 'react';

const STEP_META = {
  Cleanser:      { icon: '🫧', colorClass: 'step-cleanser',    number: 1 },
  Treatment:     { icon: '💊', colorClass: 'step-treatment',   number: 2 },
  Moisturizer:   { icon: '💧', colorClass: 'step-moisturizer', number: 3 },
  'Sun protect': { icon: '☀️', colorClass: 'step-sun',         number: 4 },
};

export default function RoutineCard({ step, info }) {
  const meta = STEP_META[step] ?? { icon: '✨', colorClass: 'step-treatment', number: '?' };
  const { status } = info;

  if (status === 'no_safe_match') {
    return (
      <div className="no-match-card">
        <div className="card-header">
          <span className={`step-badge ${meta.colorClass}`}>Step {meta.number} · {step}</span>
          <span className="card-header-icon" aria-hidden="true">{meta.icon}</span>
        </div>
        <div className="no-match-body">
          <span className="no-match-icon" aria-hidden="true">🚫</span>
          <div>
            <h4>No safe match found</h4>
            <p>{info.message}</p>
          </div>
        </div>
      </div>
    );
  }

  const reasons = Array.isArray(info.reasons) ? info.reasons : [];
  const matchPct = Math.round((info.match_score ?? 0) * 100);

  return (
    <div className="routine-card">
      <div className="card-header">
        <span className={`step-badge ${meta.colorClass}`}>Step {meta.number} · {step}</span>
        <span className="card-header-icon" aria-hidden="true">{meta.icon}</span>
        {status === 'relaxed_budget' && (
          <span
            className="status-relaxed"
            title={`No product met your budget — showing closest safe option at $${info.price}`}
          >
            ⚡ Budget relaxed · ${info.price}
          </span>
        )}
      </div>

      <div className="card-body">
        <p className="product-brand">{info.brand}</p>
        <p className="product-name">{info.name}</p>

        <div className="product-meta">
          <span className="rating-badge" title="Product rating">⭐ {info.rank?.toFixed(1)}</span>
          <span className="price-badge">${info.price}</span>
          {info.skin_type_confirmed && (
            <span className="skin-confirmed-badge" title="This product is explicitly listed for your skin type">
              ✓ Skin type confirmed
            </span>
          )}
          <span className="match-score-badge" title="How well this product matches your concerns">
            {matchPct}% match
          </span>
        </div>

        <div className="why-section">
          <p className="why-label">Why this product?</p>
          {reasons.length > 0 ? (
            <div className="ingredient-tags">
              {reasons.map((r) => (
                <span key={r} className="ingredient-tag">{r}</span>
              ))}
            </div>
          ) : (
            <p className="no-reasons">
              No concern-matched ingredients found in this category — showing highest-rated safe option.
            </p>
          )}
        </div>

        <a href={info.buy_link} target="_blank" rel="noopener noreferrer" className="shop-btn">
          Shop on Nykaa <span aria-hidden="true">↗</span>
        </a>
      </div>
    </div>
  );
}
