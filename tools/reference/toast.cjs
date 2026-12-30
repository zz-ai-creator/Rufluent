const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['toast.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const live=process.argv[2]==='--live'
  assert(process.argv.length===(live?3:2))
  const root=fs.mkdtempSync('../../target/rust/'+(live?'toaster':'toast')+'-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale,states=[]
      const page=await browser.newPage({locale:'en-US',viewport:{width:400,height:480},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark=>window.dark=dark,theme==='dark')
      await page.evaluate(active=>window.live=active,live)
      await page.addScriptTag({content:code})
      await page.waitForSelector(live?'button':'.fui-Toast')
      const cdp=await page.context().newCDPSession(page)
      const actions=live?
        ['start','Tab','Enter','Tab','Enter','Tab','Tab','Enter','Tab','Delete','Shift+Tab','Enter','Tab','Escape']:
        ['start','Tab','Enter','Tab','Space','Tab','Enter','Tab','Shift+Tab']
      for(const [i,action] of actions.entries()){
        if(i)await page.keyboard.press(action)
        if(live)await page.waitForTimeout(120)
        await settle(page)
        const hashes=await capture(page,root+'/'+key+'-'+i+'.png',{store:root+'/frames'})
        const dom=await page.evaluate(()=>{
          const boxes=[...document.querySelectorAll('.fui-Toast,.fui-Toast > *,button,[role=list],[role=listitem]')].map(el=>{
            const {x,y,width,height}=el.getBoundingClientRect(),css=getComputedStyle(el)
            return {x,y,width,height,cls:el.classList[0],text:el.textContent,color:css.color,
              background:css.backgroundColor,padding:css.padding,font:css.font,shadow:css.boxShadow}
          })
          return {boxes,regions:Array.from(document.querySelectorAll('[aria-live]'),n=>[n.getAttribute('aria-live'),n.textContent]),history:document.querySelector('#history').textContent,focus:document.activeElement===document.body?null:document.activeElement.textContent}
        })
        const {nodes}=await cdp.send('Accessibility.getFullAXTree')
        const buttons=nodes.filter(n=>!n.ignored&&n.role.value==='button').map(n=>n.name.value)
        const items=nodes.filter(n=>!n.ignored&&['list','listitem'].includes(n.role.value)).map(n=>[n.role.value,n.name?.value??'',n.description?.value??'',n.properties?.some(p=>p.name==='focused'&&p.value.value)??false])
        states.push({hashes,action,...dom,buttons,items})
      }
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,live,browser:browser.version(),states}))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
