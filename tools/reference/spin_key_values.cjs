// Run from tools/reference. An optional output parent must be under target/rust.
const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const local = require('node:module').createRequire(path.resolve('spin_key_values.jsx'))
const base = path.resolve('../../target/rust')
const output = path.resolve(process.argv[2] || base)
const relative = path.relative(base, output)
assert(!relative.startsWith('..') && !path.isAbsolute(relative))
const root = fs.mkdtempSync(path.join(output, 'spin-key-values-web-'))
console.log(root)
process.env.TEMP = process.env.TMP = process.env.TMPDIR = root
const {chromium} = local('playwright-core')
const version = local('@fluentui/react-components/package.json').version
assert.equal(version, '9.75.0')
const code = local('esbuild').buildSync({
  stdin:{contents:fs.readFileSync(path.join(__dirname, 'spin_key_values.jsx'), 'utf8'),
    resolveDir:process.cwd(), loader:'jsx'},
  bundle:true, write:false
}).outputFiles[0].text
const names = ['Local','Accepted','Rejected','Model']
const keys = ['ArrowUp','ArrowDown','PageUp','PageDown','End','ArrowUp','Home','ArrowDown','Enter']

async function collect(page, theme) {
  await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
  await page.evaluate(dark => window.dark = dark, theme === 'dark')
  await page.addScriptTag({content:code})
  await page.waitForSelector('#bound')
  await page.evaluate(async keys => {
    await document.fonts.ready
    window.events = []
    window.read = el => {
      const raw = el.getAttribute('aria-valuenow')
      if (raw !== el.ariaValueNow) throw Error('ariaValueNow mismatch')
      return {value:el.value, raw, selection:[el.selectionStart,el.selectionEnd],
        active:document.activeElement.getAttribute('aria-label')}
    }
    for (const phase of ['keydown','keyup']) {
      document.addEventListener(phase, event => {
        if (keys.includes(event.key)) {
          window.events.push({phase,key:event.key,target:event.target.getAttribute('aria-label'),
            prevented:event.defaultPrevented, ...window.read(event.target)})
        }
      }, false)
    }
  }, keys)
  const rows = []
  for (const name of names) {
    const input = page.locator('input[aria-label="'+name+'"]')
    const save = async (action, phase=null) => {
      const {events,...state} = await input.evaluate(el => ({
        events:window.events.splice(0), after:window.read(el),
        bound:document.getElementById('bound').textContent.split(':').map(Number),
        requests:window.requests.splice(0),
      }))
      assert.equal(state.after.active,name)
      assert.equal(events.length,phase ? 1 : 0)
      const event = events[0] ?? null
      if (event) {
        assert.equal(event.key,action)
        assert.equal(event.phase,phase)
        assert.equal(event.target,name)
        assert.equal(event.active,name)
        assert.equal(event.prevented,phase==='keydown' && ['PageUp','PageDown'].includes(action))
      }
      rows.push({name,action,phase,event,...state})
    }
    await input.focus()
    await page.keyboard.press('ArrowLeft')
    await save('start')
    for (const key of keys) {
      if (key==='Enter') {
        await page.keyboard.press('Control+a')
        await page.keyboard.type('3.5')
        await save('type 3.5')
      }
      await page.keyboard.down(key)
      await save(key,'keydown')
      await page.keyboard.up(key)
      await save(key,'keyup')
    }
  }
  return rows
}

async function run() {
  const browser = await chromium.launch({channel:'chrome',headless:true})
  try {
    let first
    for (const theme of ['light','dark']) for (const scale of [1,2]) {
      const page = await browser.newPage({offline:true,viewport:{width:900,height:480},deviceScaleFactor:scale})
      const rows = await collect(page, theme)
      assert.equal(rows.length,80)
      fs.writeFileSync(path.join(root,theme+'-'+scale+'.json'),
        JSON.stringify({version,browser:browser.version(),theme,scale,rows},null,2))
      if (first) assert.deepEqual(rows,first)
      first ??= rows
      console.log(browser.version(),theme,scale,rows.length)
      await page.close()
    }
  } finally {
    await browser.close()
  }
}
run().catch(e=>{console.error(e);process.exitCode=1})
