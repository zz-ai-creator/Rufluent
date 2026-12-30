const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const {capture,settle} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version, '9.75.0')
const code = require('esbuild').buildSync({entryPoints:['status_themes.jsx'],bundle:true,write:false}).outputFiles[0].text

async function run(){
  const root = fs.mkdtempSync('../../target/rust/status-themes-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome',headless:true})
  try {
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key = theme+'-'+scale
      const page = await browser.newPage({viewport:{width:608,height:512},deviceScaleFactor:scale,
        colorScheme:theme,reducedMotion:'reduce',offline:true})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark=>window.dark=dark,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-Toast')
      const states = []
      async function snapshot(name){
        await settle(page)
        const rows=await page.evaluate(()=>Array.from(document.querySelectorAll('div[role="group"][aria-label]'),el=>{
          const {x,y,width,height}=el.getBoundingClientRect()
          const nodes=Array.from(el.querySelectorAll('*'),child=>{
            const css=getComputedStyle(child)
            return {tag:child.localName,color:css.color,fill:css.backgroundColor}
          })
          return {name:el.getAttribute('aria-label'),box:[x,y,width,height],nodes}
        }))
        assert.equal(rows.length,19,JSON.stringify(rows.map(r=>r.name)))
        assert(rows.every(r=>r.box[3]>0&&r.box[1]+r.box[3]<=512))
        const hashes=await capture(page,root+'/'+key+'-'+name+'.png',{frozen:true})
        states.push({name,rows,hashes})
      }
      await snapshot('custom')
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
