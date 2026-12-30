const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
const code=require('esbuild').buildSync({entryPoints:['card_choice.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/card-choice-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const key=theme+'-'+scale,states=[]
      const page=await browser.newPage({viewport:{width:400,height:380},deviceScaleFactor:scale,reducedMotion:'reduce'})
      const cdp=await page.context().newCDPSession(page)
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(d=>window.dark=d,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('button')
      for(const action of ['rest','Tab','Enter','Space','Tab','Enter','Tab','Space','Tab','Enter','Enter','Tab','click0','click1','click2','click2','click3','open']){
        let point
        if(action.startsWith('click')||action==='open'){
          const b=await (action==='open'?page.getByRole('button',{name:'Open'}):page.locator('.fui-Card').nth(+action.slice(-1))).boundingBox()
          point=[Math.round(b.x+24),Math.round(b.y+b.height/2)]
          await page.mouse.click(...point)
        }else if(action!=='rest') await page.keyboard.press(action)
        await settle(page)
        const state=await page.evaluate(()=>{
          const box=e=>{const b=e.getBoundingClientRect();return [b.x,b.y,b.width,b.height]}
          return {history:document.querySelector('#history').textContent,
            cards:[...document.querySelectorAll('.fui-Card')].map(e=>{
              const input=e.querySelector('input')
              const css=getComputedStyle(e)
              return {name:e.getAttribute('aria-label'),bounds:box(e),selected:input.checked,
                disabled:input.disabled,focused:input===document.activeElement,
                style:[css.backgroundColor,css.color,css.boxShadow,getComputedStyle(e,'::after').borderColor]}
            }),buttons:[...document.querySelectorAll('button')].map(b=>({name:b.textContent,bounds:box(b),focused:b===document.activeElement}))}
        })
        state.ax=(await cdp.send('Accessibility.getFullAXTree')).nodes.filter(n=>!n.ignored&&['group','checkbox','button'].includes(n.role.value))
          .map(n=>({role:n.role.value,name:n.name.value,...Object.fromEntries(n.properties.filter(p=>['focused','disabled','checked'].includes(p.name)).map(p=>[p.name,p.value.value]))}))
        const hashes=await capture(page,root+'/'+key+'-'+states.length+'.png')
        states.push({action,point,...state,hashes})
        fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,chrome:browser.version(),states},null,2))
      }
      console.log(key,states.at(-1).history)
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
