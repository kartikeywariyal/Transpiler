import { useState } from 'react';
import './OutputPanel.css';

const TABS = [
  { id: 'tokens', label: 'Lexical Analysis', icon: '⟨⟩', color: 'var(--accent-cyan)' },
  { id: 'ast', label: 'Syntax Tree', icon: '🌳', color: 'var(--accent-violet)' },
  { id: 'semantic', label: 'Semantic Analysis', icon: '✓', color: 'var(--accent-green)' },
  { id: 'tac', label: 'TAC Generation', icon: '≡', color: 'var(--accent-amber)' },
];

export default function OutputPanel({ result, errors }) {
  const [activeTab, setActiveTab] = useState('tokens');

  const hasData = result && (result.tokens || result.ast || result.semantic || result.tac);

  return (
    <div className="output-panel" id="output-panel">
      {/* Tab bar */}
      <div className="output-tabs">
        {TABS.map(tab => (
          <button
            key={tab.id}
            className={`output-tab ${activeTab === tab.id ? 'active' : ''}`}
            onClick={() => setActiveTab(tab.id)}
            style={{ '--tab-color': tab.color }}
            id={`tab-${tab.id}`}
          >
            <span className="tab-icon">{tab.icon}</span>
            <span className="tab-label">{tab.label}</span>
          </button>
        ))}
      </div>

      {/* Content area */}
      <div className="output-content">
        {errors && errors.length > 0 && (
          <div className="error-banner animate-fade-in">
            <div className="error-icon">✗</div>
            <div className="error-messages">
              {errors.map((err, i) => (
                <div key={i} className="error-item">
                  <span className="error-phase">[{err.phase}]</span> {err.message}
                </div>
              ))}
            </div>
          </div>
        )}

        {!hasData && !errors?.length && (
          <div className="output-empty">
            <div className="empty-icon">
              <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="var(--text-muted)" strokeWidth="1" strokeLinecap="round">
                <polyline points="4 17 10 11 4 5" />
                <line x1="12" y1="19" x2="20" y2="19" />
              </svg>
            </div>
            <p className="empty-text">Run the compiler to see output</p>
            <p className="empty-hint">Click "Run All Phases" or use ⌘+Enter</p>
          </div>
        )}

        {hasData && activeTab === 'tokens' && <TokensView tokens={result.tokens} count={result.tokenCount} />}
        {hasData && activeTab === 'ast' && <ASTView ast={result.ast} astText={result.astText} />}
        {hasData && activeTab === 'semantic' && <SemanticView data={result.semantic} />}
        {hasData && activeTab === 'tac' && <TACView data={result.tac} />}
      </div>
    </div>
  );
}

