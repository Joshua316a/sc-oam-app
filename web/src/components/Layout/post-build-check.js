// Post-build verification script
// Runs after npm run build to verify the WebUI is not serving stale content

const fs = require('fs');
const path = require('path');

const webDir = '/Users/colin/Development/sc-oam-app/web';
const distDir = path.join(webDir, 'dist');
const assetsDir = path.join(distDir, 'assets');

let issues = [];
let warnings = [];

// Find the main JS bundle
const bundleFiles = fs.readdirSync(assetsDir).filter(f => f.startsWith('index-') && f.endsWith('.js'));

if (bundleFiles.length === 0) {
    issues.push('❌ No JavaScript bundle found in dist/assets/');
    console.error(postBuildCheckReport(issues, warnings));
    process.exit(1);
}

if (bundleFiles.length > 1) {
    warnings.push(`⚠️  Multiple bundles found: ${bundleFiles.join(', ')} - using first bundle`);
}

// Check the most recent bundle (sorted last alphabetically)
const bundleFile = bundleFiles.sort()[bundleFiles.sort().length - 1];
const bundlePath = path.join(assetsDir, bundleFile);
const bundleContent = fs.readFileSync(bundlePath, 'utf-8');

const bundleName = bundleFile;

// Required patterns (should be present)
const requiredPatterns = {
    'ThreeCanvas (should be absent)': /ThreeCanvas/g,
    'Pp / LogoCanvas': /Pp/g,
    'video / branding': /video/g,
    'muted (for autoplay)': /muted/g,
};

// Check for required patterns
Object.entries(requiredPatterns).forEach(([name, regex]) => {
    const count = (bundleContent.match(regex) || []).length;
    if (name.includes('should be absent')) {
        if (count > 0) {
            issues.push(`❌ ${name}: found ${count} references - deprecated code still present`);
        } else {
            warnings.push(`✅ ${name}: correctly absent`);
        }
    } else {
        if (count === 0) {
            issues.push(`❌ ${name}: not found - expected ${count}+ references`);
        } else {
            warnings.push(`✅ ${name}: found ${count} references`);
        }
    }
});

// Check for deprecated patterns (should be absent)
const deprecatedPatterns = {
    'old ThreeCanvas bundle (BypztAUo)': /index-BypztAUo/,
    'old LogoCanvas references': /LogoCanvas[^s]/,
};

Object.entries(deprecatedPatterns).forEach(([name, regex]) => {
    if (regex.test(bundleContent)) {
        issues.push(`❌ ${name}: deprecated code still present in ${bundleName}`);
    } else {
        warnings.push(`✅ ${name}: correctly absent`);
    }
});

// Check group box width prop in source
const mainCanvasPath = path.join(webDir, 'src', 'components', 'Layout', 'MainCanvas.tsx');
if (fs.existsSync(mainCanvasPath)) {
    const mainCanvasContent = fs.readFileSync(mainCanvasPath, 'utf-8');
    const width80Count = (mainCanvasContent.match(/width="80%"/g) || []).length;
    if (width80Count >= 5) {
        warnings.push(`✅ Group boxes: ${width80Count} groups with width="80%" prop`);
    } else {
        issues.push(`❌ Group boxes: only ${width80Count} groups with width="80%" - expected 5+`);
    }
}

// Report
console.error(postBuildCheckReport(issues, warnings));

if (issues.length > 0) {
    console.error('❌ Post-build verification FAILED');
    process.exit(1);
} else {
    console.log('✅ Post-build verification PASSED');
    process.exit(0);
}

function postBuildCheckReport(issues, warnings) {
    const lines = [];
    lines.push('============================================================');
    lines.push('  POST-BUILD VERIFICATION REPORT');
    lines.push('============================================================');
    lines.push('');
    
    if (warnings.length > 0) {
        lines.push('WARNINGS:');
        warnings.forEach(w => lines.push(`  ${w}`));
        lines.push('');
    }
    
    if (issues.length > 0) {
        lines.push('ERRORS:');
        issues.forEach(i => lines.push(`  ${i}`));
        lines.push('');
    }
    
    lines.push('============================================================');
    return lines.join('\n');
}
