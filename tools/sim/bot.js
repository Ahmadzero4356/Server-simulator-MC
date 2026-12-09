'use strict';
// بوت اختبار: يتصل بسيرفر المحاكاة كلاعب Java، ينتظر الظهور (spawn)،
// ينفذ قائمة أوامر ثم يسجّل كل ما يرده السيرفر في ملف transcript.
//
// الخروج:
//   0 = تم الظهور ولم يُطرد البوت ولم ينقطع الاتصال أثناء السيناريو
//   1 = لم يظهر البوت، أو طُرد، أو انقطع الاتصال
// (رسائل السيرفر مثل "Unknown command" أو "no permission" لا تُفشل التشغيل)

const fs = require('fs');
const path = require('path');
const mineflayer = require('mineflayer');

const HOST = process.env.SIM_HOST || process.argv[2] || 'localhost';
const PORT = Number(process.env.SIM_PORT || process.argv[3] || 25565);
const USERNAME = process.env.SIM_USERNAME || 'SimBot';
const OUT = process.env.SIM_TRANSCRIPT || path.join(process.cwd(), 'bot-transcript.txt');

const SPAWN_TIMEOUT_MS = 120_000;
const CHAT_DELAY_MS = 3_000;
const TAIL_MS = 5_000;
const COMMANDS = ['/claimgui', '/getadminitem', '/openadmingui', '/auditlog', '/quickfix lag'];

const started = Date.now();
const lines = [];
let spawned = false;
let kicked = false;
let finishing = false;
let scriptDone = false;
let bot = null;

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

function log(kind, text) {
  const t = ((Date.now() - started) / 1000).toFixed(1).padStart(6);
  const line = `[${t}s] ${kind.padEnd(7)} ${text}`;
  lines.push(line);
  console.log(line);
}

function finish(code, reason) {
  if (finishing) return;
  finishing = true;
  log('RESULT', `exit ${code}: ${reason}`);
  try {
    fs.mkdirSync(path.dirname(OUT), { recursive: true });
    fs.writeFileSync(OUT, lines.join('\n') + '\n');
    log('INFO', `transcript written to ${OUT}`);
  } catch (e) {
    console.error(`could not write transcript: ${e.message}`);
  }
  process.exit(code);
}

const spawnTimer = setTimeout(
  () => finish(1, `bot did not spawn within ${SPAWN_TIMEOUT_MS / 1000}s`),
  SPAWN_TIMEOUT_MS,
);

try {
  bot = mineflayer.createBot({
    host: HOST,
    port: PORT,
    username: USERNAME,
    auth: 'offline',
  });
} catch (e) {
  finish(1, `createBot failed: ${e.message}`);
}

log('INFO', `connecting to ${HOST}:${PORT} as ${USERNAME} (offline mode)`);

bot.on('message', (msg) => log('CHAT', msg.toString()));
bot.on('error', (err) => log('ERROR', (err && err.stack) || String(err)));
bot.on('kicked', (reason) => {
  kicked = true;
  log('KICKED', String(reason));
});
bot.on('end', (reason) => {
  log('END', `connection closed: ${reason}`);
  if (!spawned) return finish(1, 'disconnected before spawn');
  if (kicked) return finish(1, 'bot was kicked by the server');
  if (!finishing && !scriptDone) return finish(1, 'connection lost during the command script');
});

bot.once('spawn', async () => {
  spawned = true;
  clearTimeout(spawnTimer);
  log('SPAWN', `spawned at ${bot.entity.position} (server version ${bot.version})`);

  await sleep(2_000);
  for (const cmd of COMMANDS) {
    if (kicked || finishing) break;
    log('SEND', cmd);
    bot.chat(cmd);
    await sleep(CHAT_DELAY_MS);
  }

  await sleep(TAIL_MS);
  log('INFO', 'command script finished; disconnecting');
  scriptDone = true;
  bot.quit();
  // نعطي الحدث 'end' فرصة للتسجيل ثم ننهي
  setTimeout(() => finish(0, 'bot spawned and command script completed'), 1_000);
});
