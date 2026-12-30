// Diagnose raster differences without changing the normal six-state comparison.
const fs = require('node:fs')
const path = require('node:path')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const {capture, settle} = require('./stable.cjs')

async function run() {
  const reference = process.argv[2]
  assert(reference, 'Pass a local-direction AvatarGroup reference folder')
  const version = require('./node_modules/@fluentui/react-components/package.json').version
  assert.equal(version, '9.75.0')
  const code = require('esbuild').buildSync({
    entryPoints:['avatar_groups.jsx'], bundle:true, write:false
  }).outputFiles[0].text
  const root = fs.mkdtempSync('../../target/rust/avatar-cold-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome', headless:true})
  try {
    for (const theme of ['light','dark']) for (const scale of [1,2]) {
      const key = theme+'-'+scale
      const source = JSON.parse(fs.readFileSync(path.join(reference,key+'.json')))
      assert(source.version === version && source.localDir && !source.direction)
      const state = source.states[2]
      assert.equal(state.action,'Enter')
      const page = await browser.newPage({
        viewport:{width:360,height:520}, deviceScaleFactor:scale, reducedMotion:'reduce', offline:true
      })
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark=>Object.assign(window,{dark,localDir:true,initialLarge:true}), theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-AvatarGroup')
      await settle(page)
      await page.keyboard.press('Tab')
      const hashes = await capture(page,path.join(root,key+'.png'),{store:root+'/frames'})
      const groups = await page.evaluate(()=>{
        const box = el=>{
          const {x,y,width,height}=el.getBoundingClientRect()
          return [x,y,width,height]
        }
        return [...document.querySelectorAll('.fui-AvatarGroup')].map(g=>({
          name:g.getAttribute('aria-label'),box:box(g),
          children:[...g.querySelectorAll('[role=img]')].map(a=>[a.getAttribute('aria-label'),box(a)])
        }))
      })
      const rect = b=>[b.x,b.y,b.width,b.height]
      assert.deepEqual(groups,state.groups.map(g=>({
        name:g.name,box:rect(g.box),children:g.items.map(a=>[a.name,rect(a.avatar)])
      })))
      assert.equal(await page.evaluate(()=>document.activeElement.innerText),'Resize')
      fs.writeFileSync(path.join(root,key+'.json'),JSON.stringify({hashes,groups}))
      await page.close()
    }
  } finally { await browser.close() }
}
run().catch(e=>{console.error(e); process.exitCode=1})
