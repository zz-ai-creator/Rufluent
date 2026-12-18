const assert = require('node:assert/strict')
const fs = require('node:fs')
const {chromium} = require('playwright-core')
const {capture} = require('./stable.cjs')

const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version, '9.75.0')
const code = require('esbuild').buildSync({
  entryPoints: ['input.jsx'], bundle: true, write: false, minify: true
}).outputFiles[0].text

async function run() {
  const root = '../../target/input-web'
  fs.mkdirSync(root, {recursive: true})
  const browser = await chromium.launch({channel: 'chrome', headless: true})
  const report = {version, browser: browser.version(), cases: {}}
  try {
    for (const scheme of ['light', 'dark']) for (const scale of [1, 2]) {
      const key = scheme + '-' + scale
      const page = await browser.newPage({viewport: {width: 320, height: 560}, deviceScaleFactor: scale})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(value => window.scheme = value, scheme)
      await page.addScriptTag({content: code})
      await page.waitForSelector('input')
      const observations = []
      async function record(action) {
        const hashes = await capture(page, root + '/' + key + '-' + action + '.png')
        const rows = await page.locator('input').evaluateAll(nodes => nodes.map(el => {
          const box = node => {
            if (!node) return null
            const {x, y, width, height} = node.getBoundingClientRect()
            return {x, y, width, height}
          }
          const css = getComputedStyle(el)
          return {
            label: el.getAttribute('aria-label'), value: el.value, placeholder: el.placeholder,
            focus: document.activeElement === el, readOnly: el.readOnly, disabled: el.disabled,
            required: el.required, invalid: el.getAttribute('aria-invalid') === 'true',
            box: box(el.parentElement), editor: box(el), before: box(el.previousElementSibling),
            after: box(el.nextElementSibling), fontSize: css.fontSize, lineHeight: css.lineHeight,
            padding: css.padding
          }
        }))
        assert.equal(rows.length, 13)
        assert(rows[9].before && rows[9].after && rows[10].before && rows[11].after)
        observations.push({action, hashes, rows, edits: await page.evaluate(() => window.edits.slice())})
      }
      const tab = async count => {
        for (let i = 0; i < count; i++) await page.keyboard.press('Tab')
      }
      await record('rest')
      await tab(1)
      await record('focus')
      await page.keyboard.type('AB')
      await page.keyboard.press('Enter')
      await record('edit')
      assert.equal(observations.at(-1).rows[0].value, 'AB')
      await page.keyboard.press('Control+z')
      await record('undo')
      await page.keyboard.press('Control+y')
      await record('redo')
      assert.equal(observations.at(-1).rows[0].value, 'AB')
      await tab(3)
      await page.keyboard.press('x')
      await record('readonly')
      assert.equal(observations.at(-1).rows[3].value, 'Fixed')
      await tab(1)
      assert.equal(await page.evaluate(() => document.activeElement.getAttribute('aria-label')), 'Invalid')
      await tab(7)
      await page.keyboard.press('End')
      await page.keyboard.press('x')
      await record('reject')
      const final = observations.at(-1)
      assert.equal(final.rows[12].value, 'Locked')
      assert.equal(final.edits.at(-1), 'Lockedx')
      report.cases[key] = observations
      await page.close()
    }
    fs.writeFileSync(root + '/reference.json', JSON.stringify(report, null, 2))
  } finally {
    await browser.close()
  }
}
run().catch(error => { console.error(error); process.exitCode = 1 })
