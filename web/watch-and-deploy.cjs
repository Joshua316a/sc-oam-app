#!/usr/bin/env node
// watch-and-deploy.cjs
//
// Auto-rebuilds the frontend bundle and redeploys it to the QA environment
// whenever source files change. Closes the loop: edit → build → docker → live.
//
// Usage:
//   npm run watch-deploy
//   npm run watch-deploy -- --ports 8000,3000
//   npm run watch-deploy -- --no-docker   (build only, skip docker redeploy)
//
// Prerequisites:
//   - QA environment running (started via ./run.sh qa core ...)
//   - Docker available
//   - chokidar (bundled with vite devDependencies)

const chokidar = require('chokidar');
const { execSync } = require('child_process');
const path = require('path');

// ─── Config ───────────────────────────────────────────────────────────
const WEB_DIR = path.resolve(__dirname);
const SRC_DIR = path.join(WEB_DIR, 'src');
const PUBLIC_DIR = path.join(WEB_DIR, 'public');
const DEBOUNCE_MS = 500;

let basePort = '8000';
let frontendPort = '3000';
let skipDocker = false;

// Parse args: --ports 8000,3000  or  --no-docker
const args = process.argv.slice(2);
for (let i = 0; i < args.length; i++) {
  if (args[i] === '--ports' && args[i + 1]) {
    [basePort, frontendPort] = args[i + 1].split(',');
    i++;
  } else if (args[i] === '--no-docker') {
    skipDocker = true;
  }
}

const COMPOSE_FILES = [
  path.resolve(WEB_DIR, '..', 'docker-compose.yml'),
  path.resolve(WEB_DIR, '..', 'docker-compose.qa.yml'),
];
const PROJECT_NAME = 'sc-oam-app-qa';

// ─── Helpers ──────────────────────────────────────────────────────────
function log(...msg) {
  const ts = new Date().toLocaleTimeString();
  console.log(`[${ts}]`, ...msg);
}

function run(cmd, opts = {}) {
  try {
    execSync(cmd, {
      stdio: 'inherit',
      cwd: WEB_DIR,
      env: { ...process.env, SERVICE_BASE_PORT: basePort, SERVICE_FRONTEND_PORT: frontendPort },
      ...opts,
    });
    return true;
  } catch (e) {
    log('❌ Command failed:', cmd);
    return false;
  }
}

function composeArgs() {
  return COMPOSE_FILES.map(f => `-f "${f}"`).join(' ') + ` --project-name "${PROJECT_NAME}"`;
}

function buildFrontend() {
  log('🔨 Running npm run build...');
  const ok = run('npm run build');
  if (!ok) {
    log('⏭️  Build failed — skipping docker redeploy');
    return false;
  }
  log('✅ Build succeeded');
  return true;
}

function rebuildImage() {
  if (skipDocker) {
    log('⏭️  Skipping docker (--no-docker)');
    return true;
  }
  log('🐳 Rebuilding docker image sc-oam-app-frontend:latest...');
  const ok = run('docker build -t sc-oam-app-frontend:latest .');
  if (!ok) {
    log('⏭️  Docker build failed — skipping container restart');
    return false;
  }
  log('✅ Docker image rebuilt');
  return true;
}

function restartFrontend() {
  if (skipDocker) return true;
  log('🔄 Restarting QA frontend container...');
  const ok = run(`docker compose ${composeArgs()} up -d --force-recreate frontend`);
  if (!ok) {
    log('❌ Failed to restart frontend container');
    return false;
  }
  log('✅ QA frontend restarted — new bundle live at http://localhost:' + frontendPort);
  return true;
}

// ─── Watcher ──────────────────────────────────────────────────────────
let timer = null;
let pending = false;

function onChange(filePath) {
  log('📝 Change detected:', path.relative(WEB_DIR, filePath));
  pending = true;
  if (timer) clearTimeout(timer);
  timer = setTimeout(() => {
    timer = null;
    if (!pending) return;
    pending = false;
    log('────────────────────────────────────────────');
    log('🚀 Triggering rebuild...');
    log('────────────────────────────────────────────');
    const built = buildFrontend();
    if (built) {
      const imaged = rebuildImage();
      if (imaged) restartFrontend();
    }
    log('────────────────────────────────────────────');
    log('⌛ Watching for changes...');
  }, DEBOUNCE_MS);
}

// ─── Start ────────────────────────────────────────────────────────────
log('👀 Watch-and-deploy started');
log('   Web dir:', WEB_DIR);
log('   Watching:', SRC_DIR, 'and', PUBLIC_DIR);
log('   Debounce:', DEBOUNCE_MS, 'ms');
log('   Ports: base=' + basePort + ', frontend=' + frontendPort);
log('   Project:', PROJECT_NAME);
log('   QA URL: http://localhost:' + frontendPort);
log('   Ctrl+C to stop');
log('────────────────────────────────────────────');

const watcher = chokidar.watch([SRC_DIR, PUBLIC_DIR], {
  ignored: /(^|[\/\\])\../, // ignore dotfiles
  persistent: true,
  ignoreInitial: true,
  awaitWriteFinish: {
    stabilityThreshold: 200,
    pollInterval: 50,
  },
});

watcher
  .on('add', onChange)
  .on('change', onChange)
  .on('unlink', onChange)
  .on('ready', () => {
    log('✅ Watcher ready');
  })
  .on('error', (err) => log('❌ Watcher error:', err.message));

// Graceful shutdown
process.on('SIGINT', () => {
  log('\n🛑 Shutting down watcher...');
  watcher.close();
  process.exit(0);
});
process.on('SIGTERM', () => {
  watcher.close();
  process.exit(0);
});
