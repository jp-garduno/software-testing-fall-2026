const fs = require('fs');
const path = require('path');

const HOMEWORK_ROOT = path.resolve(__dirname, '..', '..');
const SCREENSHOT_DIR = path.join(HOMEWORK_ROOT, 'screenshots', 'playwright');
const RESULTS_DIR = path.join(HOMEWORK_ROOT, 'results');

/**
 * Build the path of a screenshot and make sure its folder exists.
 *
 * @param {string} name file name without the extension
 * @returns {string} absolute path to write the PNG to
 */
function screenshotPath(name) {
  fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });
  return path.join(SCREENSHOT_DIR, `${name}.png`);
}

/**
 * Write a markdown table under results/.
 *
 * @param {string} name file name of the report
 * @param {string[]} headers column headers
 * @param {Array<Array<string|number>>} rows table rows
 * @returns {string} absolute path of the file written
 */
function writeTable(name, headers, rows) {
  fs.mkdirSync(RESULTS_DIR, { recursive: true });
  const lines = [`| ${headers.join(' | ')} |`, `| ${headers.map(() => '---').join(' | ')} |`];
  rows.forEach((row) => lines.push(`| ${row.join(' | ')} |`));
  const target = path.join(RESULTS_DIR, name);
  fs.writeFileSync(target, `${lines.join('\n')}\n`, 'utf8');
  return target;
}

module.exports = { screenshotPath, writeTable, SCREENSHOT_DIR, RESULTS_DIR };
