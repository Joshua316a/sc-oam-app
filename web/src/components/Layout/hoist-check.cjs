// Hoist Detection Pre-Deploy Check
// Detects "const arrow function used before definition" (temporal dead zone) issues
// in .tsx/.ts/.jsx/.js source files where functions are called before they're declared.

const fs = require('fs');
const path = require('path');

const webDir = '/Users/colin/Development/sc-oam-app/web';
const srcDir = path.join(webDir, 'src');

let hoistIssues = [];
let filesScanned = 0;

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

const jsFiles = [];
findJsFiles(srcDir);

for (const file of jsFiles) {
    const content = fs.readFileSync(file, 'utf-8');
    const lines = content.split('\n');
    filesScanned++;

    // Find all const arrow function declarations: const fnName = () => { ... } or const fnName = (args) => ...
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
    lines.forEach((line, idx) => {
        const lineNum = idx + 1;
        // Match function calls: funcName(...) - not declarations
        const callPattern = /\b([A-Za-z_$][A-Za-z0-9_$]*)\s*\(/g;
        let callMatch;
        while ((callMatch = callPattern.exec(line)) !== null) {
            const funcName = callMatch[1];

            // Skip if it's a declaration (already handled above)
            // Skip common non-function-call patterns
            if (
                funcName === 'if' ||
                funcName === 'for' ||
                funcName === 'while' ||
                funcName === 'switch' ||
                funcName === 'typeof' ||
                funcName === 'return' ||
                funcName === 'new' ||
                funcName === 'delete' ||
                funcName === 'void' ||
                funcName === 'console' ||
                funcName === 'Math' ||
                funcName === 'JSON' ||
                funcName === 'Array' ||
                funcName === 'Object' ||
                funcName === 'String' ||
                funcName === 'Number' ||
                funcName === 'Boolean' ||
                funcName === 'Symbol' ||
                funcName === 'parseInt' ||
                funcName === 'parseFloat' ||
                funcName === 'isNaN' ||
                funcName === 'isFinite' ||
                funcName === 'encodeURI' ||
                funcName === 'decodeURI' ||
                funcName === 'encodeURIComponent' ||
                funcName === 'decodeURIComponent' ||
                funcName === 'eval' ||
                funcName === 'setTimeout' ||
                funcName === 'setInterval' ||
                funcName === 'clearTimeout' ||
                funcName === 'clearInterval' ||
                funcName === 'requestAnimationFrame' ||
                funcName === 'cancelAnimationFrame' ||
                funcName === 'fetch' ||
                funcName === 'Promise' ||
                funcName === 'Array' ||
                funcName === 'Map' ||
                funcName === 'Set' ||
                funcName === 'Date' ||
                funcName === 'RegExp' ||
                funcName === 'Error' ||
                funcName === 'TypeError' ||
                funcName === 'ReferenceError' ||
                funcName === 'SyntaxError'
            ) continue;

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

console.error('============================================================');
console.error('  HOIST DETECTION PRE-DEPLOY CHECK');
console.error('============================================================');
console.error(`\nFiles scanned: ${filesScanned}`);

if (hoistIssues.length === 0) {
    console.error('✅ No hoisting issues detected - all const function declarations precede their calls');
} else {
    console.error(`\n⚠️  HOISTING ISSUES FOUND: ${hoistIssues.length} const function(s) called before declaration`);
    hoistIssues.forEach(issue => {
        console.error(`   ${issue.file}:${issue.line} - '${issue.funcName}' called before declaration at line ${issue.definedAt}`);
    });
    console.error('\n   Fix: Move the const function declaration above its first call, or run:');
    console.error('   node src/components/Layout/hoist-fix.cjs  (auto-fix by reordering declarations)');
    console.error('\n⚠️  Pre-deploy check completed with warnings. Build continues.');
}

process.exit(0);
