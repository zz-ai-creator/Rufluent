// Run from tools/reference. The event queue is tested separately by announce.cjs.
const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const local = require('node:module').createRequire(path.resolve('package.json'))
const { chromium } = local('playwright-core')
const { capture, settle } = local('./stable.cjs')
const version = local('@fluentui/react-components/package.json').version
assert.equal(version, '9.75.0')
const code = local('esbuild').buildSync({
  stdin: { contents: fs.readFileSync(path.join(__dirname, 'announcement_layout.jsx'), 'utf8'),
    loader: 'jsx', resolveDir: process.cwd() },
  bundle: true, write: false
}).outputFiles[0].text

async function sample(page, cdp, root, key, action, events) {
  await settle(page)
  const view = await page.evaluate(() => {
    function box(el) {
      const { x, y, width, height } = el.getBoundingClientRect()
      const css = getComputedStyle(el)
      return { x, y, width, height, text: el.textContent, focus: el === document.activeElement,
        fontSize: parseFloat(css.fontSize), lineHeight: parseFloat(css.lineHeight),
        fontWeight: Number(css.fontWeight) }
    }
    return {
      provider: box(document.querySelector('.fui-FluentProvider')),
      custom: box(document.getElementById('custom')),
      buttons: [...document.querySelectorAll('button')].map(box)
    }
  })
  const tree = await cdp.send('Accessibility.getFullAXTree')
  const ax = tree.nodes.filter(n => !n.ignored && n.role.value === 'button').map(n => ({
    name: n.name.value, attrs: Object.fromEntries(n.properties.map(p => [p.name, p.value.value]))
  }))
  assert.deepEqual(ax.map(n => n.name), view.buttons.map(b => b.text))
  assert.deepEqual(ax.map(n => Boolean(n.attrs.focused)), view.buttons.map(b => b.focus))
  assert.ok(ax.every(n => !n.attrs.disabled))
  const file = key + '-' + action + '.png'
  const frames = await capture(page, root + '/' + file, { store: root + '/frames' })
  return { action, events, ...view, ax, file, frames }
}

async function run() {
  const root = fs.mkdtempSync('../../target/rust/announcement-layout-web-')
  console.log(root)
  const browser = await chromium.launch({ channel: 'chrome', headless: true, args: [
    '--disable-partial-raster', '--num-raster-threads=1', '--run-all-compositor-stages-before-draw'] })
  try {
    for (const theme of ['light', 'dark']) for (const scale of [1, 2]) {
      const key = theme + '-' + scale
      const page = await browser.newPage({ offline: true, locale: 'en-US',
        viewport: { width: 420, height: 240 }, deviceScaleFactor: scale, reducedMotion: 'reduce' })
      const errors = []
      page.on('pageerror', e => errors.push(e.message))
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(v => { window.dark = v }, theme === 'dark')
      await page.addScriptTag({ content: code })
      await page.waitForSelector('#custom', { state: 'attached' })
      const cdp = await page.context().newCDPSession(page)
      const states = [await sample(page, cdp, root, key, 'start', [])]
      for (const action of ['collapse', 'restore', 'nested', 'hide', 'show', 'again', 'next',
        'end', 'back', 'previous', 'first']) {
        const events = []
        if (['next', 'end', 'back', 'previous', 'first'].includes(action)) {
          const key = ['next', 'end'].includes(action) ? 'Tab' : 'Shift+Tab'
          await page.keyboard.press(key)
          events.push({ key })
        } else {
          const name = ['nested', 'again'].includes(action) ? 'Nested' : 'Toggle scope'
          const b = await page.getByRole('button', { name, exact: true }).boundingBox()
          const point = [b.x + b.width / 2, b.y + b.height / 2]
          await page.mouse.click(...point)
          await page.mouse.move(400, 230)
          events.push({ pointerMove: point }, { pointerDown: point }, { pointerUp: point },
            { pointerMove: [400, 230] })
        }
        states.push(await sample(page, cdp, root, key, action, events))
      }
      assert.deepEqual(errors, [])
      assert.deepEqual(states.map(s => s.custom.text), ['', '', '', ...Array(9).fill('Private')])
      assert.deepEqual(states.map(s => s.buttons.find(b => b.focus)?.text ?? null),
        [null, 'Toggle scope', 'Toggle scope', 'Nested', 'Toggle scope', 'Toggle scope', 'Nested', 'Last',
          'Toggle scope', 'Last', 'Nested', 'First'])
      assert.deepEqual(states.map(s => s.buttons.length), [4, 1, 4, 4, 1, 4, 4, 4, 4, 4, 4, 4])
      fs.writeFileSync(root + '/' + key + '.json',
        JSON.stringify({ version, browser: browser.version(), theme, scale, states }, null, 2))
      console.log(key, states.length)
      await page.close()
    }
  } finally { await browser.close() }
}
run().catch(e => { console.error(e); process.exitCode = 1 })