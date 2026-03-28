/**
 * ═══════════════════════════════════════════════════════════
 * EXPRESS.JS BACKEND — C-Subset Transpiler Web API
 * ═══════════════════════════════════════════════════════════
 * 
 * Spawns the Python compiler as a child process, passes
 * source code via stdin, and returns structured JSON output.
 * 
 * Endpoints:
 *   POST /api/compile  — { code, phase } → compiler JSON output
 */

const express = require('express');
const cors = require('cors');
const { spawn } = require('child_process');
const path = require('path');

const app = express();
const PORT = process.env.PORT || 5001;

// Path to the compiler directory
const COMPILER_DIR = path.resolve(__dirname, '../../compiler');
const API_SCRIPT = path.join(COMPILER_DIR, 'api.py');

// Middleware
app.use(cors());
app.use(express.json({ limit: '1mb' }));

/**
 * POST /api/compile
 * 
 * Body: { code: string, phase: 'lexer' | 'parser' | 'semantic' | 'tac' | 'all' }
 * Returns: JSON output from the Python compiler pipeline
 */
app.post('/api/compile', (req, res) => {
    const { code, phase = 'all' } = req.body;

    if (!code || !code.trim()) {
        return res.status(400).json({
            success: false,
            errors: [{ phase: 'input', message: 'No source code provided' }]
        });
    }

    const validPhases = ['lexer', 'parser', 'semantic', 'tac', 'all'];
    if (!validPhases.includes(phase)) {
        return res.status(400).json({
            success: false,
            errors: [{ phase: 'input', message: `Invalid phase: ${phase}. Must be one of: ${validPhases.join(', ')}` }]
        });
    }

    // Spawn Python process
    const python = spawn('python3', [API_SCRIPT, '--phase', phase], {
        cwd: COMPILER_DIR,
        timeout: 10000  // 10 second timeout
    });

    let stdout = '';
    let stderr = '';

    python.stdout.on('data', (data) => {
        stdout += data.toString();
    });

    python.stderr.on('data', (data) => {
        stderr += data.toString();
    });

    // Send source code via stdin
    python.stdin.write(code);
    python.stdin.end();

    python.on('close', (exitCode) => {
        if (exitCode !== 0 && !stdout.trim()) {
            return res.status(500).json({
                success: false,
                errors: [{ 
                    phase: 'system', 
                    message: stderr || `Python process exited with code ${exitCode}` 
                }]
            });
        }

        try {
            const result = JSON.parse(stdout);
            res.json(result);
        } catch (e) {
            res.status(500).json({
                success: false,
                errors: [{ 
                    phase: 'system', 
                    message: `Failed to parse compiler output: ${e.message}`,
                    raw: stdout.substring(0, 500)
                }]
            });
        }
    });

    python.on('error', (err) => {
        res.status(500).json({
            success: false,
            errors: [{ 
                phase: 'system', 
                message: `Failed to start Python: ${err.message}. Ensure python3 is installed.`
            }]
        });
    });
});

// Health check
app.get('/api/health', (req, res) => {
    res.json({ status: 'ok', timestamp: new Date().toISOString() });
});

// -----------------------------------------------------------------
// PRODUCTION SETUP: Serve the built React frontend
// -----------------------------------------------------------------
const frontendDistPath = path.resolve(__dirname, '../frontend/dist');
app.use(express.static(frontendDistPath));

// Catch-all route to serve React's index.html for unknown routes (React Router support)
app.get('*', (req, res) => {
    res.sendFile(path.join(frontendDistPath, 'index.html'));
});

app.listen(PORT, () => {
    console.log(`\n  🚀 Transpiler Backend running on http://localhost:${PORT}`);
    console.log(`  📂 Compiler directory: ${COMPILER_DIR}`);
    console.log(`  📡 API endpoint: POST http://localhost:${PORT}/api/compile\n`);
});
