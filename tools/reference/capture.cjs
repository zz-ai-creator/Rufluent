const fs = require('node:fs')
const {chromium} = require('playwright-core')
const {capture} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
require('node:assert/strict').equal(version,'9.75.0')
const code = require('esbuild').buildSync({entryPoints:['pilot.jsx'],bundle:true,minify:true,write:false}).outputFiles[0].text
async function run(){
  const base = '../../target/rust/reference'
  fs.mkdirSync(base,{recursive:true})
  const root = fs.mkdtempSync(base+'/run-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome',headless:true})
  try {
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key = theme+'-'+scale
      const page = await browser.newPage({viewport:{width:320,height:200},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0">')
      await page.evaluate(dark=>window.dark=dark,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('#field')
      const states = {}
      async function sample(name){
        const frames = await capture(page,root+'/'+key+'-'+name+'.png',{store:root+'/frames'})
        const data = await page.evaluate(()=>{
          const boxes = {}
          for(const id of ['text','button','field','input']){
            const el = document.querySelector(id==='input'?id:'#'+id)
            const css = getComputedStyle(el)
            const {x,y,width,height} = el.getBoundingClientRect()
            boxes[id]={x,y,width,height,...Object.fromEntries(['fontFamily','fontSize','lineHeight','fontWeight','color','backgroundColor','border','borderBottom','borderRadius','padding','minWidth'].map(k=>[k,css[k]]))}
          }
          return {boxes,events:window.events,focus:document.activeElement.tagName,value:document.querySelector('input').value}
        })
        states[name]={frames,...data}
        fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states},null,2))
      }
      await sample('rest')
      await page.keyboard.press('Tab')
      await sample('focus')
      await page.keyboard.press('Space')
      await page.keyboard.press('Tab')
      await page.keyboard.type('AB')
      await sample('edit')
      await page.close()
    }
  } finally {await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
