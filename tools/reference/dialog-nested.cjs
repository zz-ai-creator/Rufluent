const assert=require('node:assert/strict')
const fs=require('node:fs')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['dialog-nested.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(){
  const root='../../target/dialog-nested'
  fs.mkdirSync(root,{recursive:true})
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={browser:browser.version(),version,cases:{}}
  try{
    for(const scheme of ['light','dark'])for(const scale of [1,2]){
      const page=await browser.newPage({viewport:{width:800,height:600},deviceScaleFactor:scale,reducedMotion:'reduce'})
      const key=scheme+'-'+scale
      const trace=report.cases[key]=[]
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(v=>window.scheme=v,scheme)
      await page.addScriptTag({content:code})
      await page.waitForSelector('button')
      for(const action of ['Tab','Enter','Tab','Tab','Enter','Tab','Escape','Enter','outside','Escape','close','open','outside']){
        if(action==='outside')await page.mouse.click(32,480)
        else if(action==='close')await page.getByRole('button',{name:'Close',exact:true}).click({timeout:3000})
        else if(action==='open')await page.getByRole('button',{name:'Open'}).click({timeout:3000})
        else await page.keyboard.press(action)
        await page.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done()))))
        await settle(page)
        const state=await page.evaluate(()=>{
          const layers=Array.from(document.querySelectorAll('[role=dialog]'))
          const surface=layers.at(-1)
          const title=surface?.querySelector('.fui-DialogTitle')
          const semantics=surface ? {
            modal:surface.getAttribute('aria-modal'),
            title:document.getElementById(surface.getAttribute('aria-labelledby'))?.textContent,
            heading:title?.tagName, level:title?.getAttribute('aria-level')
          } : null
          const elements=[...document.querySelectorAll('button,.fui-DialogSurface,.fui-DialogTitle,.fui-DialogContent,.fui-DialogActions')]
          const boxes=Object.fromEntries(elements.map(el=>{
            const {x,y,width,height}=el.getBoundingClientRect()
            const style=getComputedStyle(el)
            return [el.tagName==='BUTTON'?el.innerText:el.classList[0],{x,y,width,height,fontSize:style.fontSize,fontWeight:style.fontWeight}]
          }))
          return {depth:layers.length,semantics,open:!!surface,focus:document.activeElement===document.body?null:document.activeElement.innerText,changes:window.changes,boxes,
            modal:surface?.getAttribute('aria-modal'),title:document.getElementById(surface?.getAttribute('aria-labelledby'))?.innerText}
        })
        if(action==='outside'){
          state.focusHistory=[state.focus]
          for(const delay of [100,400]){
            await page.waitForTimeout(delay)
            state.focusHistory.push(await page.evaluate(()=>document.activeElement===document.body?null:document.activeElement.innerText))
          }
          state.focus=state.focusHistory.at(-1)
        }
        if([1,4].includes(trace.length))state.frames=await capture(page,root+'/'+key+'-'+trace.length+'.png',{store:root+'/frames'})
        trace.push({action,...state})
        fs.writeFileSync(root+'/'+key+'-trace.json',JSON.stringify(trace,null,2))
      }
      console.log(key,trace.map(r=>r.focus).join('/'),trace.at(-1).changes)
      await page.close()
    }
    fs.writeFileSync(root+'/react.json',JSON.stringify(report,null,2)+'\n')
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
