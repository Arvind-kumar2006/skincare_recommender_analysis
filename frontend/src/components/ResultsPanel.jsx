import React from 'react';
import RoutineCard from './RoutineCard';

const STEP_ORDER = ['Cleanser', 'Treatment', 'Moisturizer', 'Sun protect'];

function SkeletonCard() {
  return (
    <div className="skeleton-card" aria-hidden="true">
      <div className="skeleton-header">
        <div className="skeleton-pill" />
      </div>
      <div className="skeleton-body">
        <div className="skeleton-line skeleton-line--short" />
        <div className="skeleton-line skeleton-line--long" />
        <div className="skeleton-meta">
          <div className="skeleton-badge" />
          <div className="skeleton-badge" />
          <div className="skeleton-badge" />
        </div>
        <div className="skeleton-line skeleton-line--xs" />
        <div className="skeleton-tags">
          <div className="skeleton-tag" />
          <div className="skeleton-tag" />
          <div className="skeleton-tag" />
        </div>
        <div className="skeleton-btn" />
      </div>
    </div>
  );
}

export default function ResultsPanel({ state, routine, narrative, errorMessage, coldStart, onReset }) {

  if (state === 'idle') {
    return (
      <div className="results-empty">
        <span className="empty-icon">🌿</span>
        <p>Your personalised routine will appear here</p>
        <small>Select your skin type &amp; concerns, then click "Build My Routine"</small>
      </div>
    );
  }

  if (state === 'loading') {
    return (
      <div className="results-loading-panel">
        <div className="loading-header">
          <div className="loading-spinner" role="status" aria-label="Loading" />
          <div>
            <h3>Analysing your skin profile…</h3>
            <p>Matching 1,472 products across ingredients, ratings &amp; allergen preferences.</p>
            {coldStart && (
              <span className="cold-start-note">
                ⏱ Server is waking up — first request can take up to 60 seconds
              </span>
            )}
          </div>
        </div>
        <div className="skeleton-list">
          {STEP_ORDER.map((s) => <SkeletonCard key={s} />)}
        </div>
      </div>
    );
  }

  if (state === 'error') {
    return (
      <div className="error-banner" role="alert">
        <span className="err-icon">⚠️</span>
        <div>
          <strong>Something went wrong</strong>
          <p>{errorMessage ?? 'Unable to reach the recommendation server. Please try again.'}</p>
        </div>
      </div>
    );
  }

  const matchCount = routine
    ? STEP_ORDER.filter((s) => routine[s] && routine[s].status !== 'no_safe_match').length
    : 0;

  return (
    <div className="results-panel">
      <div className="results-summary">
        <h3><span aria-hidden="true">✨</span> Your Routine</h3>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <span className="results-count">{matchCount} / {STEP_ORDER.length} matched</span>
          <button className="reset-btn" onClick={onReset} title="Start over">
            ↺ Reset
          </button>
        </div>
      </div>

      {narrative && (
        <div className="narrative-card" role="region" aria-label="AI summary">
          <div className="narrative-ai-badge" aria-hidden="true">🤖</div>
          <div className="narrative-body">
            <h4>AI Summary</h4>
            <p>{narrative}</p>
          </div>
        </div>
      )}

      {STEP_ORDER.map((step) => {
        const info = routine?.[step];
        if (!info) return null;
        return <RoutineCard key={step} step={step} info={info} />;
      })}
    </div>
  );
}
