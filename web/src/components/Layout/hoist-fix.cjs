// Hoist Auto-Fix Script (v2)
// Automatically reorders const arrow function declarations so they're defined
// before they're called, fixing "Cannot access before initialization" errors.
// Reads a .tsx/.ts file, finds ALL const function declarations called before definition,
// moves ALL of them before the earliest call site in a single pass, and writes the file back.

const fs = require('fs');
const path = require('path');

const webDir = '/Users/colin/Development/sc-oam-app/web';
const targetFile = process.argv[2] || path.join(webDir, 'src', 'components', 'Layout', 'SettingsCanvas.tsx');

// Find all const arrow function declarations: const fnName = (args) => {...} or const fnName = (args) => ({...})
function findConstFunctionDecls(content) {
    const decls = [];
    const pattern = /^\s*const\s+([A-Za-z_$][A-Za-z0-9_$]*)\s*=\s*\([^)]*\)\s*=>/gm;
    let match;
    while ((match = pattern.exec(content)) !== null) {
        const funcName = match[1];
        const startLine = content.substring(0, match.index).split('\n').length;

        // Find the matching closing brace
        const openBraceIdx = content.indexOf('{', match.index);
        if (openBraceIdx === -1) continue;
        let braceDepth = 1;
        let pos = openBraceIdx + 1;
        let endLine = startLine;

        while (pos < content.length && braceDepth > 0) {
            const ch = content[pos];
            if (ch === '{') braceDepth++;
            else if (ch === '}') {
                braceDepth--;
                if (braceDepth === 0) {
                    endLine = content.substring(0, pos).split('\n').length;
                    break;
                }
            }
            pos++;
        }

        const declText = content.substring(match.index, pos);

        decls.push({
            name: funcName,
            startLine,
            endLine,
            declText,
            matchIndex: match.index,
            endPos: pos,
        });
    }
    return decls;
}

// Find all call sites for a given function name
function findCallSites(content, funcName) {
    const sites = [];
    const pattern = new RegExp(`\\b${funcName}\\s*\\(`, 'g');
    let match;
    while ((match = pattern.exec(content)) !== null) {
        sites.push({
            lineNum: content.substring(0, match.index).split('\n').length,
            matchIndex: match.index,
        });
    }
    return sites;
}

function fixFile(filePath) {
    const content = fs.readFileSync(filePath, 'utf-8');

    const decls = findConstFunctionDecls(content);

    if (decls.length === 0) {
        return { fixed: false, reason: 'No const function declarations found' };
    }

    // Find all decls that are called before their definition
    const declsToMove = [];
    for (const decl of decls) {
        const callSites = findCallSites(content, decl.name);
        const firstCallSite = callSites.find(s => s.lineNum < decl.startLine);
        if (firstCallSite) {
            declsToMove.push({
                ...decl,
                firstCallLine: firstCallSite.lineNum,
                firstCallIndex: firstCallSite.matchIndex,
            });
        }
    }

    if (declsToMove.length === 0) {
        return { fixed: false, reason: 'No hoisting issues found' };
    }

    console.error(`\nProcessing: ${path.relative(webDir, targetFile)}`);
    declsToMove.forEach(d => {
        console.error(`  Moving '${d.name}' from line ${d.startLine} to before line ${d.firstCallLine}`);
    });

    // Sort decls to move by start line (descending) so removal doesn't shift others
    declsToMove.sort((a, b) => b.startLine - a.startLine);

    let modifiedContent = content;

    for (const decl of declsToMove) {
        // Remove the declaration from its current position
        const declStart = decl.matchIndex;
        let endPos = decl.endPos;
        while (endPos < modifiedContent.length && (modifiedContent[endPos] === '\n' || modifiedContent[endPos] === '\r')) {
            endPos++;
        }
        let startPos = declStart;
        if (startPos > 0 && modifiedContent[startPos - 1] === '\n') {
            startPos--;
        }

        const declBlock = modifiedContent.substring(startPos, endPos);
        modifiedContent = modifiedContent.substring(0, startPos) + modifiedContent.substring(endPos);
    }

    // Now insert ALL moved declarations before the earliest call site
    // Find the earliest call site line in the modified content
    let earliestCallLine = Infinity;
    for (const decl of declsToMove) {
        // Re-find the call site in the modified content
        const callPattern = new RegExp(`\\b${decl.name}\\s*\\(`, 'g');
        let callMatch;
        while ((callMatch = callPattern.exec(modifiedContent)) !== null) {
            const callLineNum = modifiedContent.substring(0, callMatch.index).split('\n').length;
            if (callLineNum < earliestCallLine) {
                earliestCallLine = callLineNum;
            }
        }
    }

    // Find the insert position: start of the line of the earliest call site
    let insertPos = 0;
    let lineCount = 0;
    for (let i = 0; i < modifiedContent.length; i++) {
        if (lineCount === earliestCallLine - 1) {
            insertPos = i;
            break;
        }
        if (modifiedContent[i] === '\n') lineCount++;
    }

    // Determine indentation from the first call site line
    let indent = '';
    for (let i = insertPos; i < modifiedContent.length; i++) {
        if (modifiedContent[i] === ' ' || modifiedContent[i] === '\t') {
            indent += modifiedContent[i];
        } else {
            break;
        }
    }

    // Sort decls to move by original start line (ascending) to maintain relative order
    declsToMove.sort((a, b) => a.startLine - b.startLine);

    const insertText = declsToMove.map(d => indent + d.declText.trim()).join('\n\n') + '\n\n';
    modifiedContent = modifiedContent.substring(0, insertPos) + insertText + modifiedContent.substring(insertPos);

    fs.writeFileSync(filePath, modifiedContent);
    return { fixed: true, moved: declsToMove.length };
}

// Main
const targetPath = path.resolve(targetFile);
if (!fs.existsSync(targetPath)) {
    console.error(`❌ File not found: ${targetPath}`);
    process.exit(1);
}

const result = fixFile(targetPath);

console.error('============================================================');
console.error('  HOIST AUTO-FIX SCRIPT (v2 - batch mode)');
console.error('============================================================');
if (result.fixed) {
    console.error(`✅ Fixed ${result.moved} hoisting issue(s) in ${path.relative(webDir, targetPath)}`);
    console.error('\n   Please review the changes and re-run pre-deploy check.');
} else {
    console.error(`⚠️  No fixes needed: ${result.reason}`);
}

process.exit(0);
