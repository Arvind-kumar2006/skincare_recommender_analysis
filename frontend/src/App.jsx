import { useState, useRef, useEffect } from 'react';
import { getRoutine, pingHealth } from './api';
import InputForm, { ALLERGEN_OPTIONS } from './components/InputForm';
import ResultsPanel from './components/ResultsPanel';

const COLD_START_THRESHOLD_MS = 8000;

export default function App() {
  const [skinType, setSkinType] = useState(null);
  const [concerns, setConcerns] = useState([]);
  const [activeAllergenUiKeys, setActiveAllergenUiKeys] = useState([]);
  const [budget, setBudget] = useState('');

  const [uiState, setUiState] = useState('idle');
  const [routine, setRoutine] = useState(null);
  const [narrative, setNarrative] = useState(null);
  const [errorMessage, setErrorMessage] = useState(null);
  const [coldStart, setColdStart] = useState(false);

  const coldStartTimer = useRef(null);
  const resultsRef = useRef(null);

  useEffect(() => {
    pingHealth().catch(() => {});
  }, []);

  function buildBackendAllergens() {
    const keys = [];
    for (const uiKey of activeAllergenUiKeys) {
      const option = ALLERGEN_OPTIONS.find((o) => o.label === uiKey);
      if (option) keys.push(...option.keys);
    }
    return [...new Set(keys)];
  }

  function handleReset() {
    setSkinType(null);
    setConcerns([]);
    setActiveAllergenUiKeys([]);
    setBudget('');
    setUiState('idle');
    setRoutine(null);
    setNarrative(null);
    setErrorMessage(null);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  async function handleSubmit() {
    if (concerns.length === 0) return;

    setUiState('loading');
    setRoutine(null);
    setNarrative(null);
    setErrorMessage(null);
    setColdStart(false);

    coldStartTimer.current = setTimeout(() => setColdStart(true), COLD_START_THRESHOLD_MS);

    const payload = {
      skin_type: skinType ?? null,
      concerns,
      avoid_allergens: buildBackendAllergens(),
      budget_max: budget ? Number(budget) : null,
    };

    try {
      const data = await getRoutine(payload);
      setRoutine(data.routine);
      setNarrative(data.narrative ?? null);
      setUiState('done');
      setTimeout(() => resultsRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 80);
    } catch (err) {
      setErrorMessage(err.message);
      setUiState('error');
    } finally {
      clearTimeout(coldStartTimer.current);
      setColdStart(false);
    }
  }

  return (
    <div className="app-wrapper">
      <header className="app-header">
        <h1 className="app-logo">
          <span aria-hidden="true">🌿</span>
          Skincare Routine Recommender
        </h1>
        <p className="app-tagline">
          Personalised 4-step routines matched to your skin — ingredient-aware &amp; allergen-safe
        </p>
      </header>

      <main className="app-body">
        <InputForm
          skinType={skinType}
          concerns={concerns}
          activeAllergenUiKeys={activeAllergenUiKeys}
          budget={budget}
          onSkinTypeChange={setSkinType}
          onConcernsChange={setConcerns}
          onAllergensChange={setActiveAllergenUiKeys}
          onBudgetChange={setBudget}
          onSubmit={handleSubmit}
          loading={uiState === 'loading'}
        />

        <div ref={resultsRef}>
          <ResultsPanel
            state={uiState}
            routine={routine}
            narrative={narrative}
            errorMessage={errorMessage}
            coldStart={coldStart}
            onReset={handleReset}
          />
        </div>
      </main>

      <footer className="app-footer">
        <p>
          Based on the{' '}
          <a
            href="https://www.kaggle.com/datasets/kingabzpro/cosmetics-datasets"
            target="_blank"
            rel="noopener noreferrer"
            style={{ color: 'var(--plum)' }}
          >
            Cosmetics Datasets
          </a>{' '}
          by kingabzpro on Kaggle &nbsp;·&nbsp; Shop links are Nykaa search links, not verified deep links &nbsp;·&nbsp;
          Always patch-test new products
        </p>
      </footer>
    </div>
  );
}
