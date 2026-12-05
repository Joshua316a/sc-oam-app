// Pre-deploy validation script
// Runs before npm run build to catch code errors before they reach Docker containers

const { execSync } = require('child_process');
const fs = require('fs');
const path = require('path');

const webDir = '/Users/colin/Development/sc-oam-app/web';
const srcDir = path.join(webDir, 'src');

let issues = [];
let warnings = [];

console.error('============================================================');
console.error('  PRE-DEPLOY VALIDATION REPORT');
console.error('============================================================');

// Check 1: TypeScript type checking
console.error('\n[1/5] Running TypeScript type check...');
try {
    execSync('npx tsc --noEmit', {
        cwd: webDir,
        stdio: 'pipe',
        timeout: 120000,
    });
    console.error('✅ TypeScript type check PASSED');
} catch (err) {
    const output = err.stdout ? err.stdout.toString() : '';
    const stderr = err.stderr ? err.stderr.toString() : '';
    const combined = (output + stderr).trim();
    const lines = combined.split('\n').filter(l => l.trim());

    const nonTestIssues = lines.filter(l => !l.includes('__tests__/'));

    issues.push(`❌ TypeScript type check FAILED with ${nonTestIssues.length} error(s) (excluding test files)`);
    nonTestIssues.forEach(line => {
        const match = line.match(/\((\d+),(\d+)\):\s*(error|warning)\s+(TS\d+):\s*(.*)/);
        if (match) {
            const [, lineNum, colNum, type, code, msg] = match;
            issues.push(`   ${line}:${lineNum} col ${colNum}: [${type}] ${code}: ${msg}`);
        } else {
            issues.push(`   ${line}`);
        }
    });
}

// Check 2: Verify no undefined variable references in JSX dependency arrays
console.error('\n[2/5] Checking for undefined variable references in dependency arrays...');
const jsFiles = [];

function findJsFiles(dir) {
    const entries = fs.readdirSync(dir, { withFileTypes: true });
    for (const entry of entries) {
        const fullPath = path.join(dir, entry.name);
        if (entry.isDirectory() && entry.name !== 'node_modules' && entry.name !== '.vite' && entry.name !== '__tests__') {
            findJsFiles(fullPath);
        } else if (entry.isFile() && (entry.name.endsWith('.js') || entry.name.endsWith('.jsx') || entry.name.endsWith('.ts') || entry.name.endsWith('.tsx'))) {
            jsFiles.push(fullPath);
        }
    }
}
findJsFiles(srcDir);

let depArrayIssues = 0;
for (const file of jsFiles) {
    const content = fs.readFileSync(file, 'utf-8');
    const lines = content.split('\n');

    lines.forEach((line, idx) => {
        const depMatch = line.match(/\)\s*,\s*\[\s*([^\]]*)\s*\]\s*\)/);
        if (depMatch) {
            const deps = depMatch[1].split(',').map(d => d.trim()).filter(d => d.length > 0);
            deps.forEach(dep => {
                const declared = new RegExp(`(?:const|let|var|function)\\s+${dep}\\b`).test(content);
                const propMatch = line.match(/this\.(\w+)/);
                const isThisProp = propMatch && propMatch[1] === dep;

                if (!declared && !isThisProp && !dep.startsWith('this.')) {
                    const isImported = new RegExp(`from\\s+['"][^'"]+['"]\\s*;?\\s*\\{?\\s*${dep}\\s*\\}?`).test(content);
                    if (!isImported) {
                        depArrayIssues++;
                        issues.push(`❌ Possible undefined variable '${dep}' in dependency array at ${path.relative(webDir, file)}:${idx + 1}`);
                    }
                }
            });
        }
    });
}

if (depArrayIssues === 0) {
    console.error('✅ No undefined variable references found in dependency arrays');
}

// Check 3: Verify all imports resolve to existing files
console.error('\n[3/5] Checking import resolution...');
let importIssues = 0;
for (const file of jsFiles) {
    const content = fs.readFileSync(file, 'utf-8');
    const importRegex = /from\s+['"]([^'"]+)['"]/g;
    let match;
    while ((match = importRegex.exec(content)) !== null) {
        const importPath = match[1];
        if (importPath.startsWith('.')) {
            const resolvedPath = path.resolve(path.dirname(file), importPath);
            const resolvedWithExt = [resolveWithExt(resolvedPath, '.tsx'), resolveWithExt(resolvedPath, '.ts'), resolveWithExt(resolvedPath, '.jsx'), resolveWithExt(resolvedPath, '.js')].find(p => p);
            if (!resolvedWithExt) {
                importIssues++;
                issues.push(`❌ Unresolved import '${importPath}' in ${path.relative(webDir, file)}`);
            }
        }
    }
}

function resolveWithExt(basePath, ext) {
    try {
        if (fs.existsSync(basePath + ext)) return basePath + ext;
        if (fs.existsSync(basePath + '/index' + ext)) return basePath + '/index' + ext;
        if (fs.existsSync(basePath + '/index.tsx')) return basePath + '/index.tsx';
        if (fs.existsSync(basePath + '/index.ts')) return basePath + '/index.ts';
    } catch (e) {}
    return null;
}

