const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['nav-providers.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/nav-providers-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true,args:['--disable-partial-raster','--num-raster-threads=1','--run-all-compositor-stages-before-draw']})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const key=theme+'-'+scale,states=[]
      const page=await browser.newPage({locale:'en-US',viewport:{width:580,height:360},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark=>window.dark=dark,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('button')
      const cdp=await page.context().newCDPSession(page)
      const actions=['start','Tab','Enter','Tab','Tab','Tab','Tab','Tab','Tab','Shift+Tab','Shift+Tab','Shift+Tab','Shift+Tab','Shift+Tab','Shift+Tab','Space','Tab','Tab','Tab','Tab']
      for(const [i,action] of actions.entries()){
        if(i)await page.keyboard.press(action)
        await page.waitForTimeout(350)
        await settle(page)
        const hashes=await capture(page,root+'/'+key+'-'+i+'.png')
        const dom=await page.evaluate(()=>{
          const boxes = Array.from(document.querySelectorAll('button'),el=>{
            const {x,y,width,height}=el.getBoundingClientRect()
            return {label:el.id||el.textContent,x,y,width,height,current:el.getAttribute("aria-current"),expanded:el.getAttribute("aria-expanded")}
          })
          return {boxes,status:document.querySelector('#links+span').textContent,html:document.body.innerHTML}
        })
        const {nodes}=await cdp.send('Accessibility.getFullAXTree')
        const ax=nodes.filter(n=>!n.ignored&&['image','button'].includes(n.role.value)).map(n=>({
          role:n.role.value,name:n.name?.value,attrs:Object.fromEntries((n.properties||[]).map(p=>[p.name,p.value.value]))}))
        states.push({action,hashes,...dom,ax})
      }
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({browser:browser.version(),raster:"serial",version,states}))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
