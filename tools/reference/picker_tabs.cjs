const path = require('node:path')
const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const {settle} = require('./stable.cjs')
const version = require('@fluentui/react-components/package.json').version
const jsx = fs.readFileSync(path.join(__dirname, 'picker_tabs.jsx'), 'utf8')
const code = require('esbuild').buildSync({
  stdin: {contents:jsx, resolveDir:__dirname, loader:'jsx'}, bundle:true, write:false
}).outputFiles[0].text

async function main() {
  assert.equal(version, '9.75.0')
  const dir = fs.mkdtempSync(path.resolve(__dirname, '../../target/rust/picker-tabs-web-'))
  console.log(dir)
  process.env.TMP = process.env.TEMP = process.env.TMPDIR = dir
  fs.writeFileSync(path.join(dir,'source.jsx'), jsx)
  const browser = await chromium.launch({channel:'chrome'})
  try {
    const data = {version, browser:browser.version(), states:{}}
    assert.match(data.browser, /^159\./)
    for (const theme of ['light','dark']) for (const scale of [1,2]) {
      const page = await browser.newPage({offline:true, viewport:{width:360,height:480}, deviceScaleFactor:scale})
      const errors = []
      page.on('pageerror', e => errors.push(e.message))
      await page.setContent('<body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark => window.dark = dark, theme === 'dark')
      await page.addScriptTag({content:code})
      const cdp = await page.context().newCDPSession(page)
      const states = data.states[theme+'-'+scale] = []
      await page.getByRole('button',{name:'Toggle'}).waitFor()
      for (const action of ['focus Toggle', 'Tab', 'Shift+Tab', 'focus Color', 'ArrowDown', 'Enter', 'Tab', 'focus City', 'ArrowDown', 'Enter', 'Tab', 'focus Toggle', 'Enter', 'Tab', 'Tab', 'Tab', 'Shift+Tab', 'Shift+Tab', 'Shift+Tab', 'Enter', 'Tab', 'Tab', 'Tab', 'Tab', 'Shift+Tab', 'Shift+Tab', 'Shift+Tab', 'Shift+Tab', 'Enter', 'Tab', 'Tab', 'Shift+Tab', 'Shift+Tab', 'Enter', 'Tab', 'Shift+Tab']) {
        if (action.startsWith('focus ')) await page.getByLabel(action.slice(6),{exact:true}).focus()
        else await page.keyboard.press(action)
        await settle(page)
        const row = await page.evaluate(() => {
          const [color,city] = document.querySelectorAll('[role="combobox"]')
          return [document.activeElement.getAttribute('aria-label'), color.value,
            city.textContent, ...[color,city].map(el => el.getAttribute('aria-expanded') === 'true')]
        })
        const {nodes} = await cdp.send('Accessibility.getFullAXTree')
        const city = nodes.filter(n => !n.ignored && n.role.value === 'combobox' && n.name?.value === 'City')
        assert.equal(city.length, 1)
        states.push([...row, city[0].value?.value ?? null])
      }
      assert.deepEqual(errors, [])
      assert.deepEqual(states, data.states['light-1'])
      await page.close()
    }
    fs.writeFileSync(path.join(dir,'reference.json'), JSON.stringify(data,null,2))
    console.log(data.states['light-1'])
  } finally { await browser.close() }
}
main().catch(e=>{console.error(e);process.exitCode=1})
