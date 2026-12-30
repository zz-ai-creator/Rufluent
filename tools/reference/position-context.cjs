const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
const code=require('esbuild').buildSync({entryPoints:['position-context.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const arrows=false
  const root=fs.mkdtempSync(arrows?'../../target/rust/popover-arrows-web-':'../../target/rust/position-context-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const key=theme+'-'+scale,states=[]
      const page=await browser.newPage({viewport:{width:600,height:400},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(d=>window.dark=d,theme==='dark')
      await page.evaluate(flag=>window.withArrow=flag,arrows)
      await page.addScriptTag({content:code})
      await page.waitForSelector('button')
      for(const action of ['rest','Tab','Enter','Enter','Tab','Space','Escape','Status','After','Options','Escape','Details','After']){
        let point
        if(['Details','Status','Options','After'].includes(action)){
          const b=await page.getByRole('button',{name:action,exact:true}).boundingBox()
          point=[b.x+b.width/2,b.y+b.height/2]
          await page.mouse.click(...point)
        }else if(action!=='rest') await page.keyboard.press(action)
        await settle(page)
        const state=await page.evaluate(()=>({
          history:document.querySelector('#history').textContent,
          items:[...document.querySelectorAll('button,.fui-PopoverSurface')].filter(e=>e.offsetWidth).map(e=>{
            const b=e.getBoundingClientRect(),css=getComputedStyle(e)
            return {name:e.getAttribute('aria-label')||e.textContent,role:e.getAttribute('role')||e.localName,
              bounds:[b.x,b.y,b.width,b.height],focused:e===document.activeElement,disabled:!!e.disabled,
              popup:e.getAttribute('aria-haspopup'),expanded:e.getAttribute('aria-expanded'),
              style:[css.backgroundColor,css.color,css.filter,css.padding]}
          })
        }))
        if(key==='light-1')console.log(action,state.history,state.items.filter(x=>x.focused||x.role!=='button').map(x=>[x.name,x.bounds]))
        if(arrows&&state.items.length>4){
          state.arrow=await page.locator('.fui-PopoverSurface > div:first-child').evaluate(e=>{
            const b=e.getBoundingClientRect(),style=getComputedStyle(e)
            return {bounds:[b.x,b.y,b.width,b.height],width:style.width,transform:style.transform}
          })
          assert.ok(state.arrow.bounds[2]>0)
        }
        const hashes=await capture(page,root+'/'+key+'-'+states.length+'.png')
        states.push({action,point,...state,hashes})
      }
      assert.equal(states.length,13)
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,chrome:browser.version(),states},null,2))
      await page.close()
    }
  } finally {await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
