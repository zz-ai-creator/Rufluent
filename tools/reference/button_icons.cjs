const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const {buttonHistory}=require('./button_history.cjs')
const status=process.argv[2]==='--status'
assert.equal(process.argv.length,status?3:2)
const code=require('esbuild').buildSync({entryPoints:['button_icons.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/button-icons-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const key=theme+'-'+scale,states={}
      const page=await browser.newPage({offline:true,viewport:{width:480,height:352},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(d=>window.dark=d,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('button')
      await settle(page)
      const buttons=page.locator('button')
      const names=['Add','Remove','Refresh','Back','Forward','Zoom','Pin','Follow','Star','Sort','Print','Share','Edit','Keep','Locked']
      for(const name of names)assert.equal(await page.getByRole('button',{name,exact:true}).count(),1,name)
      async function record(name){
        const history=status?await buttonHistory(page,','):undefined
        const frames=await capture(page,root+'/'+key+'-'+name+'.png',{store:root+'/frames'})
        const rows=await buttons.evaluateAll(nodes=>nodes.map(el=>{
          const {x,y,width,height}=el.getBoundingClientRect()
          const svg=el.querySelector('svg')
          const icon=svg.getBoundingClientRect()
          return {x,y,width,height,focus:el===document.activeElement,disabled:el.disabled,
            pressed:el.getAttribute('aria-pressed'),fill:getComputedStyle(svg.querySelector('path')).fill,
            radius:getComputedStyle(el).borderRadius,
            icon:{x:icon.x,y:icon.y,width:icon.width,height:icon.height}}
        }))
        states[name]={frames,rows,history,events:await page.evaluate(()=>window.events)}
      }
      await record('rest')
      await page.keyboard.press('Tab')
      await record('focus')
      await page.keyboard.press('Space')
      for(let i=0;i<6;i++)await page.keyboard.press('Tab')
      await page.keyboard.press('Enter')
      await record('pin')
      for(const i of [2,4,7,10,13,14]){
        const r=states.rest.rows[i].icon
        await page.mouse.move(Math.round(r.x+r.width/2),Math.round(r.y+r.height/2))
        await record('hover'+i)
        await page.mouse.down()
        await record('press'+i)
        await page.mouse.up()
      }
      await record('end')
      assert.equal(states.rest.rows[0].radius,'4px')
      assert.equal(states.focus.rows[0].radius,'2px')
      assert.equal(states.pin.rows[6].radius,'2px')
      assert.deepEqual(states.rest.rows.slice(0,3).map(r=>[r.width,r.height]),[[24,24],[32,32],[40,40]])
      assert.deepEqual(states.rest.rows.slice(9,12).map(r=>[r.width,r.height]),[[48,50],[52,54],[56,58]])
      assert.equal(states.pin.rows[6].pressed,'true')
      assert.equal(states.end.rows[7].pressed,'true')
      assert.equal(states.end.rows[13].pressed,'true')
      assert.deepEqual(states.end.events,[0,6,2,4,7,10,13])
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,names,states,browser:browser.version()},null,2))
      console.log(key,states.rest.rows.map(r=>[r.width,r.height]))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
