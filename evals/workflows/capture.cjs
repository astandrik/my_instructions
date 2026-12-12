// Optional browser step using a locally installed Playwright and a temporary, offline context.
const {chromium} = require('playwright');
const {createHash} = require('node:crypto');
const fs = require('node:fs/promises');
const path = require('node:path');
const assert = require('node:assert/strict');

async function capture(destination) {
    const source = await fs.readFile(path.join(__dirname, 'toolbar.html'), 'utf8');
    const browser = await chromium.launch({executablePath: process.env.CHROME_BIN});
    try {
        const page = await browser.newPage({offline: true, deviceScaleFactor: 1});
        for (const wrap of ['nowrap', 'wrap']) {
            const html = source.replace('flex-wrap: nowrap', 'flex-wrap: ' + wrap);
            const folder = path.join(destination, wrap);
            await fs.mkdir(folder, {recursive: true});
            const measurements = {};
            for (const [ref, width] of [['narrow', 360], ['wide', 1024]]) {
                await page.setViewportSize({width, height: 300});
                await page.setContent(html);
                const panel = page.getByRole('region', {name: 'Действия'});
                const button = panel.getByRole('button', {name: 'Повторить'});
                const bounds = await panel.boundingBox();
                const target = await button.boundingBox();
                assert(bounds && target, 'missing panel or retry button');
                assert.equal(target.x + target.width <= bounds.x + bounds.width, width === 1024 || wrap === 'wrap');
                const image = await page.screenshot({path: path.join(folder, ref + '.png')});
                measurements[ref] = {width, panel: bounds, button: target, sha256: createHash('sha256').update(image).digest('hex')};
            }
            const result = {source: createHash('sha256').update(html).digest('hex'), browser: browser.version(), measurements};
            await fs.writeFile(path.join(folder, 'measurements.json'), JSON.stringify(result, null, 2) + '\n');
        }
    } finally {
        await browser.close();
    }
}

if (!process.argv[2]) throw Error('Provide a directory for the two local layouts');
capture(process.argv[2]).catch(error => { console.error(error.message); process.exitCode = 1; });
