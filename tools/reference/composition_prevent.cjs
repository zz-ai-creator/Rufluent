const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const output = path.resolve(__dirname, '../../target/rust')
fs.mkdirSync(output, { recursive: true })
const root = fs.mkdtempSync(path.join(output, 'ime-prevent-web-'))
process.env.TEMP = process.env.TMP = process.env.TMPDIR = root
const { chromium } = require('playwright-core')
const events = ['compositionstart', 'compositionupdate', 'beforeinput', 'input', 'compositionend']
const modes = ['none', ...events]
const scenarios = ['caretCommit', 'caretCancel', 'rangeCommit', 'rangeCancel']
const version = require('@fluentui/react-components/package.json').version
assert.equal(version, '9.75.0')
const code = require('esbuild').buildSync({
  absWorkingDir: __dirname, entryPoints: ['comboboxes.jsx'], bundle: true, write: false,
  nodePaths: require.resolve.paths('react'),
}).outputFiles[0].text

async function run() {
  console.log(root)
  const browser = await chromium.launch({ channel: 'chrome', headless: true })
  try {
    for (const theme of ['light', 'dark']) for (const scale of [1, 2]) {
      const page = await browser.newPage({
        offline: true, reducedMotion: 'reduce', deviceScaleFactor: scale, viewport: {width: 480, height: 520},
      })
      const cdp = await page.context().newCDPSession(page)
      const compose = text => cdp.send('Input.imeSetComposition', {
        text, selectionStart: text.length, selectionEnd: text.length,
      })
      const cases = {}
      const widgets = theme === 'light' && scale === 1 ? ['input', 'textarea', 'combo'] : ['combo']
      for (const widget of widgets) for (const scenario of scenarios) for (const mode of modes) {
        await page.goto('about:blank')
        const body = {combo: '<div id="app"></div>', input: '<input>', textarea: '<textarea></textarea>'}
        await page.setContent('<!doctype html>' + body[widget])
        if (widget === 'combo') {
          await page.evaluate(dark => {window.dark = dark}, theme === 'dark')
          await page.addScriptTag({content: code})
        }
        const field = page.locator('input, textarea')
        await field.focus()
        await page.keyboard.type('Bl')
        await page.keyboard.press(scenario.startsWith('range') ? 'Shift+ArrowLeft' : 'ArrowLeft')
        await field.evaluate((field, { events, mode }) => {
          window.trace = []
          window.read = () => [field.value, field.selectionStart, field.selectionEnd, field === document.activeElement,
            document.getElementById('log')?.textContent ?? null]
          for (const type of events) {
            document.addEventListener(type, event => {
              if (event.target !== field) return
              const initial = event.defaultPrevented
              if (mode === type) event.preventDefault()
              window.trace.push([type, event.inputType ?? null, event.data, event.isComposing ?? null,
                event.cancelable, field.value, field.selectionStart, field.selectionEnd, initial, event.defaultPrevented])
            }, true)
          }
        }, {events, mode})
        const read = () => page.evaluate(() => window.read())
        const states = [await read()]
        assert.deepEqual(states[0].slice(0, 4), ['Bl', 1, scenario.startsWith('range') ? 2 : 1, true])
        for (const text of ['n', 'ni']) {
          await compose(text)
          states.push(await read())
        }
        if (scenario.endsWith('Cancel')) await compose('')
        else await cdp.send('Input.insertText', {text: '你'})
        states.push(await read())
        const trace = await page.evaluate(() => window.trace)
        cases[[widget, scenario, mode].join('-')] = {states, trace}
      }
      fs.writeFileSync(path.join(root, theme + '-' + scale + '.json'),
        JSON.stringify({version, browser: browser.version(), cases}, null, 2))
      await page.close()
    }
  } finally {
    await browser.close()
  }
}
run().catch(error => {console.error(error); process.exitCode = 1})
