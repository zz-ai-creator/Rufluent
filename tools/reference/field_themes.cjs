const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const {capture,settle} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version, '9.75.0')
const code = require('esbuild').buildSync({entryPoints:['field_themes.jsx'],bundle:true,write:false}).outputFiles[0].text

async function run(){
  const root = fs.mkdtempSync('../../target/rust/field-themes-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome',headless:true})
  try {
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key = theme+'-'+scale
      const page = await browser.newPage({viewport:{width:832,height:480},deviceScaleFactor:scale,
        colorScheme:theme,reducedMotion:'reduce',offline:true})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark=>window.dark=dark,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-SearchBox')
      const states = []
      async function snapshot(name){
        await settle(page)
        const rows = await page.evaluate(()=>Array.from(document.querySelectorAll('[role="group"]'), node=>{
          const {x,y,width,height}=node.getBoundingClientRect()
          const editor = node.querySelector('input,select,textarea,button')
          const css = getComputedStyle(editor||node.firstChild)
          return {name:node.getAttribute('aria-label'),box:[x,y,width,height],color:css.color}
        }))
        assert.equal(rows.length,19)
        const hashes=await capture(page,root+'/'+key+'-'+name+'.png',{frozen:true})
        states.push({name,rows,hashes})
      }
      await snapshot('custom')
      for(const name of ['Outline','Disabled','Search','Number','Options','Entry','List','Notes']){
        const [x,y,w,h] = states[0].rows.find(item=>item.name===name).box
        await page.mouse.move(x+w/2,y+h/2)
        await snapshot(name)
      }
      for(const name of ['standard','restore']){
        await page.mouse.click(48,32)
        await page.mouse.move(1,1)
        await snapshot(name)
      }
      assert.deepEqual(states[0].hashes,states.at(-1).hashes)
      assert.notDeepEqual(states[0].hashes,states.at(-2).hashes)
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states},null,2))
      await page.close()
    }
  } finally { await browser.close() }
}
run().catch(e=>{console.error(e);process.exitCode=1})
