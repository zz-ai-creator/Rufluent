const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['surface-contexts.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/surface-contexts-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true,args:['--disable-partial-raster','--num-raster-threads=1','--run-all-compositor-stages-before-draw']})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const key=theme+'-'+scale,states=[]
      const page=await browser.newPage({locale:'en-US',viewport:{width:580,height:360},deviceScaleFactor:scale,reducedMotion:'reduce'})
      page.on('pageerror',error=>console.error(error.message))
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark=>window.dark=dark,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('button')
      const cdp=await page.context().newCDPSession(page)
      const actions=['start','Tab','Enter','Enter','Space','Tab','Shift+Tab','Enter']
      for(const [i,action] of actions.entries()){
        if(i)await page.keyboard.press(action)
        await page.waitForTimeout(350)
        await settle(page)
        const hashes=await capture(page,root+'/'+key+'-'+i+'.png')
        const dom=await page.evaluate(()=>{
          const boxes = Array.from(document.querySelectorAll('button,[role=group],.fui-DrawerHeader,.fui-DrawerFooter'),el=>{
            const {x,y,width,height}=el.getBoundingClientRect()
            return {label:el.id||el.textContent,x,y,width,height,hidden:el.hasAttribute('data-overflowing')}
          })
          return {boxes,labels:Array.from(document.querySelectorAll('[role=group]'),g=>[g.getAttribute('aria-labelledby'),g.querySelector("h2").id]),counts:['notice','commands'].map(id=>document.getElementById(id).childElementCount),html:document.body.innerHTML}
        })
        const {nodes}=await cdp.send('Accessibility.getFullAXTree')
        const ax=nodes.filter(n=>!n.ignored&&['group','button'].includes(n.role.value)).map(n=>({
          role:n.role.value,name:n.name?.value,description:n.description?.value,value:n.value?.value,attrs:Object.fromEntries((n.properties||[]).map(p=>[p.name,p.value.value]))}))
        states.push({action,hashes,...dom,ax})
      }
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({browser:browser.version(),raster:"serial",version,states}))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
