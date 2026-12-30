const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['tour.jsx'],bundle:true,write:false}).outputFiles[0].text
const scenario=process.argv[2]??'--count'
assert(['--count','--navigation'].includes(scenario))
async function run(){
  const root=fs.mkdtempSync('../../target/rust/tour-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const key=theme+'-'+scale,states=[]
      const page=await browser.newPage({locale:'en-US',viewport:{width:560,height:440},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(([dark,counter])=>Object.assign(window,{dark,counter}),[theme==='dark',scenario==='--count'])
      await page.addScriptTag({content:code})
      await page.waitForSelector('button')
      const cdp=await page.context().newCDPSession(page)
      const actions=scenario==='--count'
        ?['start','Tab','Enter','Shift+Tab','Enter','Tab','Tab','Space','Tab','Enter','Enter','Enter','Tab']
        :['start','Tab','Enter','Tab','Tab','ArrowRight','Enter','End','Space','Shift+Tab','Escape','Enter','Tab','Enter']
      for(const [i,action] of actions.entries()){
        if(i)await page.keyboard.press(action)
        await page.waitForTimeout(350)
        await settle(page)
        const hashes=await capture(page,root+'/'+key+'-'+i+'.png')
        const dom=await page.evaluate(()=>{
          const boxes=Array.from(document.querySelectorAll('button,[class*="fui-TeachingPopover"],.fui-PopoverSurface > div[style*="left:"],#log'),e=>{
            const {x,y,width,height}=e.getBoundingClientRect(),s=getComputedStyle(e)
            return {cls:e.matches('.fui-PopoverSurface > div[style*="left:"]')?'arrow':(e.classList[0]||e.id),
              boxShadow:s.boxShadow,filter:s.filter,outline:s.outline,transform:s.transform,x,y,width,height,label:e.getAttribute('aria-label'),text:e.textContent,
              padding:s.padding,margin:s.margin,color:s.color,background:s.backgroundColor,border:s.border,radius:s.borderRadius,
              font:s.font,display:s.display,gap:s.gap,role:e.getAttribute('role'),icons:Array.from(e.querySelectorAll('svg path'),p=>p.getAttribute('d'))}
          })
          return {boxes,history:document.querySelector('#log').textContent,html:document.body.innerHTML}
        })
        const {nodes}=await cdp.send('Accessibility.getFullAXTree')
        const ax=nodes.filter(n=>!n.ignored&&['heading','dialog','button','tablist','tab','tabpanel','group'].includes(n.role.value)).map(n=>({
          role:n.role.value,name:n.name?.value,attrs:Object.fromEntries((n.properties||[]).map(p=>[p.name,p.value.value]))}))
        states.push({action,hashes,...dom,ax})
      }
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({browser:browser.version(),scenario,version,states}))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
