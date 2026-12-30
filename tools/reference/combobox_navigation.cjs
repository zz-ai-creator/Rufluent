// Behavior only. Keep each sequence in a new page and collect the actual DOM after each key.
const assert = require('node:assert/strict')
const path = require('node:path')
const fs = require('node:fs')
const {chromium} = require('playwright-core')
const {settle} = require('./stable.cjs')
const version = require('@fluentui/react-components/package.json').version
assert.equal(version, '9.75.0')
const root = path.resolve(__dirname,'../../target/rust')
fs.mkdirSync(root,{recursive:true})
const out = fs.mkdtempSync(path.join(root,'combo-navigation-web-'))
console.log(out)
process.env.TMP = process.env.TEMP = process.env.TMPDIR = out
const src = fs.readFileSync(path.join(__dirname,'combobox_navigation.jsx'),'utf8')
const plans = require('./combobox_navigation.json')
const code = require('esbuild').buildSync({
  stdin:{contents:src, loader:'jsx', resolveDir:path.dirname(require.resolve('react/package.json'))},bundle:true,write:false
}).outputFiles[0].text
fs.writeFileSync(path.join(out,'source.jsx'),src)
async function run(){
  const browser = await chromium.launch({channel:'chrome',headless:true})
  try {
    assert.match(browser.version(),/^159\./)
    for(const theme of ['light','dark']) for(const scale of [1,2]) for(const [name,keys] of Object.entries(plans)){
      const page = await browser.newPage({offline:true,locale:'en-US',viewport:{width:480,height:520},
        deviceScaleFactor:scale,reducedMotion:'reduce'})
      const errors=[]
      page.on('pageerror',e=>errors.push(e.message))
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div>')
      await page.evaluate(dark=>{window.dark=dark}, theme==='dark')
      await page.addScriptTag({content:code})
      const editor=page.getByRole('combobox')
      await editor.focus()
      const states=[]
      for(const key of keys){
        await page.keyboard.press(key)
        await settle(page)
        const state=await editor.evaluate(e=>{
          const id=e.getAttribute('aria-activedescendant')
          const item=id && document.getElementById(id)
          return {
            value:e.value, expanded:e.getAttribute('aria-expanded')==='true',
            focused:document.activeElement===e,
            current:id ? item?.textContent ?? 'unresolved' : null,
            rows:Array.from(document.querySelectorAll('[role="option"]'),x=>x.textContent),
            history:document.getElementById('history').textContent
          }
        })
        // Preserve a dangling ID separately from an absent active descendant.
        states.push(state)
      }
      assert.deepEqual(errors,[])
      const record={theme,scale,name,keys,states,browser:browser.version(),version}
      fs.writeFileSync(path.join(out,theme+'-'+scale+'-'+name+'.json'),JSON.stringify(record,null,2))
      await page.close()
    }
  } finally {await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
