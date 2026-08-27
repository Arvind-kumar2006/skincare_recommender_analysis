import React from 'react';

const CONCERNS = [
  { key: 'acne',                 label: 'Acne',         icon: '🫧' },
  { key: 'dullness',             label: 'Dullness',     icon: '✨' },
  { key: 'dryness',              label: 'Dryness',      icon: '💧' },
  { key: 'anti_aging',           label: 'Anti-Aging',   icon: '🌸' },
  { key: 'sensitivity_soothing', label: 'Sensitivity',  icon: '🍃' },
];

const SKIN_TYPES = ['Combination', 'Dry', 'Normal', 'Oily', 'Sensitive'];

const ALLERGEN_OPTIONS = [
  { label: 'Fragrance',      keys: ['fragrance', 'essential_oils', 'fragrance_allergens_eu'] },
  { label: 'Sulfates',       keys: ['sulfates'] },
  { label: 'Parabens',       keys: ['parabens'] },
  { label: 'Drying Alcohol', keys: ['drying_alcohol'] },
];

export default function InputForm({
  skinType,
  concerns,
  activeAllergenUiKeys,
  budget,
  onSkinTypeChange,
  onConcernsChange,
  onAllergensChange,
  onBudgetChange,
  onSubmit,
  loading,
}) {
  const noConcerns = concerns.length === 0;
  const budgetNum = Number(budget);
  const showBudgetWarning = budget && budgetNum > 0 && budgetNum < 20;

  function toggleConcern(key) {
    onConcernsChange(
      concerns.includes(key) ? concerns.filter((c) => c !== key) : [...concerns, key]
    );
  }

  function toggleAllergen(uiKey) {
    onAllergensChange(
      activeAllergenUiKeys.includes(uiKey)
        ? activeAllergenUiKeys.filter((k) => k !== uiKey)
        : [...activeAllergenUiKeys, uiKey]
    );
  }

  function handleSubmit(e) {
    e.preventDefault();
    if (noConcerns) return;
    onSubmit();
  }

  return (
    <div className="card form-card">
      <h2>
        <span className="icon">🧴</span>
        Build Your Routine
      </h2>

      <form onSubmit={handleSubmit}>
        <div className="field-group">
          <span className="field-label">Your Skin Type</span>
          <div className="skin-pills">
            {SKIN_TYPES.map((type) => (
              <button
                key={type}
                type="button"
                className={`skin-pill${skinType === type ? ' active' : ''}`}
                onClick={() => onSkinTypeChange(skinType === type ? null : type)}
                aria-pressed={skinType === type}
              >
                {type}
              </button>
            ))}
          </div>
        </div>

        <div className="field-group">
          <span className="field-label">Your Concerns *</span>
          <div className="concern-grid">
            {CONCERNS.map(({ key, label, icon }) => {
              const checked = concerns.includes(key);
              return (
                <label
                  key={key}
                  className={`concern-card${checked ? ' checked' : ''}`}
                  htmlFor={`concern-${key}`}
                >
                  <input
                    id={`concern-${key}`}
                    type="checkbox"
                    checked={checked}
                    onChange={() => toggleConcern(key)}
                  />
                  <span className="concern-icon" aria-hidden="true">{icon}</span>
                  <span className="concern-label">{label}</span>
                  <span className="concern-check" aria-hidden="true">{checked && '✓'}</span>
                </label>
              );
            })}
          </div>
          {noConcerns && (
            <p className="validation-hint" role="alert">
              ⚠ Select at least one concern to continue
            </p>
          )}
        </div>

        <div className="field-group">
          <span className="field-label">Avoid Allergens</span>
          <div className="allergen-chips">
            {ALLERGEN_OPTIONS.map(({ label }) => {
              const active = activeAllergenUiKeys.includes(label);
              return (
                <button
                  key={label}
                  type="button"
                  className={`allergen-chip${active ? ' active' : ''}`}
                  onClick={() => toggleAllergen(label)}
                  aria-pressed={active}
                >
                  {label}
                </button>
              );
            })}
          </div>
        </div>

        <div className="field-group">
          <label className="field-label" htmlFor="budget-input">
            Max Price Per Product
          </label>
          <div className="budget-input-wrap">
            <span className="budget-prefix">$</span>
            <input
              id="budget-input"
              type="number"
              className={`budget-input${showBudgetWarning ? ' budget-input--warn' : ''}`}
              placeholder="No limit"
              min="1"
              max="9999"
              value={budget}
              onChange={(e) => onBudgetChange(e.target.value)}
            />
          </div>
          {showBudgetWarning && (
            <p className="budget-hint">
              ⚡ Very few products under ${budgetNum} — results may show nearest price instead
            </p>
          )}
        </div>

        <button
          type="submit"
          className="submit-btn"
          disabled={loading || noConcerns}
          aria-busy={loading}
        >
          {loading ? (
            <><span style={{ fontSize: '.9rem' }}>⏳</span> Building…</>
          ) : (
            <>Build My Routine <span className="btn-arrow">→</span></>
          )}
        </button>
      </form>
    </div>
  );
}

export { ALLERGEN_OPTIONS };
