const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['carousel.jsx'],bundle:true,write:false}).outputFiles[0].text
const scenario=process.argv[2]??'--basic'
assert(['--basic','--circular','--navigation','--images','--autoplay','--locked','--pointer'].includes(scenario))
async function run(){
  const root=fs.mkdtempSync('../../target/rust/carousel-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true,args:["--run-all-compositor-stages-before-draw"]})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale,states=[]
      const page=await browser.newPage({locale:'en-US',viewport:{width:440,height:420},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(([dark,circular])=>Object.assign(window,{dark,circular}),[theme==='dark',scenario==='--circular'])
      if(scenario==='--locked')await page.evaluate(()=>{window.fixedIndex=1})
      if(scenario==='--autoplay')await page.evaluate(()=>Object.assign(window,{autoplay:true,interval:60000}))
      if(scenario==='--images'){
        const thumbs=['morning','noon','evening'].map(name=>'data:image/svg+xml;base64,'+
          fs.readFileSync('carousel/'+name+'.svg').toString('base64'))
        await page.evaluate(urls=>{window.thumbs=urls},thumbs)
      }
      await page.addScriptTag({content:code})
      await page.waitForSelector('[aria-label="Show Evening"]')
      const cdp=await page.context().newCDPSession(page)
      const actions=scenario==='--pointer'
        ? ['start',[264,220],'pick',[204,220],[228,220],'pick',[144,220],'pick',[20,340],'Tab']
        : scenario==='--locked'
        ? ['start','Tab','Tab','Enter','Tab','ArrowRight','Space','Tab','Enter','Shift+Tab','Home','Enter']
        : scenario==='--autoplay'
        ? ['start','Tab','Tab','Space','Enter','Tab','Shift+Tab','Space']
        : ['--navigation','--images'].includes(scenario)
        ? ['start','Tab','Tab','ArrowRight','ArrowRight','ArrowLeft','Home','End','Space','Tab','Shift+Tab','ArrowLeft','Enter','Shift+Tab']
        : ['start','Tab','Tab','Tab','ArrowRight','Space','ArrowRight','Enter','ArrowRight','ArrowLeft','Home','End','Tab','Space','Shift+Tab','Shift+Tab','Enter','Tab','Tab','Tab']
      for(const [i,action] of actions.entries()){
        if(Array.isArray(action))await page.mouse.move(...action)
        else if(action==='pick'){await page.mouse.down();await page.mouse.up()}
        else if(i)await page.keyboard.press(action)
        await page.waitForTimeout(1800)
        await settle(page)
        await page.evaluate(()=>{window.stable=0;window.last=null})
        await page.waitForFunction(()=> {
          const pos=Array.from(document.querySelectorAll('[role=tabpanel]'),e=>e.getBoundingClientRect().x).join()
          window.stable=pos===window.last?window.stable+1:0
          window.last=pos
          return window.stable>=6
        })
        const hashes=await capture(page,root+'/'+key+'-'+i+'.png')
        const dom=await page.evaluate(()=>{
          const boxes=Array.from(document.querySelectorAll('[class*="fui-Carousel"]'),node=>{
            const {x,y,width,height}=node.getBoundingClientRect(),s=getComputedStyle(node)
            return {x,y,width,height,cls:node.classList[0],role:node.getAttribute('role'),id:node.id,
              label:node.getAttribute('aria-label'),controls:node.getAttribute('aria-controls'),tab:node.getAttribute('tabindex'),
              padding:s.padding,gap:s.gap,background:s.backgroundColor,color:s.color,radius:s.borderRadius,outline:s.outline,
              transform:s.transform,overflow:s.overflow,justify:s.justifyContent,align:s.alignItems,
              icons:Array.from(node.querySelectorAll(':scope > svg path'),p=>p.getAttribute('d'))}
          })
          return {boxes,history:document.getElementById('log').textContent,html:document.querySelector('.fui-Carousel').outerHTML}
        })
        const {nodes}=await cdp.send('Accessibility.getFullAXTree')
        const ax=nodes.filter(n=>!n.ignored&&['region','group','tabpanel','tablist','tab','button'].includes(n.role.value)).map(n=>({role:n.role.value,name:n.name?.value,attrs:Object.fromEntries((n.properties||[]).map(p=>[p.name,p.value.value]))}))
        states.push({hashes,...dom,action,ax})
      }
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,scenario,browser:browser.version(),states}))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
