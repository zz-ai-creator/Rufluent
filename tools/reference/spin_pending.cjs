// Run from tools/reference. Keep the workspace output and browser profile under target/rust.
const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const local = require('node:module').createRequire(path.resolve('spin_pending.jsx'))
const version = local('@fluentui/react-components/package.json').version
assert.equal(version, '9.75.0')
const output = path.resolve(process.argv[2] || '../../target/rust')
const relative = path.relative(path.resolve('../../target/rust'), output)
assert(!relative.startsWith('..') && !path.isAbsolute(relative))
const root = fs.mkdtempSync(path.join(output, 'spin-pending-web-'))
console.log(root)
process.env.TEMP = process.env.TMP = process.env.TMPDIR = root
const {chromium} = local('playwright-core')
const code = local('esbuild').buildSync({
  stdin:{contents:fs.readFileSync(path.join(__dirname,'spin_pending.jsx'),'utf8'),
    resolveDir:process.cwd(),loader:'jsx'},
  bundle:true,write:false
}).outputFiles[0].text

async function run() {
  const browser = await chromium.launch({channel:'chrome',headless:true})
  try {
    let first
    for (const theme of ['light','dark']) for (const scale of [1,2]) {
      const page = await browser.newPage({
        viewport:{width:320,height:220}, offline:true, deviceScaleFactor:scale,
      })
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark=>window.dark=dark, theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('input')
      const cdp = await page.context().newCDPSession(page)
      await cdp.send('Accessibility.enable')
      const rows = []
      for (const name of ['defaultNull','controlledNull','missing']) {
        const field = page.locator('input[aria-label="'+name+'"]')
        await field.focus()
        for (const action of ['focus','type 6','Escape','ArrowUp','End','Home']) {
          if (action==='type 6') {
            await page.keyboard.press('Control+a')
            await page.keyboard.type('6')
          } else if (action!=='focus') await page.keyboard.press(action)
          const state = await field.evaluate(el=>({
            value:el.value, now:el.getAttribute('aria-valuenow'), text:el.getAttribute('aria-valuetext'),
            focused:el===document.activeElement, requests:window.requests.splice(0),
            disabled:Array.from(el.parentElement.querySelectorAll('button'), b=>b.disabled),
          }))
          assert.equal(state.focused,true)
          assert.equal(state.disabled.length,2)
          const matches = (await cdp.send('Accessibility.getFullAXTree')).nodes.filter(
            n=>n.name?.value===name && n.role?.value==='spinbutton')
          assert.equal(matches.length,1)
          const ax = matches[0]
          const axText = ax.properties.find(v=>v.name==='valuetext')?.value.value
          assert.equal(axText,state.value)
          rows.push({name,action,...state,ax:ax.value.value,axText})
        }
      }
      assert.deepEqual([rows[0],rows[6],rows[12]].map(r=>[r.value,r.now,r.text,r.ax]),
        [['Pending',null,null,0],['Pending',null,'Pending',0],['0','0',null,3]])
      if (first) assert.deepEqual(rows, first)
      else first = rows
      fs.writeFileSync(path.join(root,theme+'-'+scale+'.json'),
        JSON.stringify({version,browser:browser.version(),theme,scale,rows},null,2))
      console.log(theme,scale,rows.length)
      await page.close()
    }
  } finally {
    await browser.close()
  }
}
run().catch(e=>{console.error(e);process.exitCode=1})
