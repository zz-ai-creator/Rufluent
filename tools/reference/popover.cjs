const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['popover.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(){
  const root='../../.local/m10/popover'
  fs.mkdirSync(root,{recursive:true})
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{}}
  try{
    for(const scheme of ['light','dark'])for(const scale of [1,2]){
      const key=scheme+'-'+scale
      const trace=report.cases[key]=[]
      const page=await browser.newPage({viewport:{width:640,height:480},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(v=>window.scheme=v,scheme)
      await page.addScriptTag({content:code})
      await page.waitForSelector('button')
      for(const action of ['Tab','Enter','Escape','Medium','Review','After','Large','outside','Default','Escape']){
        if(action==='outside')await page.mouse.click(600,400)
        else if(['Tab','Enter','Escape'].includes(action))await page.keyboard.press(action)
        else await page.getByRole('button',{name:action,exact:true}).click({timeout:3000})
        await page.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done()))))
        await settle(page)
        const state=await page.evaluate(()=>{
          const surface=document.querySelector('.fui-PopoverSurface')
          const boxes={}
          for(const el of [...document.querySelectorAll('button'),...(surface?[surface]:[])]){
            const {x,y,width,height}=el.getBoundingClientRect()
            boxes[el===surface?'surface':el.innerText]={x,y,width,height,expanded:el.getAttribute('aria-expanded')}
          }
          return {boxes,events:window.events,role:surface?.getAttribute('role'),
            focus:document.activeElement===document.body?null:document.activeElement.innerText}
        })
        if(state.boxes.surface&&!trace.at(-1)?.boxes.surface)state.frames=await capture(page,root+'/'+key+'-'+trace.length+'.png')
        trace.push({action,...state})
      }
      assert.equal(trace.filter(r=>r.frames).length,4)
      console.log(key,trace.map(s=>s.focus).join('/'))
      await page.close()
    }
    fs.writeFileSync('../../catalog/popover-react.json',JSON.stringify(report,null,2)+'\n')
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
