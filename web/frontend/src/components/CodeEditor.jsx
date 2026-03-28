import { useRef, useEffect, useCallback } from 'react';
import './CodeEditor.css';

const DEFAULT_CODE = `/*
 * Test Program for the C-Subset Transpiler
 * Exercises: variables, arithmetic, if/else, while, for
 */
int a = 10;
int b = 20;
float pi = 3.14;
int max = 0;

// If-else: find the maximum of a and b
if (a > b) {
    max = a;
} else {
    max = b;
}

// While loop: count down from max
int count = max;
while (count > 0) {
    count = count - 1;
}

// For loop: compute sum of 1 to 5
int sum = 0;
int i = 0;
for (i = 1; i <= 5; i = i + 1) {
    sum = sum + i;
}`;

export default function CodeEditor({ code, setCode, onCompile, onCompilePhase, isCompiling }) {
  const textareaRef = useRef(null);
  const lineNumbersRef = useRef(null);

  // Initialize with default code if empty
  useEffect(() => {
    if (!code) {
      setCode(DEFAULT_CODE);
    }
  }, []);

  const lineCount = (code || '').split('\n').length;

  const syncScroll = useCallback(() => {
    if (textareaRef.current && lineNumbersRef.current) {
      lineNumbersRef.current.scrollTop = textareaRef.current.scrollTop;
    }
  }, []);

  const handleKeyDown = (e) => {
    // Tab support
    if (e.key === 'Tab') {
      e.preventDefault();
      const start = e.target.selectionStart;
      const end = e.target.selectionEnd;
      const newValue = code.substring(0, start) + '    ' + code.substring(end);
      setCode(newValue);
      requestAnimationFrame(() => {
        e.target.selectionStart = e.target.selectionEnd = start + 4;
      });
    }
    // Ctrl/Cmd + Enter to compile
    if ((e.metaKey || e.ctrlKey) && e.key === 'Enter') {
      e.preventDefault();
      onCompile();
    }
  };

  return (
    <div className="code-editor" id="code-editor">
      <div className="editor-header">
        <div className="editor-title">
          <div className="editor-dot red" />
          <div className="editor-dot yellow" />
          <div className="editor-dot green" />
          <span className="editor-filename">source.c</span>
        </div>
        <div className="editor-actions">
          <button
            className="btn btn-compile"
            onClick={onCompile}
            disabled={isCompiling}
            id="compile-all-btn"
          >
            {isCompiling ? (
              <>
                <div className="btn-spinner" />
                Compiling
              </>
            ) : (
              <>
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                  <polygon points="5 3 19 12 5 21 5 3" />
                </svg>
                Run All Phases
              </>
            )}
          </button>
        </div>
      </div>

      <div className="editor-body">
        <div className="line-numbers" ref={lineNumbersRef}>
          {Array.from({ length: lineCount }, (_, i) => (
            <div key={i + 1} className="line-number">{i + 1}</div>
          ))}
        </div>
        <textarea
          ref={textareaRef}
          className="editor-textarea"
          value={code || ''}
          onChange={(e) => setCode(e.target.value)}
          onScroll={syncScroll}
          onKeyDown={handleKeyDown}
          spellCheck={false}
          autoCapitalize="off"
          autoComplete="off"
          autoCorrect="off"
          placeholder="// Paste your C source code here..."
          id="source-code-input"
        />
      </div>

      <div className="editor-footer">
        <span className="editor-info">{lineCount} lines · {(code || '').length} chars</span>
        <span className="editor-hint">⌘+Enter to compile</span>
      </div>

      <div className="phase-buttons">
        <button className="btn btn-phase" onClick={() => onCompilePhase('lexer')} disabled={isCompiling} id="run-lexer-btn">
          <span className="phase-dot" style={{ background: 'var(--accent-cyan)' }} />
          Lexer
        </button>
        <button className="btn btn-phase" onClick={() => onCompilePhase('parser')} disabled={isCompiling} id="run-parser-btn">
          <span className="phase-dot" style={{ background: 'var(--accent-violet)' }} />
          Parser
        </button>
        <button className="btn btn-phase" onClick={() => onCompilePhase('semantic')} disabled={isCompiling} id="run-semantic-btn">
          <span className="phase-dot" style={{ background: 'var(--accent-green)' }} />
          Semantic
        </button>
        <button className="btn btn-phase" onClick={() => onCompilePhase('tac')} disabled={isCompiling} id="run-tac-btn">
          <span className="phase-dot" style={{ background: 'var(--accent-amber)' }} />
          TAC
        </button>
      </div>
    </div>
  );
}
