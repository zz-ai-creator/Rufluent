const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const {capture,settle} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version, '9.75.0')
const code = require('esbuild').buildSync({entryPoints:['identity_themes.jsx'],bundle:true,write:false}).outputFiles[0].text

async function run(){
  const root = fs.mkdtempSync('../../target/rust/identity-themes-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome',headless:true})
  try {
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key = theme+'-'+scale
      const page = await browser.newPage({viewport:{width:360,height:248},deviceScaleFactor:scale,
        colorScheme:theme,reducedMotion:'no-preference',offline:true})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark=>window.dark=dark,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-Persona')
      const states = []
      for(const name of ['custom','standard','restore']){
        if(name==='standard' || name==='restore'){
          await page.mouse.click(180,32)
          await page.mouse.move(1,1)
        }
        await settle(page)
        const rows = await page.evaluate(()=>{
          const parts = []
          for(const node of document.querySelectorAll('button,.fui-Avatar,.fui-Badge')){
            const {x,y,width,height}=node.getBoundingClientRect()
            const css=getComputedStyle(node)
            const avatar=node.classList.contains('fui-Avatar')
            parts.push({name:avatar?node.getAttribute('aria-label'):node.textContent,
              box:[x,y,width,height],color:css.color,background:css.backgroundColor,
              border:css.borderTopColor})
          }
          return parts
        })
        assert.equal(rows.length,14)
        const hashes=await capture(page,root+'/'+key+'-'+name+'.png',{frozen:true})
        states.push({name,rows,hashes})
      }
      assert.deepEqual(states[0].hashes,states[2].hashes)
      assert.notEqual(states[0].hashes[0],states[1].hashes[0])
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states},null,2))
      await page.close()
    }
  } finally { await browser.close() }
}
run().catch(e=>{console.error(e);process.exitCode=1})