/* ── Tokens View ─────────────────────────────────────────────── */
function TokensView({ tokens, count }) {
  if (!tokens) return <EmptyPhase phase="Lexer" />;

  const typeColors = {
    KEYWORD: 'var(--accent-violet)',
    IDENTIFIER: 'var(--accent-cyan)',
    INTEGER: 'var(--accent-green)',
    FLOAT_LIT: 'var(--accent-green)',
    CHAR_LIT: 'var(--accent-amber)',
    OPERATOR: '#f472b6',
    PUNCTUATION: 'var(--text-secondary)',
    EOF: 'var(--text-muted)',
  };

  return (
    <div className="phase-content animate-fade-in" id="tokens-view">
      <div className="phase-header">
        <h3>Token Stream</h3>
        <span className="phase-badge">{count} tokens</span>
      </div>
      <div className="tokens-table-wrapper">
        <table className="tokens-table">
          <thead>
            <tr>
              <th>#</th>
              <th>Type</th>
              <th>Value</th>
              <th>Line</th>
            </tr>
          </thead>
          <tbody>
            {tokens.map((tok, i) => (
              <tr key={i} className="token-row" style={{ animationDelay: `${i * 15}ms` }}>
                <td className="token-index">{i + 1}</td>
                <td>
                  <span className="token-type-badge" style={{ color: typeColors[tok.type] || 'var(--text-secondary)', borderColor: typeColors[tok.type] || 'var(--text-secondary)' }}>
                    {tok.type}
                  </span>
                </td>
                <td className="token-value">{tok.value !== null ? String(tok.value) : 'null'}</td>
                <td className="token-line">{tok.line}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

/* ── AST View ────────────────────────────────────────────────── */
function ASTView({ ast, astText }) {
  const [viewMode, setViewMode] = useState('tree');

  if (!ast) return <EmptyPhase phase="Parser" />;

  return (
    <div className="phase-content animate-fade-in" id="ast-view">
      <div className="phase-header">
        <h3>Abstract Syntax Tree</h3>
        <div className="view-toggle">
          <button className={`toggle-btn ${viewMode === 'tree' ? 'active' : ''}`} onClick={() => setViewMode('tree')}>Visual</button>
          <button className={`toggle-btn ${viewMode === 'text' ? 'active' : ''}`} onClick={() => setViewMode('text')}>Text</button>
          <button className={`toggle-btn ${viewMode === 'json' ? 'active' : ''}`} onClick={() => setViewMode('json')}>JSON</button>
        </div>
      </div>

      {viewMode === 'tree' && <ASTTreeView node={ast} depth={0} />}
      {viewMode === 'text' && (
        <pre className="code-output">{astText}</pre>
      )}
      {viewMode === 'json' && (
        <pre className="code-output">{JSON.stringify(ast, null, 2)}</pre>
      )}
    </div>
  );
}

function ASTTreeView({ node, depth }) {
  if (!node) return null;

  const indent = depth * 20;
  const nodeColor = {
    Program: 'var(--accent-violet)',
    VarDeclaration: 'var(--accent-cyan)',
    Assignment: 'var(--accent-cyan)',
    IfStatement: '#f472b6',
    WhileStatement: '#f472b6',
    ForStatement: '#f472b6',
    Block: 'var(--text-secondary)',
    BinaryOp: 'var(--accent-amber)',
    UnaryOp: 'var(--accent-amber)',
    Literal: 'var(--accent-green)',
    Identifier: 'var(--accent-cyan)',
  }[node.type] || 'var(--text-secondary)';

  const getLabel = () => {
    switch (node.type) {
      case 'Program': return 'Program';
      case 'VarDeclaration': return `${node.varType} ${node.name}`;
      case 'Assignment': return `${node.name} =`;
      case 'IfStatement': return 'if';
      case 'WhileStatement': return 'while';
      case 'ForStatement': return 'for';
      case 'Block': return '{ }';
      case 'BinaryOp': return node.op;
      case 'UnaryOp': return node.op;
      case 'Literal': return `${node.value} (${node.litType})`;
      case 'Identifier': return node.name;
      default: return node.type;
    }
  };

  const children = [];
  if (node.statements) children.push(...node.statements.map((s, i) => ({ key: `stmt-${i}`, node: s })));
  if (node.value) children.push({ key: 'value', node: node.value, label: '=' });
  if (node.condition) children.push({ key: 'cond', node: node.condition, label: 'condition' });
  if (node.ifBody) children.push({ key: 'then', node: node.ifBody, label: 'then' });
  if (node.elseBody) children.push({ key: 'else', node: node.elseBody, label: 'else' });
  if (node.body) children.push({ key: 'body', node: node.body, label: 'body' });
  if (node.init) children.push({ key: 'init', node: node.init, label: 'init' });
  if (node.update) children.push({ key: 'update', node: node.update, label: 'update' });
  if (node.left) children.push({ key: 'left', node: node.left });
  if (node.right) children.push({ key: 'right', node: node.right });
  if (node.operand) children.push({ key: 'operand', node: node.operand });

  return (
    <div className="ast-node" style={{ marginLeft: `${indent}px` }}>
      <div className="ast-node-header">
        {depth > 0 && <span className="ast-connector">├─</span>}
        <span className="ast-type-badge" style={{ color: nodeColor, borderColor: nodeColor }}>
          {node.type}
        </span>
        <span className="ast-label">{getLabel()}</span>
        {node.line && <span className="ast-line">L{node.line}</span>}
      </div>
      {children.map(child => (
        <div key={child.key}>
          {child.label && <div className="ast-child-label" style={{ marginLeft: `${indent + 20}px` }}>↳ {child.label}:</div>}
          <ASTTreeView node={child.node} depth={depth + 1} />
        </div>
      ))}
    </div>
  );
}

/* ── Semantic View ───────────────────────────────────────────── */
function SemanticView({ data }) {
  if (!data) return <EmptyPhase phase="Semantic Analyzer" />;

  return (
    <div className="phase-content animate-fade-in" id="semantic-view">
      <div className="phase-header">
        <h3>Semantic Analysis</h3>
        {!data.errors?.length && (
          <span className="phase-badge success">✓ No Errors</span>
        )}
        {data.hasWarnings && (
          <span className="phase-badge warning">⚠ Warnings</span>
        )}
      </div>

      {/* Symbol Table */}
      <div className="semantic-section">
        <h4 className="section-title">Symbol Table</h4>
        {data.symbolTable?.map((scope, i) => (
          <div key={i} className="scope-card">
            <div className="scope-header">{scope.level}</div>
            {scope.entries.length === 0 ? (
              <div className="scope-empty">No variables in this scope</div>
            ) : (
              <table className="symbol-table">
                <thead>
                  <tr>
                    <th>Name</th>
                    <th>Type</th>
                    <th>Line</th>
                  </tr>
                </thead>
                <tbody>
                  {scope.entries.map((entry, j) => (
                    <tr key={j}>
                      <td className="symbol-name">{entry.name}</td>
                      <td><span className="type-badge">{entry.type}</span></td>
                      <td className="symbol-line">{entry.line}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        ))}
      </div>

      {/* Errors / Warnings */}
      {data.errors && data.errors.length > 0 && (
        <div className="semantic-section">
          <h4 className="section-title">Errors & Warnings</h4>
          <div className="semantic-errors">
            {data.errors.map((err, i) => (
              <div key={i} className="semantic-error-item">
                <span className="error-bullet">⚠</span>
                {err}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

/* ── TAC View ────────────────────────────────────────────────── */
function TACView({ data }) {
  if (!data) return <EmptyPhase phase="TAC Generator" />;

  return (
    <div className="phase-content animate-fade-in" id="tac-view">
      <div className="phase-header">
        <h3>Three-Address Code</h3>
        <span className="phase-badge">{data.instructionCount} instructions</span>
      </div>
      <div className="tac-output">
        {data.instructions?.map((line, i) => {
          const isLabel = line.endsWith(':');
          const isJump = line.startsWith('goto') || line.startsWith('if_false');

          return (
            <div
              key={i}
              className={`tac-line ${isLabel ? 'tac-label' : ''} ${isJump ? 'tac-jump' : ''}`}
            >
              <span className="tac-line-num">{String(i + 1).padStart(3, ' ')}</span>
              <span className="tac-instruction">{line}</span>
            </div>
          );
        })}
      </div>
    </div>
  );
}

/* ── Empty Phase Placeholder ─────────────────────────────────── */
function EmptyPhase({ phase }) {
  return (
    <div className="phase-empty">
      <p>Run the <strong>{phase}</strong> phase to see output</p>
    </div>
  );
}
