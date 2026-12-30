// Run from tools/reference with the pinned React dependencies.
const fs = require('node:fs')
const path = require('node:path')
const assert = require('node:assert/strict')
const ref = __dirname
const { chromium } = require('playwright-core')
const { settle } = require(path.join(ref, 'stable.cjs'))
const version = require('@fluentui/react-components/package.json').version
assert.equal(version, '9.75.0')
const root = path.join(ref, '../../target/rust')
fs.mkdirSync(root, {recursive: true})
const out = fs.mkdtempSync(path.join(root, 'combo-toggle-web-'))
console.log(out)
process.env.TMP = process.env.TEMP = process.env.TMPDIR = out
const src = fs.readFileSync(path.join(ref, 'comboboxes.jsx'), 'utf8')
  .replace('function Page(){', `function Page(){
  const [locked, setLocked] = React.useState(false)
  function toggle(event){
    if (!event.ctrlKey) return
    if (event.key === 'g') { event.preventDefault(); setLocked(v => !v) }
    if (event.key === 'j') {
      event.preventDefault()
      document.querySelector('.fui-Combobox__expandIcon').click()
    }
  }`)
  .replace('<div style=', '<div onKeyDownCapture={toggle} style=')
  .replace('<Combobox aria-label=', '<Combobox disabled={locked} aria-label=')
fs.writeFileSync(path.join(out,'toggle.jsx'),src)
const code = require('esbuild').buildSync({
  stdin:{contents:src, loader:'jsx', resolveDir:ref},bundle:true,write:false
}).outputFiles[0].text
const actions=['focus','Control+g','Tab','Shift+Tab','Control+j','Control+g',
  'Tab','Tab','Tab','Shift+Tab','Shift+Tab','Shift+Tab','Control+g',
  'Tab','Shift+Tab','Control+g','Tab','Tab','Enter','Escape']
async function run(){
  const browser = await chromium.launch({channel:'chrome', headless:true})
  try {
    assert.match(browser.version(), /^159\./)
    for (const theme of ['light','dark']) for (const scale of [1,2]) {
      const page = await browser.newPage({offline:true,locale:'en-US',viewport:{width:480,height:520},
        deviceScaleFactor:scale,reducedMotion:'reduce'})
      const errors=[]
      page.on('pageerror',e=>errors.push(e.message))
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div>')
      await page.evaluate(t=>window.dark=t==='dark',theme)
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-Combobox__expandIcon')
      await page.evaluate(()=>{
        window.arrow=document.querySelector('.fui-Combobox__expandIcon')
        window.clicks=0
        document.addEventListener('click',e=>{if (e.composedPath().includes(window.arrow)) ++window.clicks},true)
      })
      const states=[]
      for (const action of actions) {
        if (action==='focus') await page.getByRole('button',{name:'Before'}).focus()
        else await page.keyboard.press(action)
        await settle(page)
        states.push(await page.evaluate(()=>{
          const input=document.querySelector('input'), arrow=document.querySelector('.fui-Combobox__expandIcon')
          const target=document.activeElement
          return {focused:target===arrow?'Open Colors':target===input?'Colors':target===document.body?null:target.textContent,
            same:window.arrow===arrow, disabled:input.disabled, arrowDisabled:arrow.getAttribute('aria-disabled')==='true',
            order:arrow.tabIndex, expanded:input.getAttribute('aria-expanded')==='true',
            history:document.querySelector('#log').textContent, clicks:window.clicks}
        }))
      }
      assert.deepEqual(errors,[])
      assert.ok(states.every(s=>s.same))
      assert.deepEqual(states.map((s,i)=>s.disabled?i:null).filter(i=>i!==null),[1,2,3,4,12,13,14])
      assert.equal(states[4].clicks,1)
      fs.writeFileSync(path.join(out,theme+'-'+scale+'.json'),JSON.stringify({version,browser:browser.version(),theme,scale,actions,states},null,2))
      await page.close()
    }
  } finally { await browser.close() }
}
run().catch(error=>{console.error(error); process.exitCode=1})