if (importIssues === 0) {
    console.error('✅ All imports resolve to existing files');
}

// Check 4: Verify no deprecated ThreeCanvas references in source
console.error('\n[4/5] Checking for deprecated code patterns...');
let deprecatedIssues = 0;
const deprecatedPatterns = [
    { name: 'ThreeCanvas', regex: /ThreeCanvas/g },
    { name: 'LogoCanvas', regex: /LogoCanvas[^s]/g },
    { name: 'BypztAUo bundle', regex: /index-BypztAUo/g },
];

const excludedFiles = [
    'LogoCanvas.tsx',
    'ThreeCanvas.tsx',
    'post-build-check.cjs',
];

for (const file of jsFiles) {
    const fileName = path.basename(file);
    if (excludedFiles.includes(fileName)) continue;

    const content = fs.readFileSync(file, 'utf-8');
    for (const { name, regex } of deprecatedPatterns) {
        const matches = content.match(regex);
        if (matches) {
            deprecatedIssues += matches.length;
            issues.push(`❌ Deprecated pattern '${name}' found ${matches.length} time(s) in ${path.relative(webDir, file)}`);
        }
    }
}

if (deprecatedIssues === 0) {
    console.error('✅ No deprecated code patterns found');
}

// Check 5: Hoist detection - const arrow functions called before definition
console.error('\n[5/5] Checking for hoisting issues (const functions called before declaration)...');
let hoistIssues = [];

for (const file of jsFiles) {
    const content = fs.readFileSync(file, 'utf-8');

    // Find all const arrow function declarations: const fnName = (args) => { ... }
    const constFuncPattern = /^\s*const\s+([A-Za-z_$][A-Za-z0-9_$]*)\s*=\s*\([^)]*\)\s*=>/gm;
    const constFuncDecls = [];
    let match;
    while ((match = constFuncPattern.exec(content)) !== null) {
        const funcName = match[1];
        const lineNum = content.substring(0, match.index).split('\n').length;
        constFuncDecls.push({ name: funcName, lineNum });
    }

    if (constFuncDecls.length === 0) continue;

    // For each function call in the file, check if it calls a const function defined later
    const lines = content.split('\n');
    lines.forEach((line, idx) => {
        const lineNum = idx + 1;
        const callPattern = /\b([A-Za-z_$][A-Za-z0-9_$]*)\s*\(/g;
        let callMatch;
        while ((callMatch = callPattern.exec(line)) !== null) {
            const funcName = callMatch[1];

            // Skip common non-function-call patterns
            const skipWords = [
                'if', 'for', 'while', 'switch', 'typeof', 'return', 'new', 'delete', 'void',
                'console', 'Math', 'JSON', 'Array', 'Object', 'String', 'Number', 'Boolean',
                'Symbol', 'parseInt', 'parseFloat', 'isNaN', 'isFinite', 'encodeURI', 'decodeURI',
                'encodeURIComponent', 'decodeURIComponent', 'eval', 'setTimeout', 'setInterval',
                'clearTimeout', 'clearInterval', 'requestAnimationFrame', 'cancelAnimationFrame',
                'fetch', 'Promise', 'Map', 'Set', 'Date', 'RegExp', 'Error', 'TypeError',
                'ReferenceError', 'SyntaxError', 'React', 'useState', 'useEffect', 'useCallback',
                'useMemo', 'useRef', 'useContext', 'useReducer', 'createContext', 'forwardRef',
                'memo', 'Component', 'Fragment', 'Suspense', 'StrictMode',
            ];
            if (skipWords.includes(funcName)) continue;

            // Check if this function name matches a const function declared LATER in the file
            const constDecl = constFuncDecls.find(f => f.name === funcName && f.lineNum > lineNum);
            if (constDecl) {
                hoistIssues.push({
                    file: path.relative(webDir, file),
                    line: lineNum,
                    funcName: funcName,
                    definedAt: constDecl.lineNum,
                });
            }
        }
    });
}

if (hoistIssues.length === 0) {
    console.error('✅ No hoisting issues detected - all const function declarations precede their calls');
} else {
    console.error(`\n⚠️  HOISTING ISSUES FOUND: ${hoistIssues.length} const function(s) called before declaration`);
    hoistIssues.forEach(issue => {
        issues.push(`   ${issue.file}:${issue.line} - '${issue.funcName}' called before declaration at line ${issue.definedAt}`);
    });
    console.error('\n   Fix: Move the const function declaration above its first call, or run:');
    console.error('   node src/components/Layout/hoist-fix.cjs  (auto-fix by reordering declarations)');
}

// Summary
console.error('\n============================================================');
if (issues.length > 0) {
    console.error(`⚠️  PRE-DEPLOY VALIDATION FOUND ${issues.length} issue(s):`);
    console.error('');
    issues.forEach(i => console.error(i));
    console.error('');
    console.error('⚠️  Pre-deploy check completed with warnings. Build continues.');
} else {
    console.error('✅ PRE-DEPLOY VALIDATION PASSED');
}
process.exit(0);
