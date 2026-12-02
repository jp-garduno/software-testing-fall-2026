const fs = require('fs');
const path = require('path');
const pixelmatch = require('pixelmatch');
const { PNG } = require('pngjs');

const BASELINE_DIR = path.resolve(__dirname, '..', '..', 'screenshots', 'baseline');
const PIXEL_THRESHOLD = 0.1;

/**
 * Compare two PNG buffers pixel by pixel.
 *
 * @param {Buffer} first the first image
 * @param {Buffer} second the second image
 * @param {string} [diffPath] where to write the difference image
 * @returns {{sameSize: boolean, differentPixels: number, totalPixels: number, ratio: number}} the result
 */
function comparePng(first, second, diffPath) {
  const left = PNG.sync.read(first);
  const right = PNG.sync.read(second);
  if (left.width !== right.width || left.height !== right.height) {
    return { sameSize: false, differentPixels: -1, totalPixels: 0, ratio: 1 };
  }
  const diff = new PNG({ width: left.width, height: left.height });
  const differentPixels = pixelmatch(left.data, right.data, diff.data, left.width, left.height, {
    threshold: PIXEL_THRESHOLD,
  });
  const totalPixels = left.width * left.height;
  if (diffPath && differentPixels > 0) {
    fs.mkdirSync(path.dirname(diffPath), { recursive: true });
    fs.writeFileSync(diffPath, PNG.sync.write(diff));
  }
  return { sameSize: true, differentPixels, totalPixels, ratio: differentPixels / totalPixels };
}

/**
 * Read a committed baseline image, or null when this platform has none yet.
 *
 * Baselines are per platform: the same page rendered on macOS and on Linux
 * differs in font rasterisation, so one file cannot serve both.
 *
 * @param {string} name baseline name without the extension
 * @returns {Buffer|null} the baseline image, or null when it is missing
 */
function readBaseline(name) {
  const target = baselinePath(name);
  return fs.existsSync(target) ? fs.readFileSync(target) : null;
}

/**
 * Write a baseline image for this platform.
 *
 * @param {string} name baseline name without the extension
 * @param {Buffer} image the image to store
 * @returns {string} absolute path of the file written
 */
function writeBaseline(name, image) {
  const target = baselinePath(name);
  fs.mkdirSync(path.dirname(target), { recursive: true });
  fs.writeFileSync(target, image);
  return target;
}

/**
 * Build the platform specific path of a baseline image.
 *
 * @param {string} name baseline name without the extension
 * @returns {string} absolute path of the baseline file
 */
function baselinePath(name) {
  return path.join(BASELINE_DIR, `${name}-${process.platform}.png`);
}

module.exports = { comparePng, readBaseline, writeBaseline, baselinePath, BASELINE_DIR };
