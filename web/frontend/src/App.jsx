import { useState, useCallback } from 'react';
import Navbar from './components/Navbar';
import CodeEditor from './components/CodeEditor';
import OutputPanel from './components/OutputPanel';
import './App.css';

const API_URL = 'http://localhost:5001/api';

export default function App() {
  const [code, setCode] = useState('');
  const [result, setResult] = useState(null);
  const [errors, setErrors] = useState(null);
  const [isCompiling, setIsCompiling] = useState(false);

  const compile = useCallback(async (phase = 'all') => {
    if (!code.trim()) {
      setErrors([{ phase: 'input', message: 'Please enter some source code first.' }]);
      return;
    }

    setIsCompiling(true);
    setErrors(null);

    try {
      const response = await fetch(`${API_URL}/compile`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ code, phase }),
      });

      const data = await response.json();

      if (data.success) {
        setResult(prev => ({
          ...prev,
          ...data,
        }));
        setErrors(null);
      } else {
        // Still update whatever partial results we got
        setResult(prev => ({
          ...prev,
          ...data,
        }));
        setErrors(data.errors);
      }
    } catch (err) {
      setErrors([{
        phase: 'network',
        message: `Could not connect to backend. Is the server running on ${API_URL}?`,
      }]);
    } finally {
      setIsCompiling(false);
    }
  }, [code]);

  const compileAll = useCallback(() => compile('all'), [compile]);
  const compilePhase = useCallback((phase) => compile(phase), [compile]);

  return (
    <div className="app">
      <Navbar isCompiling={isCompiling} />

      <main className="app-main">
        <div className="app-grid">
          <section className="editor-section" aria-label="Source Code Editor">
            <CodeEditor
              code={code}
              setCode={setCode}
              onCompile={compileAll}
              onCompilePhase={compilePhase}
              isCompiling={isCompiling}
            />
          </section>

          <section className="output-section" aria-label="Compiler Output">
            <OutputPanel result={result} errors={errors} />
          </section>
        </div>
      </main>

      <footer className="app-footer">
        <p>Built with Python • Express.js • React — C-Subset Compiler Visualization</p>
      </footer>
    </div>
  );
}
