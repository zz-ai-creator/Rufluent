const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['drawer.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(){
  const root='../../.local/m10/drawer'
  fs.mkdirSync(root,{recursive:true})
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{}}
  try{
    for(const scheme of ['light','dark'])for(const scale of [1,2]){
      const key=scheme+'-'+scale
      const trace=report.cases[key]=[]
      const page=await browser.newPage({viewport:{width:1024,height:720},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(theme=>window.scheme=theme,scheme)
      await page.addScriptTag({content:code})
      await page.waitForSelector('button')
      const actions=['Tab','Enter','Tab','Tab','Tab','Shift+Tab','Escape','End','Cancel',
        'Bottom','Apply','Medium','Close','Large','Close','Full','Close','Inline','Close']
      for(const action of actions){
        if(['Tab','Enter','Shift+Tab','Escape'].includes(action))await page.keyboard.press(action)
        else await page.getByRole('button',{name:action,exact:true}).click({timeout:3000})
        await page.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done()))))
        await settle(page)
        const row=await page.evaluate(()=>{
          const panel=document.querySelector('.fui-OverlayDrawer,.fui-InlineDrawer')
          const boxes={}
          if(panel)for(const el of [panel,...panel.querySelectorAll('button,h2,.fui-DrawerBody,.fui-DrawerFooter,.fui-DrawerHeader')]){
            const {x,y,width,height}=el.getBoundingClientRect()
            const label=el===panel?'panel':el.tagName==='BUTTON'?el.innerText:el.tagName==='H2'?'heading':el.classList[0]
            boxes[label]={x,y,width,height}
          }
          return {boxes,focus:document.activeElement===document.body?null:document.activeElement.innerText,
            changes:window.changes,role:panel?.getAttribute('role'),modal:panel?.getAttribute('aria-modal')}
        })
        if(row.boxes.panel&&(!trace.length||!trace.at(-1).boxes.panel)){
          row.frames=await capture(page,root+'/'+key+'-'+trace.length+'.png')
        }
        if(key==="light-1")console.log(action,row.focus,row.boxes.panel,row.changes)
        trace.push({action,...row})
      }
      assert.equal(trace.filter(r=>r.frames).length,7)
      console.log(key,trace.map(r=>r.focus).join('/'))
      await page.close()
    }
    fs.writeFileSync('../../catalog/drawer-react.json',JSON.stringify(report,null,2)+'\n')
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
