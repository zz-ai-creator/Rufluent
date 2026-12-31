// Authoring only. The native checks never import Playwright or Node.
const fs = require('node:fs')
const path = require('node:path')
const assert = require('node:assert/strict')
const { chromium } = require('playwright-core')
const { capture, settle } = require('./stable.cjs')
const { createHash } = require('node:crypto')

async function generate(folder) {
  const lock = require('./package-lock.json').packages
  for(const name of Object.keys({...lock[''].dependencies,...lock[''].devDependencies})){
    assert.equal(require('./node_modules/'+name+'/package.json').version,lock['node_modules/'+name].version,name)
  }
  const {table, fonts} = JSON.parse(fs.readFileSync(path.join(folder,'request.json')))
  const data = fs.readFileSync('../visual/fonts/InterVariable.ttf')
  assert.equal(createHash('sha256').update(data).digest('hex'), fonts['Inter Variable'])
  const bundle = require('esbuild').buildSync({
    entryPoints:['portable.jsx'],bundle:true,write:false,define:{'process.env.NODE_ENV':'"production"'}
  }).outputFiles[0].text
  const browser = await chromium.launch({channel:'chrome', headless:true})
  try {
    const observations = {}
    for (const [key, test] of Object.entries(table)) {
      const dest = path.join(folder,'baseline',key)
      fs.mkdirSync(dest,{recursive:true})
      const {width,height,scale,theme,states} = test
      const page = await browser.newPage({viewport:{width,height},deviceScaleFactor:scale,
        reducedMotion:'reduce',locale:'en-US',colorScheme:theme})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(async ({bytes,theme})=>{
        const face = new FontFace('Inter Variable',Uint8Array.from(atob(bytes),c=>c.charCodeAt(0)),{weight:'100 900'})
        document.fonts.add(await face.load())
        window.dark = theme === 'dark'
      },{bytes:data.toString('base64'),theme})
      await page.addScriptTag({content:bundle})
      await page.waitForSelector('.fui-Label')
      const client = await page.context().newCDPSession(page)
      await client.send('DOM.enable')
      await client.send('CSS.enable')
      const {root} = await client.send('DOM.getDocument')
      const {nodeIds} = await client.send('DOM.querySelectorAll',{nodeId:root.nodeId,selector:'button,label'})
      assert.equal(nodeIds.length,4)
      observations[key] = {}
      for(const state of states){
        for(const op of state.actions) {
          if(op.key) await page.keyboard.press(op.key)
          else if(op.move) await page.mouse.move(...op.move)
          else throw Error('Unknown action')
        }
        await settle(page)
        const controls = await page.locator('button,label').evaluateAll(nodes=>nodes.map(el=>{
          const {x,y,width,height}=el.getBoundingClientRect()
          const range=document.createRange()
          range.selectNodeContents(el)
          return {text:el.textContent,textWidth:range.getBoundingClientRect().width,
            box:[x,y,width,height],focused:document.activeElement===el,
            disabled:!!el.disabled,pressed:el.getAttribute('aria-pressed')}
        }))
        assert.deepEqual(controls.map(c=>c.text),['Create','Pin','Delete','Project'])
        assert.equal(controls.findIndex(c=>c.focused),state.focus)
        assert.equal(controls[1].pressed,String(state.pressed))
        assert.equal(controls[2].disabled,true)
        for (const [i,nodeId] of nodeIds.entries()){
          const {fonts:used} = await client.send('CSS.getPlatformFontsForNode',{nodeId})
          assert.equal(used.length,1,JSON.stringify(used))
          assert.ok(used[0].isCustomFont && used[0].glyphCount>0 && used[0].familyName==='Inter Variable',
            JSON.stringify(used))
          controls[i].font = used[0]
        }
        const samples = await capture(page,path.join(dest,state.id+'.png'),{store:path.join(folder,'stable')})
        observations[key][state.id] = {controls,samples}
      }
      await page.close()
    }
    fs.writeFileSync(path.join(folder,'observed.json'),JSON.stringify({chrome:browser.version(),observations}))
  } finally { await browser.close() }
}
generate(process.argv[2]).catch(e=>{console.error(e);process.exitCode=1})
