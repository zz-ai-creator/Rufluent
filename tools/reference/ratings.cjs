const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['ratings.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/ratings-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale,states=[]
      const page=await browser.newPage({locale:"en-US",viewport:{width:480,height:300},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark=>window.dark=dark,theme==="dark")
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-Rating')
      const cdp=await page.context().newCDPSession(page)
      const actions=['start','Tab','Tab','ArrowRight','ArrowLeft','Tab','ArrowRight','ArrowLeft','Tab','Shift+Tab','Shift+Tab','ArrowUp',[32,94],'pick',[120,146],'pick',[148,146],'pick',[300,236],'Tab']
      for(const [i,action] of actions.entries()){
        if(Array.isArray(action))await page.mouse.move(...action)
        else if(action==='pick'){await page.mouse.down();await page.mouse.up()}
        else if(i)await page.keyboard.press(action)
        await settle(page)
        const hashes=await capture(page,root+'/'+key+'-'+i+'.png',{store:root+'/frames'})
        const dom=await page.evaluate(index=>{
          const boxes=[...document.querySelectorAll('.fui-Rating,.fui-RatingItem,.fui-Rating input')].map(el=>{
            const {x,y,width,height}=el.getBoundingClientRect(),css=getComputedStyle(el)
            return {x,y,width,height,cls:el.classList[0],name:el.getAttribute('aria-label'),text:el.textContent,
              outline:css.outline,radius:css.borderRadius,shadow:css.boxShadow,font:css.font,color:css.color,before:getComputedStyle(el,"::before").content,icons:[...el.querySelectorAll("svg")].map(svg=>({color:getComputedStyle(svg).color,clip:getComputedStyle(svg.parentElement).clipPath,path:svg.firstElementChild.getAttribute("d"),viewBox:svg.getAttribute("viewBox")}))}
          })
          return {boxes,action:index,history:document.querySelector("#log").textContent}
        },action)
        const {nodes}=await cdp.send('Accessibility.getFullAXTree')
        const ax=nodes.filter(n=>!n.ignored&&['radio','radiogroup','button'].includes(n.role.value)).map(n=>({role:n.role.value,name:n.name?.value,attrs:Object.fromEntries((n.properties||[]).map(p=>[p.name,p.value.value]))}))
        states.push({hashes,...dom,ax})
      }
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states}))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
