const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['box-context.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/box-context-web-')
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
      const actions=['start','Tab','Enter',[104,112],'pick',[104,80],'pick',[104,144],'pick',[104,36],'pick',[104,124],'pick',[104,92],'pick',[104,156],'pick',[350,200],'Tab']
      for(const [i,action] of actions.entries()){
        if(Array.isArray(action))await page.mouse.move(...action)
        else if(action==='pick')await page.mouse.click(...actions[i-1])
        else if(i)await page.keyboard.press(action)
        await page.waitForTimeout(350)
        await settle(page)
        const hashes=await capture(page,root+'/'+key+'-'+i+'.png')
        const dom=await page.evaluate(()=>{
          const boxes = Array.from(document.querySelectorAll('button,[role=option],[role=menuitemcheckbox]'),el=>{
            const {x,y,width,height}=el.getBoundingClientRect()
            return {label:el.getAttribute('aria-label')||el.textContent,x,y,width,height,hidden:el.hasAttribute('data-overflowing')}
          })
          return {boxes,count:document.querySelector('#host').childElementCount,html:document.body.innerHTML}
        })
        const {nodes}=await cdp.send('Accessibility.getFullAXTree')
        const ax=nodes.filter(n=>!n.ignored&&['option','menuitemcheckbox','button'].includes(n.role.value)).map(n=>({
          role:n.role.value,name:n.name?.value,description:n.description?.value,value:n.value?.value,attrs:Object.fromEntries((n.properties||[]).map(p=>[p.name,p.value.value]))}))
        states.push({action,hashes,...dom,ax})
      }
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({browser:browser.version(),raster:"serial",version,states}))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
