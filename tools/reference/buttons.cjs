const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const {capture} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code = require('esbuild').buildSync({entryPoints:['buttons.jsx'],bundle:true,minify:true,write:false}).outputFiles[0].text
const toggle=process.argv.includes('--toggle')
async function run(){
  const root = fs.mkdtempSync('../../target/rust/'+(toggle?'toggles':'buttons')+'-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome',headless:true})
  try {
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key = theme+'-'+scale
      const page = await browser.newPage({viewport:{width:480,height:toggle?728:704},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0">')
      await page.evaluate(flags=>Object.assign(window,flags),{toggle,dark:theme==='dark'})
      await page.addScriptTag({content:code})
      await page.waitForSelector('button')
      const states={}
      async function record(name){
        const frames=await capture(page,root+'/'+key+'-'+name+'.png',{store:root+'/frames'})
        const state=await page.evaluate(()=>({
          focus:document.activeElement.tagName==='BUTTON'?document.activeElement.textContent:null,
          events:window.events,
          rows:Array.from(document.querySelectorAll('button'),el=>{
            const css=getComputedStyle(el)
            const {x,y,width,height}=el.getBoundingClientRect()
            const {color,backgroundColor,borderColor,padding,borderRadius,boxShadow,fontSize,lineHeight,fontWeight}=css
            return {label:el.textContent,pressed:el.getAttribute('aria-pressed'),disabled:el.disabled,x,y,width,height,color,backgroundColor,borderColor,padding,borderRadius,boxShadow,fontSize,lineHeight,fontWeight}
          })
        }))
        assert.equal(state.rows.length,60)
        assert(state.rows.every(r=>r.x+r.width<=480&&r.y+r.height<=(toggle?728:704)))
        states[name]={frames,...state}
        fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states},null,2))
      }
      await record('rest')
      for(let n=0;n<12;n++) await page.keyboard.press('Tab')
      await record('focus')
      await page.keyboard.press('Space')
      for(const label of ['A2','B5','C8','A11','B14','D14']){
        const r=states.rest.rows.find(b=>b.label===label)
        await page.mouse.move(r.x+r.width/2,r.y+r.height/2)
        await record(label+'-hover')
        await page.mouse.down()
        await record(label+'-press')
        await page.mouse.up()
      }
      await record('end')
      if(toggle){
        const selected=(frame,label)=>states[frame].rows.find(r=>r.label===label).pressed
        for(const label of ['C4','A2','B5','C8']) assert.notEqual(selected('rest',label),selected('end',label))
        for(const label of ['A11','B14','D14']) assert.equal(selected('rest',label),selected('end',label))
        assert.equal(selected('rest','A11'),'false')
        const controlled=[]
        for(const label of ['A11','A12','A12']){
          const control=page.getByRole('button',{name:label,exact:true})
          await control.click()
          const pressed=await control.getAttribute('aria-pressed')
          assert.equal(pressed,'false')
          controlled.push({label,pressed})
        }
        fs.writeFileSync(root+'/'+key+'-controlled.json',JSON.stringify(controlled,null,2))
      }
      await page.close()
    }
  } finally {await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
