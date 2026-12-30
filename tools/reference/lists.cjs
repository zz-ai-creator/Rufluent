const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['lists.jsx'],bundle:true,write:false}).outputFiles[0].text
const switching=process.argv.includes('--switching')
const controlled=switching||process.argv.includes('--controlled')
async function run(){
  const root=fs.mkdtempSync(switching?'../../target/rust/lists-switch-web-':controlled?'../../target/rust/lists-control-web-':'../../target/rust/lists-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale,states=[]
      const page=await browser.newPage({locale:"en-US",viewport:{width:480,height:440},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark=>window.dark=dark,theme==="dark")
      await page.evaluate(mode=>window.controlled=mode,controlled)
      await page.evaluate(mode=>window.switching=mode,switching)
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-List')
      const cdp=await page.context().newCDPSession(page)
      const actions=switching?['start','Tab','Enter','Tab','Shift+Tab','Space','Tab','ArrowDown','Space','ArrowDown','Enter']:controlled?['start','Tab','Tab','ArrowDown','Enter','Space','ArrowDown','Space','Enter','Tab','Shift+Tab',[100,105],'pick',[36,83],'pick']:['start','Tab','Tab','ArrowDown','Enter','End','Space','Home','ArrowUp','Tab','ArrowDown','Space','ArrowDown','Enter','Home','Space','Tab','Shift+Tab','Shift+Tab',[100,167],'pick',[100,260],'pick',[100,235],'pick',[36,211],'pick']
      for(const [i,action] of actions.entries()){
        if(Array.isArray(action))await page.mouse.move(...action)
        else if(action==='pick'){await page.mouse.down();await page.mouse.up()}
        else if(i)await page.keyboard.press(action)
        await settle(page)
        const hashes=await capture(page,root+'/'+key+'-'+i+'.png',{store:root+'/frames'})
        const dom=await page.evaluate(index=>{
          const boxes=[...document.querySelectorAll('.fui-List,.fui-ListItem,.fui-Checkbox,.fui-Checkbox__indicator')].map(el=>{
            const {x,y,width,height}=el.getBoundingClientRect(),css=getComputedStyle(el)
            return {x,y,width,height,cls:el.classList[0],name:el.getAttribute('aria-label'),text:el.textContent,
              outline:css.outline,radius:css.borderRadius,shadow:css.boxShadow,font:css.font,color:css.color,before:getComputedStyle(el,"::before").content,icons:[...el.querySelectorAll("svg")].map(svg=>({color:getComputedStyle(svg).color,clip:getComputedStyle(svg.parentElement).clipPath,path:svg.firstElementChild.getAttribute("d"),viewBox:svg.getAttribute("viewBox")}))}
          })
          return {boxes,action:index,active:document.activeElement.closest('li')?.id||document.activeElement.tagName,history:document.querySelector("#log").textContent}
        },action)
        const {nodes}=await cdp.send('Accessibility.getFullAXTree')
        const ax=nodes.filter(n=>!n.ignored&&['list','listitem','listbox','option','checkbox','button'].includes(n.role.value)).map(n=>({role:n.role.value,name:n.name?.value,attrs:Object.fromEntries((n.properties||[]).map(p=>[p.name,p.value.value]))}))
        states.push({hashes,...dom,ax})
      }
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states}))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
