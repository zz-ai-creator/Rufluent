const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
const code=require('esbuild').buildSync({entryPoints:['tooltips.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/tooltips-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const key=theme+'-'+scale,states=[]
      const page=await browser.newPage({viewport:{width:600,height:260},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(d=>window.dark=d,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('button')
      for(const action of ['rest','Tab','Escape','Tab','Tab','Tab','Save','content','away','Copy','Save','Escape']){
        let point
        if(['Save','Copy','content','away'].includes(action)){
          if(action==='away') point=[12,12]
          else {
            const elem=action==='content'?page.locator('.fui-Tooltip__content:visible'):page.locator('button').filter({hasText:action})
            const b=await elem.boundingBox()
            point=[Math.round(b.x+b.width/2),Math.round(b.y+b.height/2)]
          }
          await page.mouse.move(...point)
        } else if(action!=='rest') await page.keyboard.press(action)
        await page.waitForTimeout(380)
        const state=await page.evaluate(()=>({
          changes:[...window.changes],
          items:[...document.querySelectorAll('button,.fui-Tooltip__content')].filter(e=>e.offsetWidth).map(e=>{
            const b=e.getBoundingClientRect()
            return {name:e.getAttribute('aria-label')||e.textContent,role:e.getAttribute('role')||e.localName,
              bounds:[b.x,b.y,b.width,b.height],focused:e===document.activeElement,
              description:document.getElementById(e.getAttribute('aria-describedby'))?.textContent??null}
          })
        }))
        if(key==='light-1')console.log(action,state.items.slice(4),state.changes.join(''))
        assert.equal(state.items.length,[4,5,4,5,5,4,5,5,4,5,5,4][states.length])
        const hashes=await capture(page,root+'/'+key+'-'+states.length+'.png')
        states.push({action,point,...state,hashes})
      }
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,chrome:browser.version(),states},null,2))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
