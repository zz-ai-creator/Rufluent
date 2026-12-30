const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
const code=require('esbuild').buildSync({entryPoints:['accordion.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/accordion-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const key=theme+'-'+scale,states=[]
      const page=await browser.newPage({viewport:{width:360,height:480},deviceScaleFactor:scale,reducedMotion:'reduce'})
      const cdp=await page.context().newCDPSession(page)
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(d=>window.dark=d,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('button')
      for(const action of ['rest','Tab','Enter','Tab','Space','click1','click4','click3','click4','click3','click6','click6','click5']){
        let point
        if(action.startsWith('click')){
          const b=await page.locator('button').nth(+action.slice(-1)).boundingBox()
          point=[Math.round(b.x+40),Math.round(b.y+b.height/2)]
          await page.mouse.click(...point)
        }else if(action!=='rest') await page.keyboard.press(action)
        await settle(page)
        const state=await page.evaluate(()=>{
          const box=e=>{const b=e.getBoundingClientRect();return [b.x,b.y,b.width,b.height]}
          return {history:document.querySelector('#history').textContent,
            buttons:[...document.querySelectorAll('button')].map(b=>({
              name:b.textContent,bounds:box(b),expanded:b.getAttribute('aria-expanded')==='true',
              disabled:b.disabled||b.getAttribute('aria-disabled')==='true',focused:document.activeElement===b,
              icon:box(b.querySelector('svg')),color:getComputedStyle(b).color
            })),panels:[...document.querySelectorAll('.fui-AccordionPanel')].filter(e=>e.getBoundingClientRect().height).map(e=>({name:e.textContent,bounds:box(e)}))}
        })
        assert.equal(state.buttons.length,7)
        state.ax=(await cdp.send('Accessibility.getFullAXTree')).nodes
          .filter(n=>!n.ignored&&n.role.value==='button')
          .map(n=>({name:n.name.value,...Object.fromEntries(n.properties.filter(p=>['focused','disabled','expanded'].includes(p.name)).map(p=>[p.name,p.value.value]))}))
        assert.equal(state.ax.length,7)
        state.ax.forEach((item,i)=>{
          const b=state.buttons[i]
          assert.equal(item.name,b.name)
          assert.equal(item.expanded,b.expanded)
          assert.equal(!!item.focused,b.focused)
          assert.equal(!!item.disabled,b.disabled)
        })
        if(!states.length&&key==='light-1')fs.writeFileSync(root+'/button.html',await page.locator('button').first().evaluate(b=>b.outerHTML))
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
