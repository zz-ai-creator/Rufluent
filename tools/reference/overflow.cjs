const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['overflow.jsx'],bundle:true,write:false}).outputFiles[0].text
const scenario=process.argv[2]??'--end'
assert(['--end','--start','--reorder','--vertical'].includes(scenario))
async function run(){
  const root=fs.mkdtempSync('../../target/rust/overflow-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const key=theme+'-'+scale,states=[]
      const page=await browser.newPage({locale:'en-US',viewport:{width:580,height:scenario==='--vertical'?440:260},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(([dark,start,vertical])=>Object.assign(window,{dark,start,vertical}),[theme==='dark',scenario==='--start',scenario==='--vertical'])
      await page.addScriptTag({content:code})
      await page.waitForSelector('button')
      const cdp=await page.context().newCDPSession(page)
      const actions=scenario==='--reorder'
        ?['start','Tab','Enter','Tab','Enter','Tab','Tab','Shift+Tab','Shift+Tab','Space','Tab','Tab']
        :['start','Tab','Enter','Space','Enter','Tab','Enter','Shift+Tab','Enter','Enter','Enter','Tab','Tab','Tab']
      for(const [i,action] of actions.entries()){
        if(i)await page.keyboard.press(action)
        await page.waitForTimeout(350)
        await settle(page)
        const hashes=await capture(page,root+'/'+key+'-'+i+'.png')
        const dom=await page.evaluate(()=>{
          const boxes = Array.from(document.querySelectorAll('button,#rail,#rule'),el=>{
            const {x,y,width,height}=el.getBoundingClientRect()
            return {label:el.id||el.textContent,x,y,width,height,hidden:el.hasAttribute('data-overflowing')}
          })
          return {boxes,html:document.body.innerHTML}
        })
        const {nodes}=await cdp.send('Accessibility.getFullAXTree')
        const ax=nodes.filter(n=>!n.ignored&&['heading','dialog','button'].includes(n.role.value)).map(n=>({
          role:n.role.value,name:n.name?.value,attrs:Object.fromEntries((n.properties||[]).map(p=>[p.name,p.value.value]))}))
        states.push({action,hashes,...dom,ax})
      }
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({browser:browser.version(),scenario,version,states}))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
