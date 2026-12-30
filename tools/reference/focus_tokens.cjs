const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const version = require('./node_modules/@fluentui/react-components/package.json').version
const code = require('esbuild').buildSync({entryPoints:['focus_tokens.jsx'],bundle:true,write:false}).outputFiles[0].text

async function inspect(){
  // Enter keyboard modality before focusing each part, including radio siblings.
  const targets = Array.from(document.querySelectorAll('button,input,li,[tabindex]'))
    .filter(e=>!e.matches('i,.fui-TeachingPopoverCarouselNav'))
  const rows = []
  for(const el of targets){
    el.focus()
    await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))
    if(document.activeElement!==el) throw Error('Missing focus '+el.outerHTML)
    const matches = []
    for(const node of document.querySelectorAll('body *')){
      for(const pseudo of [null,'::before','::after']){
        const c=getComputedStyle(node,pseudo)
        if(pseudo && c.content==='none') continue
        for(const prop of ['outline','borderTop']){
          if(c[prop]==='2px solid rgb(205, 19, 111)'){
            matches.push({owner:node.classList[0],pseudo,prop,value:c[prop]})
          }
        }
      }
    }
    rows.push({target:el.classList[0],label:el.getAttribute('aria-label')||el.textContent,matches})
  }
  return rows
}

async function run(){
  assert.equal(version,'9.75.0')
  const root=fs.mkdtempSync('../../target/rust/focus-token-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try {
    for(const theme of ['light','dark']){
      const page=await browser.newPage({viewport:{width:1024,height:1380},colorScheme:theme,reducedMotion:'reduce',offline:true})
      await page.setContent('<!doctype html><div id="app" style="width:320px"></div>')
      await page.evaluate(value=>window.dark=value,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-ToastContainer')
      await page.keyboard.press('Tab')
      const rows=await page.evaluate(inspect)
      fs.writeFileSync(root+'/'+theme+'.json',JSON.stringify({version,browser:browser.version(),rows},null,2))
      assert.equal(rows.length,19)
      for(const row of rows) assert.equal(row.matches.length,1,row.target)
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
